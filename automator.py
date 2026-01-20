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
from pathlib import Path
from textwrap import dedent
from collections import defaultdict

# --- Automation & ADB Section ---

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
    from appium import webdriver
    from appium.options.android import UiAutomator2Options
    from selenium.webdriver.support.ui import WebDriverWait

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


# --- AI & Visual Analysis Section ---

class ChangeAnalyzer:
    def __init__(self):
        import cv2
        import torch
        from transformers import BlipProcessor, BlipForConditionalGeneration
        import easyocr
        
        print("Loading AI Models (EasyOCR + BLIP)...")
        self.cv2 = cv2
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Initialize BLIP for Visual Captioning
        self.processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-large", use_fast=True)
        self.model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-large").to(self.device)
        
        # Initialize EasyOCR for Precision Text
        self.reader = easyocr.Reader(['en'], gpu=(self.device == "cuda"))
        print("Models Loaded.")

    def prepare_images(self, p1, p2):
        img1 = self.cv2.imread(str(p1))
        img2 = self.cv2.imread(str(p2))
        
        if img1 is None or img2 is None:
            return None, None

        if img1.shape != img2.shape:
            img2 = self.cv2.resize(img2, (img1.shape[1], img1.shape[0]))
        
        return img1, img2

    def get_diff_regions(self, img1, img2, ignore_height):
        from skimage.metrics import structural_similarity
        
        g1 = self.cv2.cvtColor(img1, self.cv2.COLOR_BGR2GRAY)
        g2 = self.cv2.cvtColor(img2, self.cv2.COLOR_BGR2GRAY)

        score, diff = structural_similarity(g1, g2, full=True)
        diff = (diff * 255).astype("uint8")
        
        mask = self.cv2.threshold(diff, 0, 255, self.cv2.THRESH_BINARY_INV | self.cv2.THRESH_OTSU)[1]
        
        if ignore_height > 0:
            mask[0:ignore_height, :] = 0
            
        kernel = self.cv2.getStructuringElement(self.cv2.MORPH_RECT, (5, 5))
        mask = self.cv2.morphologyEx(mask, self.cv2.MORPH_CLOSE, kernel)
        
        cnts = self.cv2.findContours(mask, self.cv2.RETR_EXTERNAL, self.cv2.CHAIN_APPROX_SIMPLE)
        return cnts[0] if len(cnts) == 2 else cnts[1], score

    def extract_text(self, image, bbox):
        x, y, w, h = bbox
        roi = image[y:y+h, x:x+w]
        
        # Padding for better OCR
        roi = self.cv2.copyMakeBorder(roi, 5, 5, 5, 5, self.cv2.BORDER_CONSTANT, value=[255, 255, 255])
        
        results = self.reader.readtext(roi, detail=0)
        return " ".join(results).strip()

    def describe_roi(self, image, bbox):
        from PIL import Image
        x, y, w, h = bbox
        roi = image[y:y+h, x:x+w]
        rgb = self.cv2.cvtColor(roi, self.cv2.COLOR_BGR2RGB)
        inputs = self.processor(Image.fromarray(rgb), return_tensors="pt").to(self.device)
        
        with self.torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=30)
        
        return self.processor.decode(out[0], skip_special_tokens=True)

