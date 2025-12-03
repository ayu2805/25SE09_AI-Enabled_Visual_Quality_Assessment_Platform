import argparse
import cv2
import numpy as np
from brisque import BRISQUE

def get_laplacian_variance(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return 0.0
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    return laplacian_var

def get_snr(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return 0.0
    mean_signal = np.mean(img)
    std_noise = np.std(img)
    if std_noise == 0:
        return float('inf')
    snr = 20 * np.log10(mean_signal / std_noise)
    return snr

def get_entropy(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return 0.0
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
    hist_norm = hist.ravel() / hist.sum()
    logs = np.log2(hist_norm + 1e-7)
    entropy = -1 * (hist_norm * logs).sum()
    return entropy

def get_brisque_score(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return 0.0
    obj = BRISQUE(url=False)
    try:
        score = obj.score(img)
    except Exception:
        score = -1
    return score

def compare_quality(img1_path, img2_path):
    metrics = {
        "Image 1": {
            "Laplacian Variance (Sharpness)": get_laplacian_variance(img1_path),
            "SNR (Noise Score)": get_snr(img1_path),
            "Entropy": get_entropy(img1_path),
            "BRISQUE": get_brisque_score(img1_path)
        },
        "Image 2": {
            "Laplacian Variance (Sharpness)": get_laplacian_variance(img2_path),
            "SNR (Noise Score)": get_snr(img2_path),
            "Entropy": get_entropy(img2_path),
            "BRISQUE": get_brisque_score(img2_path)
        }
    }

    max_sharp = max(metrics["Image 1"]["Laplacian Variance (Sharpness)"], metrics["Image 2"]["Laplacian Variance (Sharpness)"]) or 1
    max_noise = max(metrics["Image 1"]["SNR (Noise Score)"], metrics["Image 2"]["SNR (Noise Score)"]) or 1
    max_ent = max(metrics["Image 1"]["Entropy"], metrics["Image 2"]["Entropy"]) or 1

    for img in ["Image 1", "Image 2"]:
        n_sharp = metrics[img]["Laplacian Variance (Sharpness)"] / max_sharp
        n_noise = metrics[img]["SNR (Noise Score)"] / max_noise
        n_ent = metrics[img]["Entropy"] / max_ent
        
        score = (0.4 * n_sharp) + (0.3 * n_noise) + (0.3 * n_ent)
        metrics[img]["Quality Score"] = score

    print(f"{'Metric':<20} | {'Image 1':<15} | {'Image 2':<15} | {'Better Image'}")
    print("-" * 65)
    
    display_keys = ["Laplacian Variance (Sharpness)", "SNR (Noise Score)", "Entropy", "BRISQUE", "Quality Score"]
    
    for key in display_keys:
        val1 = metrics["Image 1"][key]
        val2 = metrics["Image 2"][key]
        
        if key == "BRISQUE":
            winner = "Image 1" if val1 < val2 else "Image 2"
        else:
            winner = "Image 1" if val1 > val2 else "Image 2"
            
        print(f"{key:<20} | {val1:<15.4f} | {val2:<15.4f} | {winner}")

    score1 = metrics["Image 1"]["Quality Score"]
    score2 = metrics["Image 2"]["Quality Score"]

    print("-" * 65)
    if score1 > score2:
        print(f"CONCLUSION: Image 1 ({img1_path}) has better quality.")
    elif score2 > score1:
        print(f"CONCLUSION: Image 2 ({img2_path}) has better quality.")
    else:
        print("CONCLUSION: Both images have identical quality scores.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("first_image", help="Path to the first image")
    parser.add_argument("second_image", help="Path to the second image")
    args = parser.parse_args()

    compare_quality(args.first_image, args.second_image)
