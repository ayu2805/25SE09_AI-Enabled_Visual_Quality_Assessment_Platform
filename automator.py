import subprocess
import re
import time
import os
import hashlib
import logging
import threading
import psycopg2
import psycopg2.errors
import numpy as np
from contextlib import contextmanager
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from psycopg2.extras import Json
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Constants ---
APPIUM_URL = "http://localhost:4723"
BLIP_MODEL_NAME = "Salesforce/blip-image-captioning-large"
TAP_THRESHOLD_PX = 30
APPIUM_CMD_TIMEOUT = 3600
MONITOR_POLL_INTERVAL = 1
REPLAY_STEP_DELAY = 1.5
SSIM_SKIP_THRESHOLD = 0.995
MIN_CONTOUR_AREA = 150
DIFF_BORDER_PAD = 5

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ACTIVE_SESSIONS = {}
DB_CONFIG = {
    "dbname": os.environ.get("DB_NAME", "25SE09"),
    "user": os.environ.get("DB_USER", "postgres"),
    "password": os.environ.get("DB_PASS", "password"),
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": os.environ.get("DB_PORT", "5432")
}

def get_db(**overrides):
    config = {**DB_CONFIG, **overrides}
    return psycopg2.connect(**config)

@contextmanager
def db_connection(**overrides):
    conn = get_db(**overrides)
    try:
        yield conn
    finally:
        conn.close()