def compare_versions(package, v1, v2, threshold_area=150, ignore_top=100):
    base_dir = Path("screenshots") / package
    dir1 = base_dir / v1
    dir2 = base_dir / v2
    
    if not dir1.exists() or not dir2.exists():
        print(f"Error: Missing screenshots for {v1} or {v2}")
        return

    imgs1 = sorted(list(dir1.glob("*.png")))
    imgs2 = sorted(list(dir2.glob("*.png")))
    
    min_len = min(len(imgs1), len(imgs2))
    imgs1 = imgs1[:min_len]
    imgs2 = imgs2[:min_len]

    print(f"Initializing Analysis for {min_len} pairs...")
    analyzer = ChangeAnalyzer()
    
    output_dir = Path("results") / f"{package}_{v1}_vs_{v2}_{int(time.time())}"
    output_dir.mkdir(parents=True, exist_ok=True)

    findings = {
        "text_changes": defaultdict(list),
        "visual_changes": defaultdict(list),
        "layout_shifts": defaultdict(list)
    }

    for idx, (p1, p2) in enumerate(zip(imgs1, imgs2), 1):
        print(f"Comparing pair {idx}: {p1.name} vs {p2.name}...")
        
        im1, im2 = analyzer.prepare_images(p1, p2)
        if im1 is None: continue
        
        contours, ssim = analyzer.get_diff_regions(im1, im2, ignore_top)
        
        if ssim > 0.995:
            continue
        
        vis_img = im2.copy()
        
        for c in contours:
            x, y, w, h = analyzer.cv2.boundingRect(c)
            if w * h < threshold_area:
                continue
            
            bbox = (x, y, w, h)
            
            text_v1 = analyzer.extract_text(im1, bbox)
            text_v2 = analyzer.extract_text(im2, bbox)
            
            if text_v1 != text_v2:
                change_desc = f"'{text_v1}' -> '{text_v2}'"
                findings["text_changes"][change_desc].append(f"Screen {idx}")
                color = (255, 0, 0) # Blue for Text
                label = "Text Diff"
            else:
                desc_v1 = analyzer.describe_roi(im1, bbox)
                desc_v2 = analyzer.describe_roi(im2, bbox)
                
                if desc_v1 == desc_v2:
                    change_desc = f"Layout Shift: {desc_v2}"
                    findings["layout_shifts"][change_desc].append(f"Screen {idx}")
                    color = (0, 255, 255)
                    label = "Layout"
                else:
                    change_desc = f"{desc_v1} -> {desc_v2}"
                    findings["visual_changes"][change_desc].append(f"Screen {idx}")
                    color = (0, 0, 255)
                    label = "Visual"

            analyzer.cv2.rectangle(vis_img, (x, y), (x+w, y+h), color, 2)
            analyzer.cv2.putText(vis_img, label, (x, y-5), analyzer.cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        vis_path = output_dir / f"diff_screen_{idx}.jpg"
        analyzer.cv2.imwrite(str(vis_path), vis_img)

    report_lines = []
    report_lines.append(f"Compressed Comparison Report: {package}")
    report_lines.append(f"Versions: {v1} vs {v2}")
    report_lines.append(f"Total Screens Compared: {min_len}")
    report_lines.append("=" * 50)
    
    if findings["text_changes"]:
        report_lines.append("\n[Textual Changes]")
        for desc, screens in findings["text_changes"].items():
            scr_str = ", ".join(screens)
            report_lines.append(f" - {desc} [Found in: {scr_str}]")

    if findings["visual_changes"]:
        report_lines.append("\n[Visual Content Changes]")
        for desc, screens in findings["visual_changes"].items():
            scr_str = ", ".join(screens)
            report_lines.append(f" - {desc} [Found in: {scr_str}]")

    if findings["layout_shifts"]:
        report_lines.append("\n[Layout/Design Shifts]")
        for desc, screens in findings["layout_shifts"].items():
            scr_str = ", ".join(screens)
            report_lines.append(f" - Element moved/resized ({desc}) [Found in: {scr_str}]")

    final_report_path = output_dir / "final_compressed_report.txt"
    with open(final_report_path, "w") as f:
        f.write("\n".join(report_lines))

    print(f"\nAnalysis Complete.")
    print(f"Compressed Report Saved: {final_report_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Android Automation & AI Visual Comparison")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    p_record = subparsers.add_parser("record")
    p_record.add_argument("-f", "--file", default="touch_events.json")

    p_replay = subparsers.add_parser("replay")
    p_replay.add_argument("-f", "--file", default="touch_events.json")

    p_monitor = subparsers.add_parser("monitor")
    p_monitor.add_argument("app_package")
    p_monitor.add_argument("app_activity")

    p_auto = subparsers.add_parser("full_auto")
    p_auto.add_argument("app_package")
    p_auto.add_argument("app_activity")
    p_auto.add_argument("-f", "--file", default="touch_events.json")

    p_compare = subparsers.add_parser("compare")
    p_compare.add_argument("app_package")
    p_compare.add_argument("version1")
    p_compare.add_argument("version2")
    p_compare.add_argument("--ignore-top", type=int, default=100)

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
    elif args.mode == "compare":
        compare_versions(args.app_package, args.version1, args.version2, ignore_top=args.ignore_top)