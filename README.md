# 25SE09: AI-Enabled Visual Quality Assessment Platform

[![License: AGPL-3.0-only](https://img.shields.io/badge/License-%20AGPL-yellow.svg)](https://opensource.org/license/agpl-v3)
[![React](https://img.shields.io/badge/Frontend-React%2019-blue?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python)](https://www.python.org/)
[![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite)](https://vitejs.dev/)

An advanced visual regression testing and change analysis platform for Android applications. It combines low-level ADB event automation with AI-driven visual comparison (Ollama LLM & OpenCV) to detect visual and layout changes between different versions of an app.

---

## Key Features

*   **ADB Automation**: 
    *   **Record**: Capture raw touch and swipe events from Android devices as JSON scripts.
    *   **Replay**: Execute recorded scripts to automate user journeys.
*   **Intelligent Monitoring**: Continuously captures screenshots based on page source changes, organized by package name and version.
*   **AI-Powered Analysis**:
    *   **LLM-Based Visual Comparison**: Uses **Ollama** (default: `gemma3:27b`) to semantically describe all visual differences between two screenshots via multimodal vision prompting.
    *   **Pixel-Level Diff Detection**: Employs **OpenCV** (`absdiff`, thresholding, morphological operations, and contour detection) to identify and highlight changed regions with bounding boxes.
    *   **Side-by-Side Annotated Reports**: Generates annotated diff images with numbered change markers and LLM-generated descriptions for each screen pair.
*   **Modern Dashboard**: A user-friendly React-based interface to manage test runs and view detailed comparison reports.

---

## Tech Stack

### Frontend
- **Framework**: React 19
- **Build Tool**: Vite
- **Styling**: Tailwind CSS 4
- **Environment**: Node.js

### Backend
- **Core**: Python 3.8+
- **API**: FastAPI & Uvicorn
- **AI/ML**: Ollama (Vision LLM)
- **Vision**: OpenCV, NumPy
- **Automation**: Appium Python Client, Selenium, ADB

---

## Prerequisites

Before setting up, ensure you have the following installed:

1.  [**Python**](https://python.org/downloads)
2.  [**Node.js & npm**](https://nodejs.org/en/download)
3.  [**Android SDK**](#android-sdk)
4.  [**Appium Server**](#appium-server)
5.  [**PostgreSQL**](https://postgresql.org/download)
6.  [**Ollama**](https://ollama.com)
---

### Android SDK

Install Android SDK either using [Android Studio](https://developer.android.com/studio) or using [Android SDK Command Line Tools](https://developer.android.com/studio#command-line-tools-only).

Setup Android SDK Command Line Tools as per Google's [instructions](https://developer.android.com/tools/sdkmanager).

Install the following package for Android SDK:
```bash
sdkmanager --install "emulator"
sdkmanager --install "platform-tools"
```

### Appium Server

Install the following packages for appium ui automation:
```bash
npm install -g appium
appium driver install uiautomator2

# Run doctor checks for the "uiautomator2" driver
appium driver doctor uiautomator2
```
> Note: `ffmpeg` is a necessary dependency.

## Environment Setup

Set the following environment variables for automation and database connectivity:

### macOS / Linux
```bash
# Android & Java
export ANDROID_HOME="/path/to/android-sdk/"
export JAVA_HOME="/path/to/java/jvm"

# Database Configuration
export DB_HOST="localhost"
export DB_NAME="25SE09"
export DB_USER="your_username"
export DB_PASS="your_password"
export DB_PORT="5432"

# AI model selection
export OLLAMA_MODEL="your_prefered_vision_model"
```
---

## Installation

### 1. Clone the Repository
```bash
git clone https://github.com/ayu2805/25SE09_AI-Enabled_Visual_Quality_Assessment_Platform.git
cd 25SE09_AI-Enabled_Visual_Quality_Assessment_Platform
```

### 2. Backend Setup
```bash
# Virtual Environment Configuration (Optional)
python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

# Setup ollama
ollama run gemma3:27b
```

### 3. Frontend Setup
```bash
npm install
```

---

## Usage

### Start the Platform
Run both the React dashboard and the Python backend concurrently:
```bash
npm run dev
```

### Individual Commands
- **Frontend only**: `npm run dev:frontend`
- **Backend only**: `npm run dev:backend`

---

## AI Model Details

The `ChangeAnalyzer` module leverages two complementary pillars of analysis:

1.  **OpenCV Pixel-Level Diff Detection**: Converts screenshot pairs to grayscale and computes the absolute difference (`absdiff`). A binary threshold is applied, followed by morphological dilation and closing operations to merge nearby change regions. Contour detection then extracts bounding boxes around each modified area, which are drawn on annotated side-by-side images with numbered markers.
2.  **Ollama Vision LLM (Multimodal)**: Both screenshots are sent to a configurable Ollama vision model (default: `gemma3:27b`) with a structured prompt. The LLM examines both images and returns a detailed, numbered list of every visual difference — including approximate location and a semantic description of what changed — enabling intelligent change detection far beyond simple pixel comparisons.

The combination of precise pixel-level region detection with LLM-powered semantic descriptions provides both **where** changes occurred and **what** those changes mean.

---

## License

This project is licensed under the **AGPL-3.0-only License**. See the [LICENSE](LICENSE) file for details.