def run_adb(command):
    result = subprocess.run(f"adb {command}", shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def get_device_info():
    size_out = run_adb("shell wm size")
    size_match = re.search(r"(\d+)x(\d+)", size_out)
    if not size_match:
        return None
    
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
    return None

def recording_task(name, stop_event):
    info = get_device_info()
    if not info:
        logger.warning("Device not found")
        return

    sw, sh, path, mx, my, model, codename = info
    logger.info("Recording started: %s", name)
    
    proc = subprocess.Popen(["adb", "shell", "getevent", "-l", path], stdout=subprocess.PIPE, text=True)
    events = []
    cx, cy, sx, sy, st = 0, 0, 0, 0, 0

    try:
        while not stop_event.is_set():
            line = proc.stdout.readline()
            if not line:
                break
            
            if "ABS_MT_POSITION_X" in line: cx = int(line.split()[-1], 16)
            elif "ABS_MT_POSITION_Y" in line: cy = int(line.split()[-1], 16)
            elif "BTN_TOUCH" in line:
                if "DOWN" in line:
                    sx, sy, st = cx, cy, time.time()
                else:
                    duration = int((time.time() - st) * 1000)
                    x1, y1 = int((sx/mx)*sw), int((sy/my)*sh)
                    x2, y2 = int((cx/mx)*sw), int((cy/my)*sh)
                    
                    if abs(x1-x2) < TAP_THRESHOLD_PX and abs(y1-y2) < TAP_THRESHOLD_PX:
                        ev = {"type": "tap", "x": x1, "y": y1}
                    else:
                        ev = {"type": "swipe", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "dur": duration}
                    
                    events.append(ev)
    finally:
        proc.terminate()
        with db_connection() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO touch_events (name, events) VALUES (%s, %s)", (name, Json(events)))
            conn.commit()
            cur.close()
        logger.info("Recording saved: %s", name)

def replay_task(name):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT events FROM touch_events WHERE name = %s ORDER BY created_at DESC LIMIT 1", (name,))
        row = cur.fetchone()
        cur.close()

    if not row:
        return

    events = row[0]
    for ev in events:
        if ev['type'] == 'tap':
            run_adb(f"shell input tap {ev['x']} {ev['y']}")
        else:
            run_adb(f"shell input swipe {ev['x1']} {ev['y1']} {ev['x2']} {ev['y2']} {ev['dur']}")
        time.sleep(REPLAY_STEP_DELAY)

def monitor_task(package, activity, stop_event):
    from appium import webdriver
    from appium.options.android import UiAutomator2Options
    from selenium.webdriver.support.ui import WebDriverWait

    version = "unknown"
    try:
        output = run_adb(f"shell dumpsys package {package}")
        match = re.search(r"versionName=([^\s]+)", output)
        if match: version = match.group(1)
    except (subprocess.SubprocessError, ValueError) as e:
        logger.warning("Could not determine app version: %s", e)

    options = UiAutomator2Options()
    options.platform_name = 'Android'
    options.automation_name = 'UiAutomator2'
    options.device_name = 'Android Device'
    options.app_package = package
    options.app_activity = activity
    options.no_reset = True
    options.new_command_timeout = APPIUM_CMD_TIMEOUT

    driver = None
    try:
        driver = webdriver.Remote(APPIUM_URL, options=options)
        seen_hashes = set()

        WebDriverWait(driver, 60).until(lambda d: d.current_package == package)

        with db_connection() as conn:
            while not stop_event.is_set():
                try:
                    if driver.current_package != package:
                        time.sleep(MONITOR_POLL_INTERVAL)
                        continue

                    png_data = driver.get_screenshot_as_png()
                    current_hash = hashlib.md5(png_data).hexdigest()

                    if current_hash not in seen_hashes:
                        cur = conn.cursor()
                        cur.execute(
                            "INSERT INTO screenshots (package, version, image_hash, image_data) VALUES (%s, %s, %s, %s)",
                            (package, version, current_hash, psycopg2.Binary(png_data))
                        )
                        conn.commit()
                        cur.close()
                        seen_hashes.add(current_hash)

                    time.sleep(MONITOR_POLL_INTERVAL)
                except Exception as e:
                    logger.error("Monitor loop error: %s", e)
                    break
    except Exception as e:
        logger.error("Monitor failed: %s", e)
    finally:
        if driver is not None:
            driver.quit()

class ChangeAnalyzer:
    def __init__(self):
        import cv2
        import torch
        from transformers import BlipProcessor, BlipForConditionalGeneration
        import easyocr
        
        self.cv2 = cv2
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.processor = BlipProcessor.from_pretrained(BLIP_MODEL_NAME, use_fast=True)
        self.model = BlipForConditionalGeneration.from_pretrained(BLIP_MODEL_NAME).to(self.device)
        self.reader = easyocr.Reader(['en'], gpu=(self.device == "cuda"))

    def decode_image(self, img_bytes):
        nparr = np.frombuffer(img_bytes, np.uint8)
        return self.cv2.imdecode(nparr, self.cv2.IMREAD_COLOR)

    def prepare_images(self, img1, img2):
        if img1 is None or img2 is None: return None, None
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
        if ignore_height > 0: mask[0:ignore_height, :] = 0
        kernel = self.cv2.getStructuringElement(self.cv2.MORPH_RECT, (5, 5))
        mask = self.cv2.morphologyEx(mask, self.cv2.MORPH_CLOSE, kernel)
        cnts = self.cv2.findContours(mask, self.cv2.RETR_EXTERNAL, self.cv2.CHAIN_APPROX_SIMPLE)
        return cnts[0] if len(cnts) == 2 else cnts[1], score

    def extract_text(self, image, bbox):
        x, y, w, h = bbox
        roi = image[y:y+h, x:x+w]
        roi = self.cv2.copyMakeBorder(roi, DIFF_BORDER_PAD, DIFF_BORDER_PAD, DIFF_BORDER_PAD, DIFF_BORDER_PAD, self.cv2.BORDER_CONSTANT, value=[255, 255, 255])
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

def compare_task(package, v1, v2, ignore_top):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT image_data FROM screenshots WHERE package=%s AND version=%s ORDER BY created_at", (package, v1))
        v1_rows = cur.fetchall()
        cur.execute("SELECT image_data FROM screenshots WHERE package=%s AND version=%s ORDER BY created_at", (package, v2))
        v2_rows = cur.fetchall()

        if not v1_rows or not v2_rows:
            return

        analyzer = ChangeAnalyzer()
        findings = {
            "text_changes": defaultdict(list),
            "visual_changes": defaultdict(list),
            "layout_shifts": defaultdict(list)
        }
        diff_artifacts = []

        min_len = min(len(v1_rows), len(v2_rows))

        for idx in range(min_len):
            im1 = analyzer.decode_image(v1_rows[idx][0])
            im2 = analyzer.decode_image(v2_rows[idx][0])
            im1, im2 = analyzer.prepare_images(im1, im2)
            if im1 is None: continue

            contours, ssim = analyzer.get_diff_regions(im1, im2, ignore_top)
            if ssim > SSIM_SKIP_THRESHOLD: continue

            vis_img = im2.copy()

            for c in contours:
                x, y, w, h = analyzer.cv2.boundingRect(c)
                if w * h < MIN_CONTOUR_AREA: continue
                bbox = (x, y, w, h)

                text_v1 = analyzer.extract_text(im1, bbox)
                text_v2 = analyzer.extract_text(im2, bbox)

                if text_v1 != text_v2:
                    desc = f"'{text_v1}' -> '{text_v2}'"
                    findings["text_changes"][desc].append(f"Screen {idx+1}")
                    color, label = (255, 0, 0), "Text Diff"
                else:
                    d1 = analyzer.describe_roi(im1, bbox)
                    d2 = analyzer.describe_roi(im2, bbox)
                    if d1 == d2:
                        desc = f"Layout Shift: {d2}"
                        findings["layout_shifts"][desc].append(f"Screen {idx+1}")
                        color, label = (0, 255, 255), "Layout"
                    else:
                        desc = f"{d1} -> {d2}"
                        findings["visual_changes"][desc].append(f"Screen {idx+1}")
                        color, label = (0, 0, 255), "Visual"

                analyzer.cv2.rectangle(vis_img, (x, y), (x+w, y+h), color, 2)
                analyzer.cv2.putText(vis_img, label, (x, y-5), analyzer.cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

            res, enc = analyzer.cv2.imencode('.jpg', vis_img)
            if res:
                diff_artifacts.append((f"diff_screen_{idx+1}.jpg", enc.tobytes()))

        report_lines = [f"Comparison: {package} ({v1} vs {v2})", "="*50]
        for k, v in findings.items():
            if v:
                report_lines.append(f"\n[{k.replace('_', ' ').title()}]")
                for desc, screens in v.items():
                    report_lines.append(f" - {desc} [Screens: {', '.join(screens)}]")

        final_report = "\n".join(report_lines)
        cur.execute("INSERT INTO comparison_reports (package, v1, v2, report_text) VALUES (%s, %s, %s, %s) RETURNING id", (package, v1, v2, final_report))
        rid = cur.fetchone()[0]

        for name, data in diff_artifacts:
            cur.execute("INSERT INTO comparison_artifacts (report_id, image_name, image_data) VALUES (%s, %s, %s)", (rid, name, psycopg2.Binary(data)))

        conn.commit()
        cur.close()

class RecordRequest(BaseModel):
    name: str

class MonitorRequest(BaseModel):
    package: str
    activity: str

class CompareRequest(BaseModel):
    package: str
    v1: str
    v2: str
    ignore_top: int = 100

@app.post("/record/start")
def start_record(req: RecordRequest, background_tasks: BackgroundTasks):
    if "recording" in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="Recording already in progress")
    
    stop_event = threading.Event()
    ACTIVE_SESSIONS["recording"] = stop_event
    background_tasks.add_task(recording_task, req.name, stop_event)
    return {"status": "started", "name": req.name}

@app.post("/record/stop")
def stop_record():
    if "recording" not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="No recording active")
    
    ACTIVE_SESSIONS["recording"].set()
    del ACTIVE_SESSIONS["recording"]
    return {"status": "stopped"}

