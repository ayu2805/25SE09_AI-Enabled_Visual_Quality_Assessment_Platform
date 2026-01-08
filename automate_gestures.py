import subprocess
import re
import json
import time
import sys
import argparse

def run_adb(command):
    result = subprocess.run(f"adb {command}", shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def get_device_info():
    size_out = run_adb("shell wm size")
    size_match = re.search(r"(\d+)x(\d+)", size_out)
    if not size_match:
        print("No device found via ADB.")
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
                max_x = int(re.search(r"0035.*?max (\d+)", block).group(1))
                max_y = int(re.search(r"0036.*?max (\d+)", block).group(1))
                return sw, sh, path, max_x, max_y, model, codename
            
    print("Touch device not found.")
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
    with open(filename, 'r') as f:
        for ev in json.load(f):
            print(f"Doing: {ev['type']}")
            if ev['type'] == 'tap':
                run_adb(f"shell input tap {ev['x']} {ev['y']}")
            else:
                run_adb(f"shell input swipe {ev['x1']} {ev['y1']} {ev['x2']} {ev['y2']} {ev['dur']}")
            time.sleep(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["record", "replay"])
    parser.add_argument("-f", "--file", default="touch_events.json")
    args = parser.parse_args()
    
    if args.mode == "record": record(args.file)
    else: replay(args.file)