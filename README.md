# 25SE09: AI-Enabled Visual Quality Assessment Platform

[![License: AGPL-3.0-only](https://img.shields.io/badge/License-%20AGPL-yellow.svg)](https://opensource.org/license/agpl-v3)
[![React](https://img.shields.io/badge/Frontend-React%2019-blue?logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python)](https://www.python.org/)
[![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite)](https://vitejs.dev/)

An advanced visual regression testing and change analysis platform for Android applications. It uses Maestro for UI flow automation and screenshot capture, combined with AI-driven visual comparison (Ollama LLM & OpenCV) to detect visual and layout changes between different versions of an app.

---

## Key Features

*   **Maestro Flow Automation**: Provide a YAML flow file and Maestro executes it on a connected device/emulator, capturing screenshots at each `captureScreenshot` command.
*   **Intelligent Monitoring**: Collects screenshots from Maestro test runs, organized by package name and version.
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
- **Automation**: Maestro

---

## Prerequisites

Before setting up, ensure you have the following installed:

1.  [**Python**](https://python.org/downloads)
2.  [**Node.js & npm**](https://nodejs.org/en/download)
3.  [**Android SDK**](#android-sdk)
4.  [**Maestro**](#maestro)
5.  [**PostgreSQL**](https://postgresql.org/download)
6.  [**Ollama**](#ollama)
---

### Android SDK

Install Android SDK either using [Android Studio](https://developer.android.com/studio) or using [Android SDK Command Line Tools](https://developer.android.com/studio#command-line-tools-only).

Setup Android SDK Command Line Tools as per Google's [instructions](https://developer.android.com/tools/sdkmanager).

Install the following package for Android SDK:
```bash
sdkmanager --install "platform-tools"
```

Or for a simplified installation specific to Linux distributions, install the following packages:
```bash
# For Arch Linux
sudo pacman -Syu android-tools

# For RHEL/Fedora
sudo dnf update -y && sudo dnf install -y android-tools

# For Debian/Ubuntu
sudo apt update -y && sudo apt upgrade -y
sudo apt install -y google-android-platform-tools-installer
```

### Maestro

Install the Maestro CLI:
```bash
curl -fsSL "https://get.maestro.mobile.dev" | bash
```

Verify the installation:
```bash
maestro --version
```

### Ollama

Install the Ollama:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Verify the installation:
```bash
ollama --version
```

Run required model:
```bash
ollama run gemma3:27b # Or chose your own model with VL capability
```

## Environment Setup

Set the following environment variables for database connectivity:

### macOS / Linux
```bash
# Android & Java
export ANDROID_HOME="/path/to/android-sdk/"
export JAVA_HOME="/path/to/java/jvm"

# Database Configuration
export DB_HOST="localhost" # optional
export DB_NAME="25SE09" # optional
export DB_USER="your_username" # optional
export DB_PASS="your_password"
export DB_PORT="5432" # optional

# AI model selection
export OLLAMA_MODEL="your_prefered_vision_model" # optional
```
---

## Installation and Usage

### 1. Clone the Repository
```bash
git clone https://github.com/ayu2805/25SE09_AI-Enabled_Visual_Quality_Assessment_Platform.git
cd 25SE09_AI-Enabled_Visual_Quality_Assessment_Platform
```

### 2. Backend Setup and Execution

Using Python Virtual Environment:
```bash
python -m venv backend/venv
source backend/venv/bin/activate
pip install -r backend/requirements.txt
```

Using system python packages:
```bash
# For Arch Linux
sudo pacman -Syu python-fastapi python-numpy python-opencv python-psycopg python-pydantic uvicorn # python-ollama is available in AUR

# For RHEL/Fedora
sudo dnf install python3-fastapi python3-numpy python3-ollama python3-opencv python3-psycopg3 python3-pydantic uvicorn

# For Debian/Ubuntu
sudo apt install python3-fastapi python3-numpy python3-ollama python3-opencv python3-psycopg python3-pydantic uvicorn
```

### 3. Frontend Setup and Launch
```bash
cd frontend/
npm install
npm run dev
cd ..
```

### Writing a Maestro Flow

Create a YAML file (e.g., `flows/login_flow.yaml`) with Maestro commands:
```yaml
appId: com.example.app
---
- launchApp:
    clearState: true
- tapOn: "Login"
- takeScreenshot: login_screen

```

Use `takeScreenshot` at each point where you want a screenshot stored for comparison.

> **Note**: Follow https://docs.maestro.dev/maestro-flows and https://docs.maestro.dev/reference/commands-available for more instructions.

---

## AI Model Details

The `ChangeAnalyzer` module leverages two complementary pillars of analysis:

1.  **OpenCV Pixel-Level Diff Detection**: Converts screenshot pairs to grayscale and computes the absolute difference (`absdiff`). A binary threshold is applied, followed by morphological dilation and closing operations to merge nearby change regions. Contour detection then extracts bounding boxes around each modified area, which are drawn on annotated side-by-side images with numbered markers.
2.  **Ollama Vision LLM (Multimodal)**: Both screenshots are sent to a configurable Ollama vision model (default: `gemma3:27b`) with a structured prompt. The LLM examines both images and returns a detailed, numbered list of every visual difference — including approximate location and a semantic description of what changed — enabling intelligent change detection far beyond simple pixel comparisons.

The combination of precise pixel-level region detection with LLM-powered semantic descriptions provides both **where** changes occurred and **what** those changes mean.

---

## License

This project is licensed under the **AGPL-3.0-only License**. See the [LICENSE](LICENSE) file for details.
