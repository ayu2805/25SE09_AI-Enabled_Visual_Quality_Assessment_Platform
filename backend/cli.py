import argparse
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

from config import (
    OLLAMA_MODEL, DIFF_THRESHOLD, MORPH_KERNEL_SIZE, 
    DILATE_ITERATIONS, CLOSE_ITERATIONS, IGNORE_TOP_PX
)

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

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

def monitor_task(flow_path, output_base_dir):
    if not os.path.exists(flow_path):
        logger.error("Flow file not found: %s", flow_path)
        return

    with open(flow_path, "r") as f:
        yaml_content = f.read()
    
    package = extract_app_id(yaml_content)
    if not package:
        logger.error("No appId found in YAML flow")
        return

    version = detect_version(package)
    temp_dir = tempfile.mkdtemp(prefix="maestro_")
    screenshots_dir = os.path.join(temp_dir, "screenshots")
    
    final_output_dir = os.path.join(output_base_dir, package, version)
    os.makedirs(final_output_dir, exist_ok=True)

    try:
        logger.info(f"Running Maestro for {package} version {version}...")
        subprocess.run(
            ["maestro", "test", flow_path, "--test-output-dir", temp_dir],
            check=True
        )

        screenshot_files = sorted(glob.glob(os.path.join(screenshots_dir, "*.png")))
        seen_hashes = set()
        
        for idx, filepath in enumerate(screenshot_files):
            with open(filepath, "rb") as f:
                png_data = f.read()

            current_hash = hashlib.md5(png_data).hexdigest()
            if current_hash not in seen_hashes:
                target_path = os.path.join(final_output_dir, f"screen_{idx:03d}.png")
                shutil.copy2(filepath, target_path)
                seen_hashes.add(current_hash)
        
        logger.info(f"Screenshots saved to {final_output_dir}")

    except Exception as e:
        logger.error("Monitor task failed: %s", e)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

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

    def describe_differences(self, img1_bytes, img2_bytes, ignore_top=IGNORE_TOP_PX):
        with tempfile.TemporaryDirectory() as tmp_dir:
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
                    messages=[{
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
                    }],
                )
                return response.message.content
            except Exception as e:
                return f"(LLM comparison unavailable: {e})"

def compare_task(dir1, dir2, output_dir, ignore_top=IGNORE_TOP_PX):
    files1 = sorted(glob.glob(os.path.join(dir1, "*.png")))
    files2 = sorted(glob.glob(os.path.join(dir2, "*.png")))

    if not files1 or not files2:
        logger.error("One or both directories are empty.")
        return

    analyzer = ChangeAnalyzer()
    os.makedirs(output_dir, exist_ok=True)
    report_lines = [f"Comparison: {dir1} vs {dir2}", "=" * 50]
    min_len = min(len(files1), len(files2))

    for idx in range(min_len):
        with open(files1[idx], "rb") as f1, open(files2[idx], "rb") as f2:
            raw1, raw2 = f1.read(), f2.read()

        im1 = analyzer.decode_image(raw1)
        im2 = analyzer.decode_image(raw2)
        im1, im2 = analyzer.prepare_images(im1, im2)
        
        if im1 is None: continue
        contours = analyzer.get_diff_regions(im1, im2, ignore_top)
        
        if contours:
            llm_desc = analyzer.describe_differences(raw1, raw2, ignore_top=ignore_top)
            report_lines.append(f"\nScreen {idx + 1}:\n{llm_desc}")

            annotated1, annotated2 = im1.copy(), im2.copy()
            for d_idx, c in enumerate(contours, 1):
                x, y, w, h = cv2.boundingRect(c)
                for img in [annotated1, annotated2]:
                    cv2.drawContours(img, [c], -1, (0, 255, 0), 2)
                    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 2)
                    cv2.putText(img, f"#{d_idx}", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            side_by_side = np.hstack((annotated1, annotated2))
            cv2.imwrite(os.path.join(output_dir, f"diff_{idx+1}.jpg"), side_by_side)

    with open(os.path.join(output_dir, "report.txt"), "w") as f:
        f.write("\n".join(report_lines))
    logger.info(f"Report and diff images saved to {output_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Maestro Visual Diff CLI (Database-Free)")
    subparsers = parser.add_subparsers(dest="command")

    monitor_parser = subparsers.add_parser("monitor")
    monitor_parser.add_argument("flow", help="Path to maestro flow")
    monitor_parser.add_argument("--output-dir", "-o", default="./diff_report", help="Directory to save the screenshots")

    compare_parser = subparsers.add_parser("compare")
    compare_parser.add_argument("dir1", help="Path to first directory (baseline screenshots)")
    compare_parser.add_argument("dir2", help="Path to second directory (comparison screenshots)")
    compare_parser.add_argument("--output-dir", "-o", default="./diff_report", help="Directory to save the diff artifacts and comparison report")
    compare_parser.add_argument("--ignore-top", type=int, default=IGNORE_TOP_PX, help="Pixels to ignore from top")

    args = parser.parse_args()

    if args.command == "monitor":
        monitor_task(args.flow, args.output_dir)
    elif args.command == "compare":
        compare_task(args.dir1, args.dir2, args.output_dir, args.ignore_top)
    else:
        parser.print_help()
