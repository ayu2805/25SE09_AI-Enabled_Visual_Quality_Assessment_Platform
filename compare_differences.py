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

def get_psnr(imageA, imageB):
    return cv2.PSNR(imageA, imageB)

def get_histogram_correlation(imageA, imageB):
    hsvA = cv2.cvtColor(imageA, cv2.COLOR_BGR2HSV)
    hsvB = cv2.cvtColor(imageB, cv2.COLOR_BGR2HSV)
    
    total_score = 0
    for i in range(3):
        histA = cv2.calcHist([hsvA], [i], None, [256], [0, 256])
        histB = cv2.calcHist([hsvB], [i], None, [256], [0, 256])
        
        cv2.normalize(histA, histA, 0, 1, cv2.NORM_MINMAX)
        cv2.normalize(histB, histB, 0, 1, cv2.NORM_MINMAX)
        
        total_score += cv2.compareHist(histA, histB, cv2.HISTCMP_CORREL)
    
    return total_score / 3

def compare_differences(imageA_path, imageB_path, results_dir, min_area):
    imageA = cv2.imread(imageA_path)
    imageB = cv2.imread(imageB_path)

    if imageA is None or imageB is None:
        print("Error: Could not read one or both images.")
        return

    imageA, imageB = resize_to_smaller(imageA, imageB)

    psnr_value = get_psnr(imageA, imageB)
    hist_score = get_histogram_correlation(imageA, imageB)

    grayA = cv2.cvtColor(imageA, cv2.COLOR_BGR2GRAY)
    grayB = cv2.cvtColor(imageB, cv2.COLOR_BGR2GRAY)

    (score, diff) = structural_similarity(grayA, grayB, full=True)
    diff = (diff * 255).astype("uint8")

    heatmap_input = 255 - diff
    heatmap = cv2.applyColorMap(heatmap_input, cv2.COLORMAP_JET)
    
    thresh = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    
    cnts = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = cnts[0] if len(cnts) == 2 else cnts[1]

    mask = np.zeros(imageA.shape, dtype="uint8")
    vis_boxes = imageA.copy()
    overlay_base = imageA.copy()

    print(f"--- Comparison Metrics ---")
    print(f"SSIM Score: {float(score):.4f} (1.0 is identical)")
    print(f"PSNR Value: {psnr_value:.2f} dB")
    print(f"Histogram Correlation: {hist_score:.4f} (1.0 is identical)")
    print(f"--------------------------")
    print(f"Found {len(cnts)} raw contours.")

    filtered_count = 0
    for c in cnts:
        if cv2.contourArea(c) > min_area:
            filtered_count += 1
            (x, y, w, h) = cv2.boundingRect(c)
            
            cv2.rectangle(vis_boxes, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            cv2.drawContours(mask, [c], 0, (0, 0, 255), -1)
            cv2.drawContours(overlay_base, [c], 0, (0, 0, 255), -1)

    overlay = cv2.addWeighted(imageA, 0, overlay_base, 1, 0)

    print(f"Contours remaining after filter: {filtered_count}")

    thresh_path = os.path.join(results_dir, "threshold.png")
    mask_path = os.path.join(results_dir, "mask.png")
    boxes_path = os.path.join(results_dir, "boxes.png")
    overlay_path = os.path.join(results_dir, "overlay.png")
    heatmap_path = os.path.join(results_dir, "heatmap.png")
    
    cv2.imwrite(heatmap_path, heatmap)
    cv2.imwrite(thresh_path, thresh)
    cv2.imwrite(mask_path, mask)
    cv2.imwrite(boxes_path, vis_boxes)
    cv2.imwrite(overlay_path, overlay)
    
    print(f"Saved: {thresh_path}")
    print(f"Saved: {mask_path}")
    print(f"Saved: {boxes_path}")
    print(f"Saved: {overlay_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("first_image", help="Path to the first image")
    parser.add_argument("second_image", help="Path to the second image")
    parser.add_argument("--min-area", type=int, default=100, help="Minimum contour area to consider a difference")
    parser.add_argument("--results-dir", default="results", help="Directory to store output files (default: results/)",)
    args = parser.parse_args()
    results_dir = ensure_results_dir(args.results_dir)

    compare_differences(args.first_image, args.second_image, results_dir, args.min_area)
