import subprocess
import re
import json
import time
import sys
import argparse
import os
import hashlib
import threading
import atexit
from textwrap import dedent
from appium import webdriver
from appium.options.android import UiAutomator2Options
from selenium.webdriver.support.ui import WebDriverWait

def run_adb(command):
    result = subprocess.run(f"adb {command}", shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def get_device_info():
    size_out = run_adb("shell wm size")
    size_match = re.search(r"(\d+)x(\d+)", size_out)
    if not size_match:
        sys.exit(1)
    
    sw, sh = int(size_match.group(1)), int(size_match.group(2))
    
    model = run_adb("shell getprop ro.product.model")
    codename = run_adb("shell getprop ro.product.device")
    
    event_out = run_adb("shell getevent -p")
    devices = event_out.split("add device")
    for block in devices:
        if "ABS_MT_POSITION_X" in block or "0035" in block:
            path_match = re.search(r"(/dev/input/event\d+)", block)
            if path_match:
                path = path_match.group(1)
                max_x_match = re.search(r"0035.*?max (\d+)", block)
                max_y_match = re.search(r"0036.*?max (\d+)", block)
                
                if max_x_match and max_y_match:
                    max_x = int(max_x_match.group(1))
                    max_y = int(max_y_match.group(1))
                    return sw, sh, path, max_x, max_y, model, codename
            
    sys.exit(1)

def record(filename):
    sw, sh, path, mx, my, model, codename = get_device_info()
    print(f"Recording on {model} ({codename}). Press Ctrl+C to stop.")
    
    proc = subprocess.Popen(["adb", "shell", "getevent", "-l", path], stdout=subprocess.PIPE, text=True)
    events = []
    cx, cy, sx, sy, st = 0, 0, 0, 0, 0

    try:
        for line in proc.stdout:
            if "ABS_MT_POSITION_X" in line: cx = int(line.split()[-1], 16)
            elif "ABS_MT_POSITION_Y" in line: cy = int(line.split()[-1], 16)
            elif "BTN_TOUCH" in line:
                if "DOWN" in line:
                    sx, sy, st = cx, cy, time.time()
                else:
                    duration = int((time.time() - st) * 1000)
                    x1, y1 = int((sx/mx)*sw), int((sy/my)*sh)
                    x2, y2 = int((cx/mx)*sw), int((cy/my)*sh)
                    
                    if abs(x1-x2) < 30 and abs(y1-y2) < 30:
                        ev = {"type": "tap", "x": x1, "y": y1}
                    else:
                        ev = {"type": "swipe", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "dur": duration}
                    
                    print(ev)
                    events.append(ev)
    except KeyboardInterrupt:
        with open(filename, 'w') as f:
            json.dump(events, f, indent=4, sort_keys=True)
        proc.terminate()
        print(f"\nSaved to {filename}")

def replay(filename):
    _, _, _, _, _, model, codename = get_device_info()
    print(f"Replaying on {model} ({codename})...")
    if not os.path.exists(filename):
        print(f"File {filename} not found.")
        return

    with open(filename, 'r') as f:
        for ev in json.load(f):
            print(f"Doing: {ev['type']}")
            if ev['type'] == 'tap':
                run_adb(f"shell input tap {ev['x']} {ev['y']}")
            else:
                run_adb(f"shell input swipe {ev['x1']} {ev['y1']} {ev['x2']} {ev['y2']} {ev['dur']}")
            time.sleep(2)

def start_appium():
    print("Starting Appium Server...")
    try:
        process = subprocess.Popen(
            ['appium'], 
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.DEVNULL, 
            shell=True
        )
        
        def kill_appium():
            print("\nStopping Appium Server...")
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

        atexit.register(kill_appium)
        time.sleep(5) 
        print("Appium Server started.")
    except Exception as e:
        print(f"Failed to start Appium: {e}")
        sys.exit(1)

def get_app_version(package):
    output = run_adb(f"shell dumpsys package {package}")
    match = re.search(r"versionName=([^\s]+)", output)
    return match.group(1) if match else "unknown"

def monitor(package, activity, stop_event=None):
    version = get_app_version(package)
    folder = os.path.join('screenshots', package, version)    
    if not os.path.exists(folder):
        os.makedirs(folder)

    options = UiAutomator2Options()
    options.platform_name = 'Android'
    options.automation_name = 'UiAutomator2'
    options.device_name = 'Android Device'
    options.app_package = package
    options.app_activity = activity
    options.no_reset = True
    options.new_command_timeout = 3600

    driver = webdriver.Remote('http://localhost:4723', options=options)
    seen_hashes = set()

    try:
        WebDriverWait(driver, 60).until(lambda d: d.current_package == package)
        print(f"Monitoring started. Saving to {folder}")

        while True:
            if stop_event and stop_event.is_set():
                break

            try:
                current_package = driver.current_package
                if current_package != package:
                    time.sleep(1)
                    continue

                current_source = driver.page_source
                current_hash = hashlib.md5(current_source.encode('utf-8')).hexdigest()

                if current_hash not in seen_hashes:
                    timestamp = time.strftime("%Y%m%d-%H%M%S")
                    filename = f"screenshot_{timestamp}.png"
                    filepath = os.path.join(folder, filename)
                    
                    driver.save_screenshot(filepath)
                    seen_hashes.add(current_hash)
                    print(f"Captured {filename}")
                
                time.sleep(1)

            except Exception as e:
                print(f"Monitor error: {e}")
                break
    except KeyboardInterrupt:
        pass
    finally:
        driver.quit()

def full_auto(filename, package, activity):
    stop_event = threading.Event()
    monitor_thread = threading.Thread(target=monitor, args=(package, activity, stop_event))
    
    monitor_thread.start()
    time.sleep(5) 
    
    replay(filename)
    time.sleep(1)
    
    stop_event.set()
    monitor_thread.join()

if __name__ == "__main__":
    examples = dedent("""
    examples:
      python script.py record -f gestures.json
      python script.py replay -f gestures.json
      python script.py monitor com.example.app .MainActivity
      python script.py full_auto com.example.app .MainActivity -f gestures.json
    """)

    parser = argparse.ArgumentParser(
        description="Android Automation Tool: Record/Replay gestures and Monitor UI changes.",
        epilog=examples,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest="mode", required=True, help="Available modes")

    p_record = subparsers.add_parser("record", help="Record touch events to a JSON file")
    p_record.add_argument("-f", "--file", default="touch_events.json", help="Output file path")

    p_replay = subparsers.add_parser("replay", help="Replay touch events from a JSON file")
    p_replay.add_argument("-f", "--file", default="touch_events.json", help="Input file path")

    p_monitor = subparsers.add_parser("monitor", help="Monitor app for UI changes and save screenshots")
    p_monitor.add_argument("app_package", help="Target App Package Name")
    p_monitor.add_argument("app_activity", help="Target App Activity Name")

    p_auto = subparsers.add_parser("full_auto", help="Run Monitor and Replay simultaneously")
    p_auto.add_argument("app_package", help="Target App Package Name")
    p_auto.add_argument("app_activity", help="Target App Activity Name")
    p_auto.add_argument("-f", "--file", default="touch_events.json", help="Input file path for replay")

    args = parser.parse_args()
    
    if args.mode in ["monitor", "full_auto"]:
        start_appium()

    if args.mode == "record":
        record(args.file)
    elif args.mode == "replay":
        replay(args.file)
    elif args.mode == "monitor":
        monitor(args.app_package, args.app_activity)
    elif args.mode == "full_auto":
        full_auto(args.file, args.app_package, args.app_activity)