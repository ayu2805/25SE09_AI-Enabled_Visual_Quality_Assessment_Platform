# 25SE09: AI-Enabled_Visual_Quality_Assessment_Platform

This repository contains a powerful Python script, `automator.py` is a powerful utility that combines low-level Android Debug Bridge (ADB) event recording/replay, Appium-based screen monitoring, and advanced AI models (BLIP and EasyOCR) for visual regression testing and change analysis between different versions of an Android application.

## Features

1.  **ADB Event Recording (`record`):** Capture raw touch and swipe events from an Android device and save them as a JSON script.
2.  **ADB Event Replay (`replay`):** Execute the recorded JSON script to automate interactions.
3.  **Appium Monitoring (`monitor`):** Continuously monitor an application, capturing screenshots whenever the screen content (based on page source hash) changes. Screenshots are organized by package and version.
4.  **Full Automation (`full_auto`):** Run a recorded script while simultaneously monitoring and capturing screenshots, creating a complete test run artifact.
5.  **AI Visual Comparison (`compare`):** Analyze two sets of captured screenshots (from two different app versions) using structural similarity, OCR, and visual captioning (BLIP) to automatically identify and report:
    *   Textual changes (e.g., "Login" changed to "Sign In").
    *   Visual content changes (e.g., an image or icon was updated).
    *   Layout shifts (elements moved or resized).

## Prerequisites

1.  **Python 3.8+**
2.  **ADB (Android Debug Bridge):** Must be installed and accessible in your system PATH.
3.  **Appium Server:** Must be installed and runnable via the `appium` command.
4.  **Android Device/Emulator:** Must be connected and recognized by ADB (`adb devices`).
5.  **Environment Setup:**

    You **must** export the following environment variables for the automation tools to function correctly.

    **macOS / Linux:**

    ```bash
    export ANDROID_HOME="/path/to/your/android-sdk/" JAVA_HOME="/path/to/your/java/jvm"
    ```
    > The Android SDK path must contain the `adb` binary and `emulator`.

    ```bash
    export DB_HOST="your_hostname" \
           DB_NAME="your_database_name" \
           DB_USER="your_username" \
           DB_PASSWORD="your_password" \
           DB_PORT="your_port_number"
    ```
    > `DB_HOST`, `DB_NAME` and `DB_PORT` are optional and defaults to `localhost`, `25SE09` and `5432`, respectively.

## Installation

### 1. Install Python Dependencies

The script relies on several heavy libraries, including PyTorch for the AI models.

```bash
pip install -r requirements.txt
```

*(Note: If you have a CUDA-enabled GPU, ensure you install the correct PyTorch version for GPU acceleration before running the script.)*

### 2. Install Appium

Install Appium globally (requires Node.js):

```bash
npm install -g appium
```

## Usage

The script uses a command-line interface with subcommands for different modes of operation.

### 1. Recording Touch Events

This mode captures raw touch events and translates them into screen coordinates and durations, saving them to a JSON file.

```bash
python automator.py record -f my_test_flow.json
```

> **Note:** After running, interact with your Android device. Press `Ctrl+C` in the terminal to stop recording and save the file.

### 2. Replaying Touch Events

Execute a previously recorded JSON script.

```bash
python automator.py replay -f my_test_flow.json
```

### 3. Monitoring and Screenshot Capture

This mode starts the Appium server (if not running) and continuously monitors the specified application, saving unique screenshots.

```bash
python automator.py monitor com.example.myapp .MainActivity
```

> **Output Location:** Screenshots are saved to `screenshots/<app_package>/<app_version>/`.

### 4. Full Automation (Replay + Monitor)

The most common use case: run a recorded flow while capturing all unique screens encountered. This requires Appium to be started automatically by the script.

```bash
python automator.py full_auto com.example.myapp .MainActivity -f my_test_flow.json
```

### 5. AI Visual Comparison

Once you have captured screenshots for two different versions of an app (e.g., `1.0.0` and `1.1.0`), you can compare them.

```bash
python automator.py compare com.example.myapp 1.0.0 1.1.0 --ignore-top 100
```

| Argument | Description |
| :--- | :--- |
| `app_package` | The package name (e.g., `com.example.myapp`). |
| `version1` | The folder name for the first version (e.g., `1.0.0`). |
| `version2` | The folder name for the second version (e.g., `1.1.0`). |
| `--ignore-top` | (Optional) Number of pixels from the top to ignore (useful for status bars/notches). Default is 100. |

> **Output Location:** The comparison results, including a compressed text report and visual diff images highlighting changes, are saved to a timestamped folder in the `results/` directory.

## AI Model Details

The `ChangeAnalyzer` class uses the following models for robust analysis:

*   **Structural Similarity Index (SSIM):** Used to quickly identify regions of difference between two images.
*   **EasyOCR:** Used to extract text from the difference regions to detect precise textual changes.
*   **BLIP (Bootstrapping Language-Image Pre-training):** A large vision-language model used to generate descriptive captions for the difference regions, helping to identify visual changes (e.g., "a red button" changed to "a green icon").