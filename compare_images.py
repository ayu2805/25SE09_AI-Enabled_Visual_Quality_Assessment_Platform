import cv2
from skimage.metrics import structural_similarity

def compare_images(imageA_path, imageB_path):
    imageA = cv2.imread(imageA_path)
    imageB = cv2.imread(imageB_path)

    grayA = cv2.cvtColor(imageA, cv2.COLOR_BGR2GRAY)
    grayB = cv2.cvtColor(imageB, cv2.COLOR_BGR2GRAY)

    (score, diff) = structural_similarity(grayA, grayB, full=True)
    diff = (diff * 255).astype("uint8")

    print(f"SSIM Similarity Score: {score}")

    cv2.imshow("Image A", grayA)
    cv2.imshow("Image B", grayB)
    cv2.imshow("Difference Map", diff)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

if __name__ == "__main__":
    compare_images("image1.jpg", "image2.jpg")
