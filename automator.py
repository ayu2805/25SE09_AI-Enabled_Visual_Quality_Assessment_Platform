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
import cv2
from ollama import chat
from contextlib import contextmanager
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from psycopg2.extras import Json
from typing import List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Constants ---
APPIUM_URL = "http://localhost:4723"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:27b")
TAP_THRESHOLD_PX = 30
APPIUM_CMD_TIMEOUT = 3600
MONITOR_POLL_INTERVAL = 1
REPLAY_STEP_DELAY = 1.5
DIFF_THRESHOLD = 30
MORPH_KERNEL_SIZE = 7
DILATE_ITERATIONS = 3
CLOSE_ITERATIONS = 3
IGNORE_TOP_PX = 100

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

    # Fetch the latest touch events from the database
    touch_events = []
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT events FROM touch_events ORDER BY created_at DESC LIMIT 1")
        row = cur.fetchone()
        cur.close()
    if row and row[0]:
        touch_events = row[0]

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
            if not stop_event.is_set():
                try:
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
                except Exception as e:
                    logger.error("Initial screenshot error: %s", e)

            for ev in touch_events:
                if stop_event.is_set():
                    break

                try:
                    if ev['type'] == 'tap':
                        run_adb(f"shell input tap {ev['x']} {ev['y']}")
                    else:
                        run_adb(f"shell input swipe {ev['x1']} {ev['y1']} {ev['x2']} {ev['y2']} {ev['dur']}")

                    time.sleep(REPLAY_STEP_DELAY)

                    if driver.current_package != package:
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
                except Exception as e:
                    logger.error("Monitor loop error: %s", e)
                    break
    except Exception as e:
        logger.error("Monitor failed: %s", e)
    finally:
        if driver is not None:
            driver.quit()


