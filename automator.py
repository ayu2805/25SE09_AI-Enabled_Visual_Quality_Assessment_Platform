import subprocess
import re
import time
import os
import hashlib
import logging
import threading
import glob
import tempfile
import shutil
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
from typing import List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:27b")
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
    "user": os.environ.get("DB_USER"),
    "password": os.environ.get("DB_PASS"),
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


def extract_app_id(yaml_content):
    for line in yaml_content.splitlines():
        match = re.match(r'^\s*appId\s*:\s*(\S+)', line)
        if match:
            return match.group(1)
    return None


def detect_version(package):
    try:
        output = subprocess.run(
            f"adb shell dumpsys package {package}",
            shell=True, capture_output=True, text=True
        ).stdout.strip()
        match = re.search(r"versionName=([^\s]+)", output)
        if match:
            return match.group(1)
    except Exception as e:
        logger.warning("Could not determine app version: %s", e)
    return "unknown"

def monitor_task(flow_id, stop_event):
    """Run a Maestro YAML flow from the database and collect screenshots."""

    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT content FROM maestro_flows WHERE id = %s", (flow_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        logger.error("Maestro flow not found in database: id=%s", flow_id)
        ACTIVE_SESSIONS.pop("monitoring", None)
        return
    yaml_content = row[0]

    package = extract_app_id(yaml_content)
    if not package:
        logger.error("No appId found in YAML flow (id=%s)", flow_id)
        ACTIVE_SESSIONS.pop("monitoring", None)
        return

    version = detect_version(package)
    logger.info("Detected package=%s version=%s", package, version)

    output_dir = tempfile.mkdtemp(prefix="maestro_")
    yaml_file = os.path.join(output_dir, "flow.yaml")
    screenshots_dir = os.path.join(output_dir, "screenshots")
    logger.info("Maestro output directory: %s", output_dir)

    try:
        with open(yaml_file, "w") as f:
            f.write(yaml_content)

        logger.info("Running Maestro flow (id=%s) for package %s", flow_id, package)
        result = subprocess.run(
            ["maestro", "test", yaml_file, "--test-output-dir", output_dir],
            capture_output=True,
            text=True,
            timeout=600
        )

        if result.returncode != 0:
            logger.error("Maestro flow failed (exit %d): %s", result.returncode, result.stderr)
        else:
            logger.info("Maestro flow completed successfully")

        if stop_event.is_set():
            return

        screenshot_files = sorted(glob.glob(os.path.join(screenshots_dir, "*.png")))
        logger.info("Found %d screenshot(s) from Maestro", len(screenshot_files))

        seen_hashes = set()
        with db_connection() as conn:
            for filepath in screenshot_files:
                if stop_event.is_set():
                    break
                try:
                    with open(filepath, "rb") as f:
                        png_data = f.read()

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
                        logger.info("Stored screenshot: %s (hash: %s)", os.path.basename(filepath), current_hash)
                except Exception as e:
                    logger.error("Error storing screenshot %s: %s", filepath, e)

    except subprocess.TimeoutExpired:
        logger.error("Maestro flow timed out")
    except Exception as e:
        logger.error("Monitor task failed: %s", e)
    finally:
        shutil.rmtree(output_dir, ignore_errors=True)
        ACTIVE_SESSIONS.pop("monitoring", None)
        logger.info("Monitor session cleaned up")

class ChangeAnalyzer:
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

class MaestroFlowRequest(BaseModel):
    name: str
    content: str

class MaestroFlowUpdateRequest(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None

class MonitorRequest(BaseModel):
    flow_id: int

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

@app.post("/flows")
def create_flow(req: MaestroFlowRequest):
    if not extract_app_id(req.content):
        raise HTTPException(status_code=400, detail="YAML must contain an 'appId' line (e.g. appId: com.example.app)")
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO maestro_flows (name, content) VALUES (%s, %s) RETURNING id, created_at",
            (req.name.strip(), req.content)
        )
        row = cur.fetchone()
        conn.commit()
        cur.close()
    return {"id": row[0], "name": req.name.strip(), "created_at": row[1]}

@app.get("/flows")
def get_flows():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, content, created_at FROM maestro_flows ORDER BY created_at DESC")
        rows = cur.fetchall()
        cur.close()
    return [
        {"id": r[0], "name": r[1], "content": r[2], "date": r[3]}
        for r in rows
    ]

@app.get("/flows/{flow_id}")
def get_flow(flow_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, content, created_at FROM maestro_flows WHERE id = %s", (flow_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Flow not found")
    return {"id": row[0], "name": row[1], "content": row[2], "date": row[3]}

@app.put("/flows/{flow_id}")
def update_flow(flow_id: int, req: MaestroFlowUpdateRequest):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT content FROM maestro_flows WHERE id = %s", (flow_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Flow not found")

        new_content = req.content if req.content is not None else existing[0]
        if not extract_app_id(new_content):
            raise HTTPException(status_code=400, detail="YAML must contain an 'appId' line (e.g. appId: com.example.app)")

        updates = []
        params = []
        if req.name is not None:
            updates.append("name = %s")
            params.append(req.name.strip())
        if req.content is not None:
            updates.append("content = %s")
            params.append(req.content)

        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")

        params.append(flow_id)
        cur.execute(f"UPDATE maestro_flows SET {', '.join(updates)} WHERE id = %s", params)
        conn.commit()
        cur.close()
    return {"status": "updated", "id": flow_id}

@app.delete("/flows/{flow_id}")
def delete_flow(flow_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM maestro_flows WHERE id = %s RETURNING id", (flow_id,))
        row = cur.fetchone()
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Flow not found")
    return {"status": "deleted", "id": flow_id}

@app.post("/monitor/start")
def start_monitor(req: MonitorRequest, background_tasks: BackgroundTasks):
    if "monitoring" in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="Monitoring already in progress")

    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT content FROM maestro_flows WHERE id = %s", (req.flow_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Flow not found")
    package = extract_app_id(row[0])
    if not package:
        raise HTTPException(status_code=400, detail="Flow YAML has no valid appId")

    stop_event = threading.Event()
    ACTIVE_SESSIONS["monitoring"] = stop_event
    background_tasks.add_task(monitor_task, req.flow_id, stop_event)
    return {"status": "monitoring_started", "package": package}

@app.post("/monitor/stop")
def stop_monitor():
    if "monitoring" not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="No monitoring active")

    ACTIVE_SESSIONS["monitoring"].set()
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
        {"screen_number": r[0], "change_number": r[1], "change_text": r[2], "label": r[3]}
        for r in rows
    ]

@app.put("/reports/{report_id}/labels")
def save_report_labels(report_id: int, req: SaveLabelsRequest):
    with db_connection() as conn:
        cur = conn.cursor()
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
        {"id": r[0], "package": r[1], "version": r[2], "image_hash": r[3], "date": r[4]}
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
            CREATE TABLE IF NOT EXISTS maestro_flows (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                content TEXT NOT NULL,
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

    uvicorn.run(app, host="0.0.0.0", port=8000)