from PIL import Image
import requests
from io import BytesIO
import numpy as np
import matplotlib.pyplot as plt

# ZDJECIA DO TESTÓW:
#url = "https://upload.wikimedia.org/wikipedia/commons/8/82/Vihren_%26_Kutelo_Pirin_Mountains_Bulgaria_2025.jpg"
#url = "https://upload.wikimedia.org/wikipedia/commons/e/ef/Dark_night_sky.jpg"
#url = "https://upload.wikimedia.org/wikipedia/commons/d/d5/Patronus.jpg"
url = "https://upload.wikimedia.org/wikipedia/commons/f/fd/Crayfish_low_contrast.JPG"

response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
print("STATUS HTTP:", response.status_code)
print("CONTENT-TYPE:", response.headers.get("Content-Type"))

image = Image.open(BytesIO(response.content)).convert("RGB")


gray_pixels = np.array(image.convert("L"), dtype=np.uint8).flatten()
img_np = np.array(image, dtype=np.uint8)
r = img_np[:, :, 0].flatten()
g = img_np[:, :, 1].flatten()
b = img_np[:, :, 2].flatten()


total_pixels = gray_pixels.size
dark_ratio = np.sum(gray_pixels < 10) / total_pixels
bright_ratio = np.sum(gray_pixels > 245) / total_pixels
mean_brightness = float(np.mean(gray_pixels))
p5, p95 = np.percentile(gray_pixels, [5, 95])
contrast_range = float(p95 - p5)

if dark_ratio > 0.15:
    quality = "Niedoświetlone"
elif bright_ratio > 0.15:
    quality = "Prześwietlone"
elif contrast_range < 60:
    quality = "Niski kontrast"
else:
    quality = "Jakość OK"

print("\n=== ANALIZA JAKOŚCI ZDJĘCIA ===")
print(f"Średnia jasność: {mean_brightness:.1f}")
print(f"Piksele bardzo ciemne (<10): {dark_ratio*100:.2f}%")
print(f"Piksele bardzo jasne (>245): {bright_ratio*100:.2f}%")
print(f"Rozpiętość kontrastu (P95–P5): {contrast_range:.1f}")
print("OCENA JAKOŚCI:", quality)


def gamma_correction(img, gamma):
    img_np = np.array(img, dtype=np.float32) / 255.0
    img_corr = np.clip(np.power(img_np, gamma), 0, 1)
    return Image.fromarray((img_corr * 255).astype(np.uint8))

def contrast_stretch(img):
    gray = np.array(img.convert("L"), dtype=np.uint8)
    p5, p95 = np.percentile(gray, [5, 95])
    if p95 <= p5 + 1:
        return img
    gray_f = gray.astype(np.float32)
    stretched = np.clip((gray_f - p5) * 255 / (p95 - p5), 0, 255)
    scale = (stretched + 1) / (gray_f + 1)
    rgb = np.array(img, dtype=np.float32)
    return Image.fromarray(np.clip(rgb * scale[..., None], 0, 255).astype(np.uint8))


fixed_image = None

if quality == "Niedoświetlone":
    fixed_image = gamma_correction(image, 0.7)
    print("Korekta: Rozjaśnienie")
elif quality == "Prześwietlone":
    fixed_image = gamma_correction(image, 7.0)
    print("Korekta: Przyciemnienie")
elif quality == "Niski kontrast":
    fixed_image = contrast_stretch(image)
    print("Korekta: Rozciągnięcie kontrastu (P5–P95)")
else:
    print("Korekta: Brak potrzeby poprawy")


def make_window(title, img, gray_vals, rr, gg, bb):
    fig = plt.figure(figsize=(12, 9))
    gs = fig.add_gridspec(
        2, 2,
        height_ratios=[3.5, 1], 
        width_ratios=[1, 1]
    )

    
    ax_img = fig.add_subplot(gs[0, :])
    ax_img.imshow(img)
    ax_img.axis("off")
    ax_img.set_title(title, fontsize=14)  

    
    ax_gray = fig.add_subplot(gs[1, 0])
    ax_gray.hist(gray_vals, bins=256)
    ax_gray.set_title("Histogram jasności (grayscale)")
    ax_gray.set_xlabel("Jasność (0–255)")
    ax_gray.set_ylabel("Liczba pikseli")
    ax_gray.set_xlim(0, 255)

    
    ax_rgb = fig.add_subplot(gs[1, 1])
    ax_rgb.hist(rr, bins=256, color="red", alpha=0.5, label="R")
    ax_rgb.hist(gg, bins=256, color="green", alpha=0.5, label="G")
    ax_rgb.hist(bb, bins=256, color="blue", alpha=0.5, label="B")
    ax_rgb.set_title("Histogramy kanałów RGB")
    ax_rgb.set_xlabel("Wartość (0–255)")
    ax_rgb.set_xlim(0, 255)
    ax_rgb.legend(fontsize=9)

    fig.tight_layout()
    return fig


fig1 = make_window("Oryginał", image, gray_pixels, r, g, b)


if fixed_image is not None:
    fixed_gray = np.array(fixed_image.convert("L"), dtype=np.uint8).flatten()
    fixed_np = np.array(fixed_image, dtype=np.uint8)
    fr = fixed_np[:, :, 0].flatten()
    fg = fixed_np[:, :, 1].flatten()
    fb = fixed_np[:, :, 2].flatten()

    fig2 = make_window("Po poprawie", fixed_image, fixed_gray, fr, fg, fb)
else:
    
    fig2 = plt.figure(figsize=(12, 6))
    plt.title("Po poprawie")
    plt.text(0.5, 0.5, "Brak poprawy (jakość OK)", ha="center", va="center", fontsize=16)
    plt.axis("off")


plt.show()

input("\nEnter aby zakończyć...")
