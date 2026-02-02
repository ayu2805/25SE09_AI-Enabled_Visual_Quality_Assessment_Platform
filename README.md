# 25SE09: AI-Enabled_Visual_Quality_Assessment_Platform

This repository contains a powerful Python script, `automator.py` is a powerful utility that combines low-level Android Debug Bridge (ADB) event recording/replay, Appium-based screen monitoring, and advanced AI models (BLIP and EasyOCR) for visual regression testing and change analysis between different versions of an Android application with an user friendly graphical user interface made with React.

## Features

1.  **ADB Event Recording (`record`):** Capture raw touch and swipe events from an Android device and save them as a JSON script.
2.  **ADB Event Replay (`replay`):** Execute the recorded JSON script to automate interactions.
3.  **Appium Monitoring (`monitor`):** Continuously monitor an application, capturing screenshots whenever the screen content (based on page source hash) changes. Screenshots are organized by package and version.
4.  **Full Automation (`full_auto`):** Run a recorded script while simultaneously monitoring and capturing screenshots, creating a complete test run artifact.
5.  **AI Visual Comparison (`compare`):** Analyze two sets of captured screenshots (from two different app versions) using structural similarity, OCR, and visual captioning (BLIP) to automatically identify and report:
    *   Textual changes (e.g., "Login" changed to "Sign In").
    *   Visual content changes (e.g., an image or icon was updated).
    *   Layout shifts (elements moved or resized).

6. All of it in a user friendly graphical user interface made with React.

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

### 1. Starting the Backend

The main automation script no longer requires subcommands for the initial launch. Run the backend server first:
```bash
python automator.py
```

### 2. Starting the Dashboard

In a separate terminal, navigate to the dashboard directory to install dependencies and start the web interface:
```bash
cd dashboard
npm install
npm install tailwindcss @tailwindcss/vite
npm run dev
```

## AI Model Details

The `ChangeAnalyzer` class uses the following models for robust analysis:

*   **Structural Similarity Index (SSIM):** Used to quickly identify regions of difference between two images.
*   **EasyOCR:** Used to extract text from the difference regions to detect precise textual changes.
*   **BLIP (Bootstrapping Language-Image Pre-training):** A large vision-language model used to generate descriptive captions for the difference regions, helping to identify visual changes (e.g., "a red button" changed to "a green icon").