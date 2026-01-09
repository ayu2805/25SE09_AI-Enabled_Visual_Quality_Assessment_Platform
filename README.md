# 25SE09

This repository contains a suite of Python tools designed for Android automation and advanced image quality analysis/comparison.

## Table of Contents

1. [Prerequisites & Installation](#prerequisites--installation)
2. [Tool 1: Android Automator](#tool-1-android-automator-automatorpy)
3. [Tool 2: Pixel Analyse](#tool-2-pixel-analyse-pix-analyzepy)
---

## Prerequisites & Installation

### Environment Setup

You **must** export the following environment variables for the automation tools to function correctly. The Android SDK path must contain the `adb` binary and `emulator`.

**macOS / Linux:**

```bash
export ANDROID_HOME="/path/to/your/android-sdk/" JAVA_HOME="/path/to/your/java/jvm"
```

or for **fish** shell do:
```fish
set -Ux ANDROID_HOME "/path/to/your/android-sdk/"
set -Ux JAVA_HOME "/path/to/your/java/jvm"
```
**Windows (PowerShell):**

```powershell
$env:ANDROID_HOME = "/path/to/your/android-sdk/"
$env:JAVA_HOME = "/path/to/your/java/jvm"
```

### System Requirements

* **Python 3.8+**
* **ADB (Android Debug Bridge) and Android SDK:** Must be installed and available in the system PATH (for `automator.py`).
* **Appium Server:** Required for the monitoring features of `automator.py`.

### Python Dependencies

Install the required libraries using pip:

```bash
pip install Appium-Python-Client opencv-python numpy brisque scikit-image
```

or

```bash
pip install -r requirements.txt
```

---

## Tool 1: Android Automator (`automator.py`)

A hybrid automation tool that combines low-level ADB input recording with high-level Appium UI monitoring.

### Features

* **Record:** Captures raw touch events (taps and swipes) directly from `/dev/input/eventX`.
* **Replay:** Reproduces recorded gestures using ADB shell commands.
* **Monitor:** Uses Appium/Selenium to detect UI changes and automatically capture screenshots.
* **Full Auto:** Runs playback and monitoring concurrently.

### Usage

**1. Record Gestures**
Connect your Android device via ADB and run:

```bash
python automator.py record -f gestures.json
```

*Press `Ctrl+C` to stop recording and save the file.*

**2. Replay Gestures**
Replay the saved JSON sequence on the connected device:

```bash
python automator.py replay -f gestures.json
```

**3. Monitor UI Changes**
Starts an Appium session to watch a specific app. Screenshots are saved to a `screenshots/` folder whenever the UI changes.

```bash
python automator.py monitor com.example.app .MainActivity
```

*Note: Ensure Appium server is running on localhost:4723.*

**4. Full Automation (Replay + Monitor)**
Executes the gesture replay while simultaneously monitoring for UI updates.

```bash
python automator.py full_auto com.example.app .MainActivity -f gestures.json
```

---

## Tool 2: Pixel Analyse (`pix-analyse.py`)

A dual-purpose image analysis tool capable of No-Reference Image Quality Assessment (IQA) and Full-Reference Image Comparison.

### Features

* **Difference Analysis:** Compares two images to find structural differences (SSIM), color histogram correlation, and PSNR. Generates visual artifacts (heatmaps, bounding boxes).
* **Quality Assessment:** Calculates Sharpness, SNR, Entropy, and BRISQUE scores to determine which of two images has higher quality.

### Usage

**1. Difference Analysis (Default)**
Compares two images and saves visual difference maps to the `results/` folder.

```bash
python pix-analyse.py image_a.jpg image_b.jpg --min-area 100
```

* **Outputs:** `diff_heatmap.png`, `diff_thresh.png`, `diff_boxes.png`, `diff_mask.png`.
* **Metrics:** Prints SSIM, PSNR, and Histogram Correlation to console.

**2. Quality Comparison**
Analyzes both images and calculates a weighted "Image Quality Score" (IQS) to declare a winner.

```bash
python pix-analyse.py image_a.jpg image_b.jpg -cq
```

**Arguments**

* `first_image`: Path to the reference or first image.
* `second_image`: Path to the comparison or second image.
* `--min-area`: Minimum contour area (in pixels) to consider as a valid difference (Default: 100).
* `--results-dir`: Directory to save output images (Default: `results`).
* `--compare-quality`, `-cq`: Switch mode to Quality Assessment instead of Difference Analysis.