from io import BytesIO
from typing import Dict, List, Tuple
from PIL import Image


_NAMED_COLORS: List[Tuple[str, Tuple[int, int, int]]] = [
    ("Black", (20, 20, 25)),
    ("White", (240, 240, 245)),
    ("Grey", (128, 128, 135)),
    ("Silver", (192, 196, 202)),
    ("Navy Blue", (22, 38, 84)),
    ("Blue", (45, 115, 225)),
    ("Cyan", (14, 180, 210)),
    ("Red", (215, 55, 55)),
    ("Maroon", (120, 25, 35)),
    ("Green", (40, 155, 85)),
    ("Yellow", (235, 195, 45)),
    ("Orange", (235, 125, 35)),
    ("Brown", (120, 72, 42)),
    ("Tan", (205, 175, 130)),
    ("Pink", (230, 120, 165)),
    ("Purple", (135, 70, 195)),
    ("Gold", (212, 175, 55)),
]


def _closest_color_name(rgb: Tuple[int, int, int]) -> str:
    r, g, b = rgb
    best_name = "Unknown"
    best_dist = float("inf")
    for name, (cr, cg, cb) in _NAMED_COLORS:
        dist = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def extract_image_signature(image_bytes: bytes) -> Dict[str, object]:
    """Compute perceptual dHash, RGB histogram, and dominant colours using Pillow."""
    with Image.open(BytesIO(image_bytes)) as img:
        rgb_img = img.convert("RGB")
        width, height = rgb_img.size

        # Difference hash (dHash 8x8 -> 64 bits)
        gray = rgb_img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = list(gray.getdata())
        bits = []
        for row in range(8):
            for col in range(8):
                left = pixels[row * 9 + col]
                right = pixels[row * 9 + col + 1]
                bits.append("1" if left > right else "0")
        dhash_hex = f"{int(''.join(bits), 2):016x}"

        # Dominant colors via quantized palette
        small = rgb_img.resize((64, 64), Image.Resampling.BILINEAR)
        quantized = small.quantize(colors=4, method=Image.Quantize.MEDIANCUT).convert("RGB")
        palette_counts = quantized.getcolors(maxcolors=16) or []
        palette_counts.sort(key=lambda x: x[0], reverse=True)
        dominant_colors: List[str] = []
        for _, color_rgb in palette_counts[:3]:
            cname = _closest_color_name(color_rgb)
            if cname not in dominant_colors:
                dominant_colors.append(cname)

        # Compact 12-bin normalized color signature
        hist = small.histogram()
        bins: List[float] = []
        total_pixels = 64 * 64
        for channel_offset in (0, 256, 512):
            for b_idx in range(4):
                start = channel_offset + b_idx * 64
                bins.append(round(sum(hist[start : start + 64]) / total_pixels, 4))

        return {
            "dimensions": f"{width}x{height}",
            "dhash": dhash_hex,
            "dominant_colors": dominant_colors,
            "color_histogram": bins,
        }


def compare_image_signatures(sig_a: Dict[str, object], sig_b: Dict[str, object]) -> float:
    """Return 0-100 perceptual + color histogram similarity between two image signatures."""
    if not sig_a or not sig_b:
        return 0.0

    # dHash Hamming similarity
    hash_score = 0.0
    ha = str(sig_a.get("dhash") or "")
    hb = str(sig_b.get("dhash") or "")
    if len(ha) == 16 and len(hb) == 16:
        xor = int(ha, 16) ^ int(hb, 16)
        dist = bin(xor).count("1")
        hash_score = max(0.0, (1.0 - dist / 64.0) * 100.0)

    # Histogram cosine similarity
    hist_a = sig_a.get("color_histogram") or []
    hist_b = sig_b.get("color_histogram") or []
    hist_score = 0.0
    if len(hist_a) == len(hist_b) and len(hist_a) > 0:
        dot = sum(float(x) * float(y) for x, y in zip(hist_a, hist_b))
        mag_a = sum(float(x) ** 2 for x in hist_a) ** 0.5
        mag_b = sum(float(y) ** 2 for y in hist_b) ** 0.5
        if mag_a > 0 and mag_b > 0:
            hist_score = (dot / (mag_a * mag_b)) * 100.0

    return round(0.45 * hash_score + 0.55 * hist_score, 2)
