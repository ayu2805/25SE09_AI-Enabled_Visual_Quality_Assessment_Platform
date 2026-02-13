# 25SE09: AI-Enabled Visual Quality Assessment Platform

[![License: AGPL-3.0-only](https://img.shields.io/badge/License-%20AGPL-yellow.svg)](https://opensource.org/license/agpl-v3)
[![React](https://img.shields.io/badge/Frontend-React%2019-blue?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python)](https://www.python.org/)
[![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite)](https://vitejs.dev/)

An advanced visual regression testing and change analysis platform for Android applications. It combines low-level ADB event automation with AI-driven visual comparison (BLIP & EasyOCR) to detect textual, visual, and layout changes between different versions of an app.

---

## Key Features

*   **ADB Automation**: 
    *   **Record**: Capture raw touch and swipe events from Android devices as JSON scripts.
    *   **Replay**: Execute recorded scripts to automate user journeys.
*   **Intelligent Monitoring**: Continuously captures screenshots based on page source changes, organized by package name and version.
*   **AI-Powered Analysis**:
    *   **Textual Detection**: Uses **EasyOCR** to find precise changes in labels and content.
    *   **Visual Captioning**: Employs **BLIP (Vision-Language Model)** to describe visual changes (e.g., "red button" to "blue icon").
    *   **Structural Comparison**: Uses **SSIM** to identify layout shifts and modified regions.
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
- **AI/ML**: PyTorch, Transformers (BLIP), EasyOCR, Scikit-Image
- **Vision**: OpenCV, Pillow
- **Automation**: Appium Python Client, Selenium, ADB

---

## Prerequisites

Before setting up, ensure you have the following installed:

1.  **Python 3.8+**
2.  **Node.js & npm**
3.  **Android SDK**: Must have `adb` and `emulator` in your system PATH.
4.  **Appium Server**: `npm install -g appium`
5.  **PostgreSQL**: A running instance for storing test artifacts and metadata.
6.  **Ollama**: To select AI models(`gemma3:27b` is used by default).
---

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
export DB_PASSWORD="your_password"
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
> **Note**: For GPU acceleration in AI analysis, ensure you have the correct version of [PyTorch](https://pytorch.org/get-started/locally/) installed for your CUDA version.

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

The `ChangeAnalyzer` module leverages three pillars of analysis:
1.  **SSIM (Structural Similarity Index)**: Rapidly flags regions of interest where pixels have changed.
2.  **EasyOCR**: Extracts text from flagged regions to provide a "diff" of UI copy.
3.  **BLIP (Bootstrapping Language-Image Pre-training)**: Generates descriptive captions for visual components, enabling semantic change detection beyond simple pixel differences.

---

## License

This project is licensed under the **AGPL-3.0-only License**. See the [LICENSE](LICENSE) file for details.