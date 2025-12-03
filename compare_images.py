import argparse
import cv2
import os
from skimage.metrics import structural_similarity

def ensure_results_dir(path="results"):
    os.makedirs(path, exist_ok=True)
    return path

def compare_images(imageA_path, imageB_path, results_dir):
    imageA = cv2.imread(imageA_path)
    imageB = cv2.imread(imageB_path)

    if imageA is None or imageB is None:
        print("Error: Could not read one or both images.")
        return

    grayA = cv2.cvtColor(imageA, cv2.COLOR_RGB2GRAY)
    grayB = cv2.cvtColor(imageB, cv2.COLOR_RGB2GRAY)
 
    (score, diff) = structural_similarity(grayA, grayB, full=True)
    diff = (diff * 255).astype("uint8")

    print(f"SSIM: {score}")
    print(f"Similarity Score: {float(score*100)}")

    diff_path = os.path.join(results_dir, "differences.png")
    cv2.imwrite(diff_path, diff)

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