@app.get("/recordings")
def get_recordings():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, events, created_at FROM touch_events ORDER BY created_at DESC")
        rows = cur.fetchall()
        cur.close()
    return [
        {
            "id": r[0],
            "name": r[1],
            "event_count": len(r[2]) if r[2] else 0,
            "date": r[3]
        }
        for r in rows
    ]

@app.post("/replay/{name}")
def start_replay(name: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(replay_task, name)
    return {"status": "replay_queued", "name": name}

@app.post("/monitor/start")
def start_monitor(req: MonitorRequest, background_tasks: BackgroundTasks):
    if "monitoring" in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="Monitoring already in progress")
    
    stop_event = threading.Event()
    ACTIVE_SESSIONS["monitoring"] = stop_event
    background_tasks.add_task(monitor_task, req.package, req.activity, stop_event)
    return {"status": "monitoring_started", "package": req.package}

@app.post("/monitor/stop")
def stop_monitor():
    if "monitoring" not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="No monitoring active")
    
    ACTIVE_SESSIONS["monitoring"].set()
    del ACTIVE_SESSIONS["monitoring"]
    return {"status": "monitoring_stopped"}

@app.post("/compare")
def start_comparison(req: CompareRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(compare_task, req.package, req.v1, req.v2, req.ignore_top)
    return {"status": "comparison_queued"}

@app.get("/reports")
def get_reports():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, package, v1, v2, created_at FROM comparison_reports ORDER BY created_at DESC")
        rows = cur.fetchall()
        cur.close()
    return [{"id": r[0], "package": r[1], "v1": r[2], "v2": r[3], "date": r[4]} for r in rows]

@app.get("/reports/{report_id}")
def get_report_detail(report_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT report_text FROM comparison_reports WHERE id = %s", (report_id,))
        row = cur.fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        cur.execute("SELECT id, image_name FROM comparison_artifacts WHERE report_id = %s", (report_id,))
        artifacts = [{"id": r[0], "name": r[1], "url": f"/artifacts/{r[0]}"} for r in cur.fetchall()]

        cur.close()
    return {"report": row[0], "artifacts": artifacts}

@app.get("/artifacts/{artifact_id}")
def get_artifact(artifact_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT image_data FROM comparison_artifacts WHERE id = %s", (artifact_id,))
        row = cur.fetchone()
        cur.close()

    if not row:
        raise HTTPException(status_code=404, detail="Image not found")

    return Response(content=row[0], media_type="image/jpeg")

@app.get("/screenshots")
def get_screenshots():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, package, version, image_hash, created_at FROM screenshots ORDER BY created_at DESC"
        )
        rows = cur.fetchall()
        cur.close()
    return [
        {
            "id": r[0],
            "package": r[1],
            "version": r[2],
            "image_hash": r[3],
            "date": r[4],
        }
        for r in rows
    ]

@app.get("/available-data")
def get_available_data():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT package, version FROM screenshots ORDER BY version")
        rows = cur.fetchall()
        cur.close()
    if not rows:
        return []
    return [{"package": r[0], "version": r[1]} for r in rows]

@app.get("/screenshots/{screenshot_id}")
def get_screenshot_image(screenshot_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT image_data FROM screenshots WHERE id=%s", (screenshot_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return Response(content=bytes(row[0]), media_type="image/png")

if __name__ == "__main__":
    import uvicorn

    try:
        with db_connection(dbname="postgres") as conn:
            conn.autocommit = True
            cur = conn.cursor()
            cur.execute(f"CREATE DATABASE \"{DB_CONFIG['dbname']}\"")
            cur.close()
    except psycopg2.errors.DuplicateDatabase:
        logger.info("Database already exists")
    except psycopg2.Error as e:
        logger.warning("Database creation skipped: %s", e)

    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS touch_events (
                id SERIAL PRIMARY KEY,
                name TEXT,
                events JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS screenshots (
                id SERIAL PRIMARY KEY,
                package TEXT,
                version TEXT,
                image_hash TEXT,
                image_data BYTEA,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS comparison_reports (
                id SERIAL PRIMARY KEY,
                package TEXT,
                v1 TEXT,
                v2 TEXT,
                report_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS comparison_artifacts (
                id SERIAL PRIMARY KEY,
                report_id INTEGER REFERENCES comparison_reports(id),
                image_name TEXT,
                image_data BYTEA
            );
        """)
        conn.commit()

    appium_proc = subprocess.Popen(['appium'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True)
    try:
        uvicorn.run(app, host="0.0.0.0", port=8000)
    finally:
        appium_proc.terminate()