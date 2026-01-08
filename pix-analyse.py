import argparse
import cv2
import os
import numpy as np
from brisque import BRISQUE
from skimage.metrics import structural_similarity

class ImageIQA:
    """Class for No-Reference Image Quality Assessment."""

    @staticmethod
    def get_sharpness(img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return cv2.Laplacian(gray, cv2.CV_64F).var()

    @staticmethod
    def get_snr(img):
        mean_signal = np.mean(img)
        std_noise = np.std(img)
        if std_noise == 0:
            return float('inf')
        return 20 * np.log10(mean_signal / std_noise)

    @staticmethod
    def get_entropy(img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist_norm = hist.ravel() / hist.sum()
        logs = np.log2(hist_norm + 1e-7)
        return -1 * (hist_norm * logs).sum()

    @staticmethod
    def get_brisque(img):
        obj = BRISQUE(url=False)
        try:
            return obj.score(img)
        except Exception:
            return -1.0

class ImageComparator:
    """Class for Full-Reference difference analysis between two images."""

    def __init__(self, min_area=100):
        self.min_area = min_area

    def resize_to_match(self, img1, img2):
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        target_h, target_w = min(h1, h2), min(w1, w2)

        r1 = cv2.resize(img1, (target_w, target_h), interpolation=cv2.INTER_AREA)
        r2 = cv2.resize(img2, (target_w, target_h), interpolation=cv2.INTER_AREA)
        return r1, r2

    def get_hist_correlation(self, img1, img2):
        hsv1 = cv2.cvtColor(img1, cv2.COLOR_BGR2HSV)
        hsv2 = cv2.cvtColor(img2, cv2.COLOR_BGR2HSV)
        scores = []
        for i in range(3):
            h1 = cv2.calcHist([hsv1], [i], None, [256], [0, 256])
            h2 = cv2.calcHist([hsv2], [i], None, [256], [0, 256])
            cv2.normalize(h1, h1, 0, 1, cv2.NORM_MINMAX)
            cv2.normalize(h2, h2, 0, 1, cv2.NORM_MINMAX)
            scores.append(cv2.compareHist(h1, h2, cv2.HISTCMP_CORREL))
        return np.mean(scores)

    def analyze_differences(self, img1, img2):
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

        score, diff = structural_similarity(gray1, gray2, full=True)
        diff = (diff * 255).astype("uint8")

        thresh = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
        cnts = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = cnts[0] if len(cnts) == 2 else cnts[1]

        return score, diff, thresh, cnts

class Pipeline:
    """Main execution pipeline."""

    def __init__(self, args):
        self.args = args
        self.img1 = cv2.imread(args.first_image)
        self.img2 = cv2.imread(args.second_image)

        if self.img1 is None or self.img2 is None:
            raise FileNotFoundError("One or both image paths are invalid.")

        os.makedirs(args.results_dir, exist_ok=True)
        self.iqa = ImageIQA()
        self.comp = ImageComparator(args.min_area)

    def run_quality_check(self):
        print("NO-REFERENCE QUALITY ASSESSMENT")
        data = {}
        for name, img in [("Image 1", self.img1), ("Image 2", self.img2)]:
            data[name] = {
                "Sharpness": self.iqa.get_sharpness(img),
                "SNR": self.iqa.get_snr(img),
                "Entropy": self.iqa.get_entropy(img),
                "BRISQUE": self.iqa.get_brisque(img)
            }

        w = {"Sharpness": 0.4, "SNR": 0.3, "Entropy": 0.2, "BRISQUE": 0.1}
        
        for name in data:
            s_val = data[name]["Sharpness"] / max(data["Image 1"]["Sharpness"], data["Image 2"]["Sharpness"])
            n_val = data[name]["SNR"] / max(data["Image 1"]["SNR"], data["Image 2"]["SNR"])
            e_val = data[name]["Entropy"] / max(data["Image 1"]["Entropy"], data["Image 2"]["Entropy"])
            b_val = data[name]["BRISQUE"] / max(data["Image 1"]["BRISQUE"], data["Image 2"]["BRISQUE"])
            
            data[name]["IQS"] = (w["Sharpness"] * s_val) + (w["SNR"] * n_val) + (w["Entropy"] * e_val) - (w["BRISQUE"] * b_val)

        header = f"{'Metric':<20} | {'Image 1':<15} | {'Image 2':<15} | {'Winner'}"
        print(header + "\n" + "-" * len(header))

        for key in ["Sharpness", "SNR", "Entropy", "BRISQUE"] + ["IQS"]:
            v1, v2 = data["Image 1"][key], data["Image 2"][key]
            if key == "BRISQUE":
                winner = "Img 1" if v1 < v2 else "Img 2"
            else:
                winner = "Img 1" if v1 > v2 else "Img 2"
            print(f"{key:<20} | {v1:<15.4f} | {v2:<15.4f} | {winner}")

    def run_difference_analysis(self):
        print("FULL-REFERENCE DIFFERENCE ANALYSIS")

        # Resize and Analyze
        r1, r2 = self.comp.resize_to_match(self.img1, self.img2)
        ssim_val, diff, thresh, cnts = self.comp.analyze_differences(r1, r2)

        # Metrics
        print(f"SSIM: {ssim_val:.4f}")
        print(f"PSNR: {cv2.PSNR(r1, r2):.2f} dB")
        print(f"Hist Corr: {self.comp.get_hist_correlation(r1, r2):.4f}")

        # Visualizations
        heatmap = cv2.applyColorMap(255 - diff, cv2.COLORMAP_JET)
        vis_boxes = r1.copy()
        mask = np.zeros(r1.shape, dtype="uint8")

        f_count = 0
        for c in cnts:
            if cv2.contourArea(c) > self.args.min_area:
                f_count += 1
                x, y, w, h = cv2.boundingRect(c)
                cv2.rectangle(vis_boxes, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.drawContours(mask, [c], 0, (255, 255, 255), -1)

        # Save outputs
        out_path = lambda f: os.path.join(self.args.results_dir, f)
        cv2.imwrite(out_path("diff_heatmap.png"), heatmap)
        cv2.imwrite(out_path("diff_thresh.png"), thresh)
        cv2.imwrite(out_path("diff_boxes.png"), vis_boxes)
        cv2.imwrite(out_path("diff_mask.png"), mask)

        print(f"Filtered Contours: {f_count}")
        print(f"Results saved to: {self.args.results_dir}/")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Image Quality and Difference Pipeline")
    parser.add_argument("first_image", help="Path to image A")
    parser.add_argument("second_image", help="Path to image B")
    parser.add_argument("--min-area", type=int, default=100)
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--compare-quality", "-cq", action="store_true")

    args = parser.parse_args()

    try:
        pipe = Pipeline(args)
        if args.compare_quality:
            pipe.run_quality_check()
        else:
            pipe.run_difference_analysis()
    except Exception as e:
        print(f"Error: {e}")
