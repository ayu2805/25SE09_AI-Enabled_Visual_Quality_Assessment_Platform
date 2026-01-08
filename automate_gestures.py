import subprocess
import re
import json
import time
import sys
import threading
import time

class AndroidAutomation:
    def __init__(self, output_file="touch_events.json"):
        self.output_file = output_file
        self.events = []
        self.screen_width = 0
        self.screen_height = 0
        self.max_x = 0
        self.max_y = 0
        self.device_event_path = ""

    def run_adb(self, command):
        # Run ADB command and return output
        result = subprocess.run(f"adb {command}", shell=True, capture_output=True, text=True)
        return result.stdout.strip()

    def get_screen_resolution(self):
        output = self.run_adb("shell wm size")
        match = re.search(r"Physical size: (\d+)x(\d+)", output)
        if match:
            self.screen_width = int(match.group(1))
            self.screen_height = int(match.group(2))
            print(f"Detected Screen Resolution: {self.screen_width}x{self.screen_height}")

    def get_touch_device_info(self):
        print("Scanning for touchscreen device...")
        output = self.run_adb("shell getevent -p")
        
        # Split output by "add device" to handle multiple devices clearly
        devices_raw = output.split("add device")
        
        potential_devices = []

        for block in devices_raw:
            if not block.strip():
                continue

            # Extract Event Path (e.g., /dev/input/event2)
            path_match = re.search(r"(/dev/input/event\d+)", block)
            if not path_match:
                continue
            path = path_match.group(1)

            # Check for Multi-Touch Axis (ABS_MT_POSITION_X)
            # Some devices use hex (0035), some use text names. We check for both.
            is_touch = False
            curr_max_x = 0
            curr_max_y = 0

            # Look for Max X
            x_match = re.search(r"(ABS_MT_POSITION_X|0035).*?max (\d+)", block, re.IGNORECASE)
            if x_match:
                curr_max_x = int(x_match.group(2))
                is_touch = True
            
            # Look for Max Y
            y_match = re.search(r"(ABS_MT_POSITION_Y|0036).*?max (\d+)", block, re.IGNORECASE)
            if y_match:
                curr_max_y = int(y_match.group(2))
            
            # If standard MT X not found, try generic ABS_X (older devices/drivers)
            if not is_touch:
                 x_match_gen = re.search(r"ABS_X.*?max (\d+)", block)
                 if x_match_gen:
                     curr_max_x = int(x_match_gen.group(1))
                     # We only treat ABS_X as touch if it also has ABS_Y and specific keywords
                     if "name:" in block and ("touch" in block.lower() or "screen" in block.lower()):
                        is_touch = True
                        y_match_gen = re.search(r"ABS_Y.*?max (\d+)", block)
                        if y_match_gen:
                            curr_max_y = int(y_match_gen.group(1))

            if is_touch:
                potential_devices.append({
                    "path": path,
                    "max_x": curr_max_x,
                    "max_y": curr_max_y,
                    "raw": block.split('\n')[1].strip() if len(block.split('\n')) > 1 else "Unknown"
                })

        # Selection Logic
        if not potential_devices:
            print("\nError: Could not auto-detect a touchscreen.")
            print("Please manually enter the event path (e.g., /dev/input/event2).")
            print("You can find this by running 'adb shell getevent -p' in your terminal.")
            manual_input = input("Enter path: ").strip()
            self.device_event_path = manual_input
            # Set defaults if manual
            self.max_x = self.screen_width 
            self.max_y = self.screen_height
        elif len(potential_devices) == 1:
            d = potential_devices[0]
            self.device_event_path = d['path']
            self.max_x = d['max_x']
            self.max_y = d['max_y']
            print(f"Auto-detected touchscreen: {self.device_event_path} (Max X: {self.max_x}, Max Y: {self.max_y})")
        else:
            print("\nMultiple touch devices found. Please select one:")
            for i, d in enumerate(potential_devices):
                print(f"[{i}] {d['path']} - {d['raw']}")
            sel = int(input("Select number: "))
            self.device_event_path = potential_devices[sel]['path']
            self.max_x = potential_devices[sel]['max_x']
            self.max_y = potential_devices[sel]['max_y']

    def scale_coords(self, x, y):
        if self.max_x == 0 or self.max_y == 0:
            return x, y
        scaled_x = int((x / self.max_x) * self.screen_width)
        scaled_y = int((y / self.max_y) * self.screen_height)
        return scaled_x, scaled_y

    def record(self):
        self.get_screen_resolution()
        self.get_touch_device_info()
        
        if not self.device_event_path:
            return

        print(f"\nRecording from {self.device_event_path}...")
        print("Perform your actions on the phone. Press Ctrl+C here to stop and save.")
        
        process = subprocess.Popen(
            ["adb", "shell", "getevent", "-l", self.device_event_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        current_x = 0
        current_y = 0
        start_x = 0
        start_y = 0
        start_time = 0
        is_touching = False

        try:
            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue

                # Parse X coordinate
                if "ABS_MT_POSITION_X" in line or "ABS_X" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        current_x = int(parts[-1], 16)
                
                # Parse Y coordinate
                elif "ABS_MT_POSITION_Y" in line or "ABS_Y" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        current_y = int(parts[-1], 16)
                
                # Parse Touch Events
                elif "BTN_TOUCH" in line:
                    if "DOWN" in line:
                        is_touching = True
                        start_x, start_y = current_x, current_y
                        start_time = time.time()
                    elif "UP" in line:
                        is_touching = False
                        end_time = time.time()
                        duration = (end_time - start_time) * 1000
                        
                        sx, sy = self.scale_coords(start_x, start_y)
                        ex, ey = self.scale_coords(current_x, current_y)

                        # Threshold to distinguish tap vs swipe
                        if abs(sx - ex) < 30 and abs(sy - ey) < 30:
                            event = {"type": "tap", "x": sx, "y": sy, "delay": 1.0}
                        else:
                            event = {"type": "swipe", "x1": sx, "y1": sy, "x2": ex, "y2": ey, "duration": int(duration), "delay": 1.0}
                        
                        print(f"Captured: {event}")
                        self.events.append(event)

        except KeyboardInterrupt:
            print("\nStopping recording...")
            process.terminate()
            self.save_events()

    def save_events(self):
        with open(self.output_file, 'w') as f:
            json.dump(self.events, f, indent=4)
        print(f"Saved {len(self.events)} events to {self.output_file}")

    def replay(self):
        try:
            with open(self.output_file, 'r') as f:
                self.events = json.load(f)
        except FileNotFoundError:
            print("No recording file found.")
            return

        print(f"Replaying {len(self.events)} events...")

        for event in self.events:
            time.sleep(2)
            print(f"Executing: {event['type']}")
            if event['type'] == 'tap':
                cmd = f"shell input tap {event['x']} {event['y']}"
            elif event['type'] == 'swipe':
                cmd = f"shell input swipe {event['x1']} {event['y1']} {event['x2']} {event['y2']} {event['duration']}"
            
            self.run_adb(cmd)
            time.sleep(event.get('delay', 1.0))
        
        print("Replay finished.")

if __name__ == "__main__":
    app = AndroidAutomation()
    
    if len(sys.argv) < 2:
        print("Usage: python script.py [record|replay]")
    elif sys.argv[1] == "record":
        app.record()
    elif sys.argv[1] == "replay":
        app.replay()