import subprocess
import re
import os
import hashlib
import logging
import glob
import tempfile
import shutil
import numpy as np
import cv2
from ollama import chat

from database import db_connection
from config import (
    OLLAMA_MODEL, DIFF_THRESHOLD, MORPH_KERNEL_SIZE, 
    DILATE_ITERATIONS, CLOSE_ITERATIONS, IGNORE_TOP_PX
)

logger = logging.getLogger(__name__)

ACTIVE_SESSIONS = {}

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
    output_dir = tempfile.mkdtemp(prefix="maestro_")
    yaml_file = os.path.join(output_dir, "flow.yaml")
    screenshots_dir = os.path.join(output_dir, "screenshots")

    try:
        with open(yaml_file, "w") as f:
            f.write(yaml_content)

        proc = subprocess.Popen(
            ["maestro", "test", yaml_file, "--test-output-dir", output_dir],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )

        while True:
            if proc.poll() is not None:
                break
            if stop_event.is_set():
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                break
            stop_event.wait(timeout=1.0)

        if stop_event.is_set():
            return

        screenshot_files = sorted(glob.glob(os.path.join(screenshots_dir, "*.png")))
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
                            (package, version, current_hash, png_data)
                        )
                        conn.commit()
                        cur.close()
                        seen_hashes.add(current_hash)
                except Exception as e:
                    logger.error("Error storing screenshot %s: %s", filepath, e)

    except Exception as e:
        logger.error("Monitor task failed: %s", e)
    finally:
        shutil.rmtree(output_dir, ignore_errors=True)
        ACTIVE_SESSIONS.pop("monitoring", None)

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
        path1 = os.path.join(tmp_dir, "baseline_version.png")
        path2 = os.path.join(tmp_dir, "new_version.png")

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
                            "I will provide two app screenshots from different versions.\n"
                            "Carefully examine both and list ALL visual differences between Screenshot 1 and Screenshot 2.\n"
                            "For each difference, first state the type of change in one word, "
                            "then provide a single numbered point only, "
                            "with a concise plain-text sentence and exactly what changed.\n"
                            "Do not include sub-points, bullet lists, headings, "
                            "or any rich-text formatting (use only plain text).\n"
                            "Return only the numbered points; if there are no visual differences, "
                            "return nothing (no words, no punctuation, no numbered list)."
                        ),
                        "images": [path1, path2],
                    }
                ],
            )
            return response.message.content
        except Exception as e:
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
            
            if im1 is None: continue
            contours = analyzer.get_diff_regions(im1, im2, ignore_top)
            if not contours: continue

            llm_desc = analyzer.describe_differences(raw1, raw2, ignore_top=ignore_top)
            all_llm_descriptions.append(f"Screen {idx + 1}:\n{llm_desc}")

            annotated_img1, annotated_img2 = im1.copy(), im2.copy()
            for diff_num, contour in enumerate(contours, start=1):
                x, y, w, h = cv2.boundingRect(contour)
                for img in [annotated_img1, annotated_img2]:
                    cv2.drawContours(img, [contour], -1, (0, 255, 0), 2)
                    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 2)
                    cv2.putText(img, f"#{diff_num}", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            side_by_side = np.hstack((annotated_img1, annotated_img2))
            res, enc = cv2.imencode('.jpg', side_by_side)
            if res:
                diff_artifacts.append((f"diff_screen_{idx + 1}.jpg", enc.tobytes()))

        report_lines = [f"Comparison: {package} ({v1} vs {v2})", "=" * 50]
        if all_llm_descriptions:
            report_lines.extend(["[LLM-Detected Differences]"] + all_llm_descriptions)
        else:
            report_lines.append("No visual differences detected.")

        final_report = "\n\n".join(report_lines)
        
        cur.execute(
            "INSERT INTO comparison_reports (package, v1, v2, report_text) VALUES (%s, %s, %s, %s)",
            (package, v1, v2, final_report)
        )
        rid = cur.lastrowid

        for name, data in diff_artifacts:
            cur.execute(
                "INSERT INTO comparison_artifacts (report_id, image_name, image_data) VALUES (%s, %s, %s)",
                (rid, name, data)
            )

        conn.commit()
        cur.close()