class ChangeAnalyzer:
    """Compares screenshot pairs using Ollama (LLM) for semantic diff
    descriptions and OpenCV absdiff + contour detection for visual
    region highlighting."""

    def decode_image(self, img_bytes):
        nparr = np.frombuffer(img_bytes, np.uint8)
        return cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    def prepare_images(self, img1, img2):
        if img1 is None or img2 is None:
            return None, None
        if img1.shape != img2.shape:
            h = min(img1.shape[0], img2.shape[0])
            w = min(img1.shape[1], img2.shape[1])
            img1 = cv2.resize(img1, (w, h))
            img2 = cv2.resize(img2, (w, h))
        return img1, img2

    def get_diff_regions(self, img1, img2, ignore_height):
        """Return contours of differing regions and the thresholded mask."""
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

        diff = cv2.absdiff(gray1, gray2)
        _, thresh = cv2.threshold(diff, DIFF_THRESHOLD, 255, cv2.THRESH_BINARY)

        if ignore_height > 0:
            thresh[0:ignore_height, :] = 0

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (MORPH_KERNEL_SIZE, MORPH_KERNEL_SIZE))
        thresh = cv2.dilate(thresh, kernel, iterations=DILATE_ITERATIONS)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=CLOSE_ITERATIONS)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return contours

    def describe_differences(self, img1_bytes, img2_bytes, ignore_top=IGNORE_TOP_PX, tmp_dir="/tmp"):
        """Send both images to Ollama and return an LLM-generated
        description of every visual difference."""
        path1 = os.path.join(tmp_dir, "compare_v1.png")
        path2 = os.path.join(tmp_dir, "compare_v2.png")

        if ignore_top > 0:
            im1 = self.decode_image(img1_bytes)
            im2 = self.decode_image(img2_bytes)
            if im1 is not None:
                im1 = im1[ignore_top:, :]
                _, buf1 = cv2.imencode('.png', im1)
                img1_bytes = buf1.tobytes()
            if im2 is not None:
                im2 = im2[ignore_top:, :]
                _, buf2 = cv2.imencode('.png', im2)
                img2_bytes = buf2.tobytes()

        with open(path1, "wb") as f:
            f.write(img1_bytes)
        with open(path2, "wb") as f:
            f.write(img2_bytes)

        try:
            response = chat(
                model=OLLAMA_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": (
                            "You are an expert image comparison assistant.\n"
                            "I am providing two images. Carefully examine both and "
                            "list ALL visual differences between Image 1 and Image 2.\n"
                            "For each difference, describe the approximate location in the image "
                            "(e.g., top-left, center, bottom-right) and what changed.\n"
                            "Be precise and specific, and return your answer as numbered points only, "
                            "without any extra messages."
                        ),
                        "images": [path1, path2],
                    }
                ],
            )
            return response.message.content
        except Exception as e:
            logger.error("Ollama comparison failed: %s", e)
            return f"(LLM comparison unavailable: {e})"
        finally:
            for p in (path1, path2):
                try:
                    os.remove(p)
                except OSError:
                    pass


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
        diff_artifacts = []
        all_llm_descriptions = []

        min_len = min(len(v1_rows), len(v2_rows))

        for idx in range(min_len):
            raw1 = bytes(v1_rows[idx][0])
            raw2 = bytes(v2_rows[idx][0])

            im1 = analyzer.decode_image(raw1)
            im2 = analyzer.decode_image(raw2)
            im1, im2 = analyzer.prepare_images(im1, im2)
            if im1 is None:
                continue

            contours = analyzer.get_diff_regions(im1, im2, ignore_top)

            if not contours:
                continue

            llm_desc = analyzer.describe_differences(raw1, raw2, ignore_top=ignore_top)
            all_llm_descriptions.append(f"Screen {idx + 1}:\n{llm_desc}")

            annotated_img1 = im1.copy()
            annotated_img2 = im2.copy()

            for diff_num, contour in enumerate(contours, start=1):
                x, y, w, h = cv2.boundingRect(contour)

                cv2.drawContours(annotated_img1, [contour], -1, (0, 255, 0), 2)
                cv2.drawContours(annotated_img2, [contour], -1, (0, 255, 0), 2)

                cv2.rectangle(annotated_img1, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.rectangle(annotated_img2, (x, y), (x + w, y + h), (0, 0, 255), 2)

                cv2.putText(annotated_img1, f"#{diff_num}", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                cv2.putText(annotated_img2, f"#{diff_num}", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            side_by_side = np.hstack((annotated_img1, annotated_img2))
            res, enc = cv2.imencode('.jpg', side_by_side)
            if res:
                diff_artifacts.append((f"diff_screen_{idx + 1}.jpg", enc.tobytes()))

        report_lines = [f"Comparison: {package} ({v1} vs {v2})", "=" * 50]

        if all_llm_descriptions:
            report_lines.append("[LLM-Detected Differences]")
            for desc in all_llm_descriptions:
                report_lines.append(desc)
        else:
            report_lines.append("No visual differences detected.")

        final_report = "\n\n".join(report_lines)
        cur.execute(
            "INSERT INTO comparison_reports (package, v1, v2, report_text) VALUES (%s, %s, %s, %s) RETURNING id",
            (package, v1, v2, final_report)
        )
        rid = cur.fetchone()[0]

        for name, data in diff_artifacts:
            cur.execute(
                "INSERT INTO comparison_artifacts (report_id, image_name, image_data) VALUES (%s, %s, %s)",
                (rid, name, psycopg2.Binary(data))
            )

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
    ignore_top: int = IGNORE_TOP_PX

class ChangeLabel(BaseModel):
    screen_number: int
    change_number: int
    change_text: str
    label: str

class SaveLabelsRequest(BaseModel):
    labels: List[ChangeLabel]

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

@app.delete("/recordings/{recording_id}")
def delete_recording(recording_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM touch_events WHERE id = %s RETURNING id", (recording_id,))
        row = cur.fetchone()
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Recording not found")
    return {"status": "deleted", "id": recording_id}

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

@app.delete("/reports/{report_id}")
def delete_report(report_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        # Delete child artifacts first (FK constraint)
        cur.execute("DELETE FROM comparison_artifacts WHERE report_id = %s", (report_id,))
        cur.execute("DELETE FROM comparison_reports WHERE id = %s RETURNING id", (report_id,))
        row = cur.fetchone()
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"status": "deleted", "id": report_id}

@app.get("/reports/{report_id}/labels")
def get_report_labels(report_id: int):
    """Retrieve all change labels for a report."""
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT screen_number, change_number, change_text, label "
            "FROM change_labels WHERE report_id = %s ORDER BY screen_number, change_number",
            (report_id,)
        )
        rows = cur.fetchall()
        cur.close()
    return [
        {
            "screen_number": r[0],
            "change_number": r[1],
            "change_text": r[2],
            "label": r[3],
        }
        for r in rows
    ]


@app.put("/reports/{report_id}/labels")
def save_report_labels(report_id: int, req: SaveLabelsRequest):
    """Upsert change labels for a report (insert or update on conflict)."""
    with db_connection() as conn:
        cur = conn.cursor()
        # Verify report exists
        cur.execute("SELECT id FROM comparison_reports WHERE id = %s", (report_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Report not found")

        for lbl in req.labels:
            cur.execute(
                """
                INSERT INTO change_labels (report_id, screen_number, change_number, change_text, label)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (report_id, screen_number, change_number)
                DO UPDATE SET label = EXCLUDED.label, change_text = EXCLUDED.change_text
                """,
                (report_id, lbl.screen_number, lbl.change_number, lbl.change_text, lbl.label),
            )
        conn.commit()
        cur.close()
    return {"status": "saved", "count": len(req.labels)}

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

@app.delete("/screenshots/{screenshot_id}")
def delete_screenshot(screenshot_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM screenshots WHERE id = %s RETURNING id", (screenshot_id,))
        row = cur.fetchone()
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return {"status": "deleted", "id": screenshot_id}

@app.delete("/screenshots")
def delete_screenshots_bulk(package: str = None, version: str = None):
    """Delete screenshots filtered by package and/or version.
    If neither is provided, deletes ALL screenshots."""
    with db_connection() as conn:
        cur = conn.cursor()
        conditions = []
        params = []
        if package:
            conditions.append("package = %s")
            params.append(package)
        if version:
            conditions.append("version = %s")
            params.append(version)

        where_clause = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        cur.execute(f"DELETE FROM screenshots{where_clause} RETURNING id", params)
        deleted = cur.fetchall()
        conn.commit()
        cur.close()
    return {"status": "deleted", "count": len(deleted)}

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

@app.get("/screenshot-count")
def get_screenshot_count(package: str, version: str):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM screenshots WHERE package = %s AND version = %s",
            (package, version)
        )
        count = cur.fetchone()[0]
        cur.close()
    return {"package": package, "version": version, "count": count}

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
            CREATE TABLE IF NOT EXISTS change_labels (
                id SERIAL PRIMARY KEY,
                report_id INTEGER NOT NULL REFERENCES comparison_reports(id) ON DELETE CASCADE,
                screen_number INTEGER NOT NULL,
                change_number INTEGER NOT NULL,
                change_text TEXT NOT NULL,
                label VARCHAR(20) NOT NULL DEFAULT 'needs_review',
                created_at TIMESTAMP DEFAULT NOW(),
                UNIQUE(report_id, screen_number, change_number)
            );
        """)
        conn.commit()

    appium_proc = subprocess.Popen(['appium'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True)
    try:
        uvicorn.run(app, host="0.0.0.0", port=8000)
    finally:
        appium_proc.terminate()