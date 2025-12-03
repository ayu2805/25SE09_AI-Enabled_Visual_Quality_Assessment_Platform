import argparse
import cv2
import os
import numpy as np
from skimage.metrics import structural_similarity

def ensure_results_dir(path="results"):
    os.makedirs(path, exist_ok=True)
    return path

def resize_to_smaller(imageA, imageB):
    h1, w1 = imageA.shape[:2]
    h2, w2 = imageB.shape[:2]

    target_h = min(h1, h2)
    target_w = min(w1, w2)

    if (h1, w1) != (target_h, target_w):
        imageA_resized = cv2.resize(imageA, (target_w, target_h), interpolation=cv2.INTER_AREA)
    else:
        imageA_resized = imageA

    if (h2, w2) != (target_h, target_w):
        imageB_resized = cv2.resize(imageB, (target_w, target_h), interpolation=cv2.INTER_AREA)
    else:
        imageB_resized = imageB

    return imageA_resized, imageB_resized

def compare_images(imageA_path, imageB_path, results_dir):
    imageA = cv2.imread(imageA_path)
    imageB = cv2.imread(imageB_path)

    if imageA is None or imageB is None:
        print("Error: Could not read one or both images.")
        return

    imageA, imageB = resize_to_smaller(imageA, imageB)

    grayA = cv2.cvtColor(imageA, cv2.COLOR_BGR2GRAY)
    grayB = cv2.cvtColor(imageB, cv2.COLOR_BGR2GRAY)

    (score, diff) = structural_similarity(grayA, grayB, full=True)
    diff = (diff * 255).astype("uint8")

    heatmap_input = 255 - diff
    heatmap = cv2.applyColorMap(heatmap_input, cv2.COLORMAP_TURBO)

    print(f"SSIM: {score}")
    print(f"Similarity Score: {float(score*100):.2f}%")

    diff_path = os.path.join(results_dir, "differences.png")
    heatmap_path = os.path.join(results_dir, "heatmap.png")
    
    cv2.imwrite(diff_path, diff)
    cv2.imwrite(heatmap_path, heatmap)
    
    print(f"Difference map saved to: {diff_path}")
    print(f"Heat map saved to: {heatmap_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("first", help="Path to the first image")
    parser.add_argument("second", help="Path to the second image")
    parser.add_argument(
        "--results-dir",
        default="results",
        help="Directory to store output files (default: results/)",
    )
    args = parser.parse_args()
    results_dir = ensure_results_dir(args.results_dir)

    compare_images(args.first, args.second, results_dir)
