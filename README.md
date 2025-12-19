# PixAnalyser

This repository contains a unified tool for analyzing and comparing images, focusing on both visual differences and technical quality metrics.

## Features

### 1. Visual Difference Analysis (Full-Reference)

Uses the **Structural Similarity Index (SSIM)** to identify changes between two images.

* **Metrics:** Calculates SSIM, PSNR (Peak Signal-to-Noise Ratio), and Histogram Correlation.
* **Visualizations:** Generates and saves:
* `diff_heatmap.png`: Heatmap highlighting change intensity.
* `diff_thresh.png`: Binary threshold map of differences.
* `diff_boxes.png`: Reference image with bounding boxes around detected changes.
* `diff_mask.png`: A white-on-black mask of the specific changed pixels.


* **Intelligent Resizing:** Automatically matches the dimensions of the two images before comparison.

### 2. Technical Quality Assessment (No-Reference)

Evaluates images based on human-perceptual and statistical quality markers.

* **Laplacian Variance:** Measures sharpness and focus.
* **SNR:** Signal-to-Noise Ratio to estimate grain/noise levels.
* **Entropy:** Measures information content and level of detail.
* **BRISQUE:** Blind/Referenceless Image Spatial Quality Evaluator for naturalness scores.
* **Automated Scoring:** Provides a weighted "Final Score" to objectively determine which image is of higher quality.

---

## Usage

You can run the analysis through `pix-analyse.py`. By default, it runs the visual difference analysis.

```sh
python pix-analyse.py image_a.jpg image_b.jpg [OPTIONS]

```

### Options

| Argument | Flag | Description |
| --- | --- | --- |
| **First Image** | `N/A` | Path to the reference image. |
| **Second Image** | `N/A` | Path to the second image to compare. |
| **Min Area** | `--min-area` | Minimum contour area (in pixels) to register as a difference. Default: 100. |
| **Results Dir** | `--results-dir` | Folder to save output visualizations. Default: `results/`. |
| **Compare Quality** | `--compare-quality` or `-cq` | Enable the technical quality assessment (No-Reference IQA). |

### Example Command

```sh
python pix-analyse.py original.png distorted.png -cq --min-area 200 --results-dir analysis_output/

```

---

## Requirements

Ensure you have the following Python packages installed:

```sh
pip install opencv-python numpy scikit-image brisque

```

or

```sh
pip install -r requirements.txt

```

---

## Technical Background

The tool utilizes a **Top-Down approach** for quality assessment by combining pixel-level fidelity (PSNR/SSIM) with high-level statistical features (BRISQUE).

* **SSIM** focuses on structural changes rather than just pixel intensity.
* **BRISQUE** evaluates the "naturalness" of an image without needing a reference.
* **Entropy and Sharpness** are critical for distinguishing between authentic detail and technical distortions like Gaussian blur.
