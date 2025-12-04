# PixAnalyzer
This repository contains two Python scripts for analyzing and comparing images: one for detecting visual differences between two images and another for comparing their technical quality.

## 1. compare_differences.py
This script identifies visual differences between two images using Structural Similarity Index (SSIM). It generates visualization masks, bounding boxes around differences, and heatmaps.

### Features
**Metrics:** Calculates SSIM, PSNR, and Histogram Correlation.  
**Visualizations:** Saves threshold maps, difference masks, bounding boxes, overlays, and heatmaps.  
**Filtering:** Allows filtering of small differences based on contour area.  

### Usage
```py
python compare_differences.py first_image.jpg second_image.jpg --min-area 100 --results-dir results/
```

| Argument      | Description                                                                            |
|---------------|----------------------------------------------------------------------------------------|
| first_image   | Path to the reference image.                                                           |
| second_image  | Path to the second image to compare.                                                   |
| --min-area    | (Optional) Minimum contour area (in pixels) to register as a difference. Default: 100. |
| --results-dir | (Optional) Folder to save output visualizations. Default: results/.                    |

## 2. compare_quality.py
This script evaluates and compares the technical quality of two images to determine which one is "better" based on statistical metrics.

### Features
**Metrics:**
* Laplacian Variance: Measures sharpness/focus.
* SNR: Signal-to-Noise Ratio.
* Entropy: Measures information content/detail.
* BRISQUE: Blind/Referenceless Image Spatial Quality Evaluator.  
**Scoring:** Calculates a weighted "Quality Score" to declare a winner.

### Usage
```py
python compare_quality.py first_image.jpg second_image.jpg
```

| Argument     | Description               |
|--------------|---------------------------|
| first_image  | Path to the first image.  |
| second_image | Path to the second image. |

### Requirements
Ensure you have the following Python packages installed:
```sh
pip install opencv-python numpy scikit-image brisque
```
