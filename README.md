# 25SE09: AI-Enabled Visual Quality Assessment Platform

[![License: AGPL-3.0-only](https://img.shields.io/badge/License-AGPL%203.0--only-blue.svg)](LICENSE)
[![Next.js](https://img.shields.io/badge/Next.js-black?logo=next.js&logoColor=white)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://python.org/)

An advanced visual regression testing and change analysis platform for Android applications. It leverages [Maestro](https://maestro.dev/) for UI flow automation and screenshot capture, combined with AI-driven visual comparison (Ollama LLM & OpenCV) to intelligently detect, highlight, and semantically describe visual and layout changes between different versions of an app.

## Key Features

*   **Maestro Flow Automation**: Simply provide a YAML flow file and Maestro executes it on a connected device/emulator, capturing screenshots at each `takeScreenshot` command.
*   **Intelligent Monitoring**: Automatically collects screenshots from Maestro test runs, organized by package name and version for historical tracking.
*   **Database-Free CLI**: Includes a standalone `cli.py` tool for executing test flows and generating image comparisons strictly using local files, bypassing the database entirely.
*   **AI-Powered Analysis**:
    *   **LLM-Based Visual Comparison**: Uses **Ollama** (default: `ministral-3:14b`) to semantically describe every visual difference between two screenshots via multimodal vision prompting.
    *   **Pixel-Level Diff Detection**: Employs **OpenCV** (`absdiff`, thresholding, morphological operations, and contour detection) to identify and highlight changed regions with precise bounding boxes.
    *   **Side-by-Side Annotated Reports**: Generates comprehensive, annotated diff images with numbered change markers and LLM-generated descriptions for each screen pair.
*   **Modern Dashboard**: A user-friendly, responsive Next.js-based interface to manage test runs, inspect visual regressions, and view detailed comparison reports.

## Tech Stack

*   **Frontend**: Next.js, Node.js, Tailwind CSS
*   **Backend API**: Python 3.8+, FastAPI, Uvicorn, Pydantic
*   **Database**: MySQL/MariaDB
*   **AI / Vision**: Ollama (Vision LLM), OpenCV, NumPy
*   **Automation**: Maestro

## Prerequisites

Before setting up the project, ensure you have the following installed on your system:

1.  [**Python 3.8+**](https://python.org/downloads)
2.  [**Node.js & npm**](https://nodejs.org/en/download)
3.  [**MySQL**](https://dev.mysql.com/downloads)/[**MariaDB**](https://mariadb.org/download)
4.  [**Android SDK**](#android-sdk)
5.  [**Maestro**](#maestro)
6.  [**Ollama**](#ollama)

---

### Android SDK

Install the Android SDK using either [Android Studio](https://developer.android.com/studio) or the [Android SDK Command Line Tools](https://developer.android.com/studio#command-line-tools-only). Follow Google's [instructions](https://developer.android.com/tools/sdkmanager) to set up the CLI tools.

Install the required platform tools:
```bash
sdkmanager --install "platform-tools"
```

*Alternatively, for Linux distributions:*
```bash
# Arch Linux
sudo pacman -Syu android-tools

# RHEL / Fedora
sudo dnf update -y && sudo dnf install -y android-tools

# Debian / Ubuntu
sudo apt update -y && sudo apt install -y google-android-platform-tools-installer
```

### Maestro

Install the Maestro CLI for flow automation:
```bash
curl -fsSL "https://get.maestro.mobile.dev" | bash
```

Verify the installation:
```bash
maestro --version
```

### Ollama

Install Ollama to run the vision models locally:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```
Verify the installation and download the required model:
```bash
ollama --version
ollama run ministral-3:14b # Or choose your preferred model with vision capabilities
```

---

## Environment Setup

Set the following environment variables for Android tools and database connectivity. You can add these to your `.bashrc` or `.zshrc`:

```bash
# Android & Java Configuration
export ANDROID_HOME="/path/to/android-sdk/"
export JAVA_HOME="/path/to/java/jvm"

# Database Configuration (MySQL/MariaDB)
export DB_HOST="localhost" # optional
export DB_PORT="5432" # optional
export DB_NAME="25SE09" # optional
export DB_USER="your_username" # optional
export DB_PASS="your_password"

# AI Model Selection
export OLLAMA_MODEL="your-vl-model" # Optional, defaults to ministral-3:14b
```

---

## Installation & Usage

### 1. Clone the Repository
```bash
git clone https://github.com/ayu2805/25SE09_AI-Enabled_Visual_Quality_Assessment_Platform.git
cd 25SE09_AI-Enabled_Visual_Quality_Assessment_Platform
```

### 2. Backend Setup and Execution

You can set up the Python backend using a virtual environment (recommended) or system packages.

**Using a Virtual Environment (Recommended):**
```bash
# Navigate to the backend directory
cd backend/

# Create and activate the virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the FastAPI server
uvicorn main:app --reload
```

<details>
<summary><b>Click here to view System Python Package Installation (Linux)</b></summary>

```bash
# For Arch Linux
sudo pacman -Syu python-fastapi python-python-multipart python-numpy python-opencv mysql-connector-python3 python-pydantic uvicorn # python-ollama is available in AUR

# For RHEL/Fedora
sudo dnf install python3-fastapi python3-python-multipart python3-numpy python3-ollama python3-opencv mysql-connector-python3 python3-pydantic uvicorn

# For Debian/Ubuntu
sudo apt install python3-fastapi python3-python-multipart python3-numpy python3-ollama python3-opencv python3-mysql.connector python3-pydantic uvicorn
```
*(After installing system packages, start the server using `cd backend/ && uvicorn main:app --reload`)*
</details>

*Note: The backend API will be available at `http://localhost:8000`.*

### 3. Frontend Setup and Launch
Open a new terminal window to start the Next.js dashboard.
```bash
cd dashboard/
npm install
npm run dev
```
*Note: The frontend dashboard will be available at `http://localhost:3000`.*

### 4. Writing a Maestro Flow

Create a YAML file (e.g., `flows/login_flow.yaml`) with your Maestro automation commands:
```yaml
appId: com.example.app
---
- launchApp:
    clearState: true
- tapOn: Close
- takeScreenshot: home_screen
- tapOn: Settings
- takeScreenshot: settings
- tapOn: "Download"
- takeScreenshot: download
- back
- scrollUntilVisible:
    element: About
    direction: DOWN
- tapOn: About
- takeScreenshot: about
```

Use the `takeScreenshot` command at each point in the flow where you want a baseline/comparison screenshot captured. Once your flow is executed, the screenshots are automatically ingested by the platform.

> **Note**: For more advanced automation commands, check out the [Maestro Flows Documentation](https://docs.maestro.dev/maestro-flows) and [Available Commands Reference](https://docs.maestro.dev/reference/commands-available).

### 5. Using the Database-Free CLI

If you prefer to bypass the database entirely, you can use the standalone `cli.py` program inside the `backend/` directory. It uses the same platform configuration but writes all results to local folders.

```bash
cd backend/

# Monitor an app and save screenshots to a local directory
python cli.py monitor ../samples/seal.yaml

# Compare two local directories and generate a standalone diff report
python cli.py compare ../samples/0.0.8/ ../samples/1.13.1/
```

---

## AI Model Details

The `ChangeAnalyzer` module leverages two complementary pillars of analysis to ensure highly accurate regression testing:

1.  **OpenCV Pixel-Level Diff Detection**: Converts screenshot pairs to grayscale and computes the absolute difference (`absdiff`). A binary threshold is applied, followed by morphological dilation and closing operations to merge nearby change regions. Contour detection then extracts bounding boxes around each modified area, which are drawn on annotated side-by-side images with numbered markers.
2.  **Ollama Vision LLM (Multimodal)**: Both screenshots are sent to a configurable Ollama vision model (default: `ministral-3:14b`) with a carefully structured prompt. The LLM examines both images and returns a detailed, numbered list of every visual difference — including the approximate location and a semantic description of what changed — enabling intelligent change detection far beyond simple pixel comparisons.

*The combination of precise pixel-level region detection with LLM-powered semantic descriptions provides both **where** changes occurred and **what** those changes signify to the end user.*

---

## License

This project is open-sourced and licensed under the **AGPL-3.0-only License**. See the [LICENSE](LICENSE) file for complete details.
