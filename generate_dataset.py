import csv
import itertools
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DATASET_DIR = Path(__file__).parent / "data" / "dataset"
FONTS_DIR = Path(r"C:\Windows\Fonts")
FONTS = {
    "arial": "arial.ttf",
    "times": "times.ttf",
    "courier": "cour.ttf",
    "verdana": "verdana.ttf",
}
SIZES = [20, 28, 36]
VARIANTS = ["clean", "noisy"]
TEXTS = {
    "uk": [
        "Комп'ютерна система отримує зображення і розпізнає на ньому друкований текст.",
        "Кожна заявка проходить три етапи: обробку зображення, розпізнавання і аналіз.",
        "Багатопроцесорна система обслуговує кілька заявок одночасно.",
        "Час обслуговування залежить від розміру зображення і кількості слів.",
        "Черга заявок працює за принципом: перший прийшов, перший обслужений.",
        "Прискорення показує, у скільки разів паралельна обробка швидша за послідовну.",
    ],
    "en": [
        "The computer system receives an image and recognises the printed text on it.",
        "Each request passes three stages: preprocessing, recognition and analysis.",
        "A multiprocessor system serves several requests at the same time.",
        "Service time depends on the image size and on the number of words.",
        "The request queue works on a first come, first served basis.",
        "Speedup shows how many times parallel processing is faster than sequential.",
    ],
}


def render_text(text, font_path, size, width_chars=36, margin=30):
    font = ImageFont.truetype(str(font_path), size)
    lines = textwrap.wrap(text, width=width_chars)
    line_height = int(size * 1.4)
    width = int(max(font.getlength(line) for line in lines)) + 2 * margin
    height = len(lines) * line_height + 2 * margin
    image = Image.new("L", (width, height), color=255)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text((margin, margin + i * line_height), line, font=font, fill=0)
    return image


def add_noise(image, amount, rng):
    pixels = np.array(image)
    r = rng.random(pixels.shape)
    pixels[r < amount / 2] = 0
    pixels[r > 1 - amount / 2] = 255
    return Image.fromarray(pixels)


def distort(image, rng):
    angle = rng.uniform(-2, 2)
    image = image.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=255)
    image = image.filter(ImageFilter.GaussianBlur(radius=0.6))
    return add_noise(image, 0.03, rng)


def generate(out_dir, seed=42):
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    rows = []
    combos = itertools.product(TEXTS, FONTS, SIZES)
    for j, (lang, font_name, size) in enumerate(combos):
        text = TEXTS[lang][j % len(TEXTS[lang])]
        clean = render_text(text, FONTS_DIR / FONTS[font_name], size)
        for variant in VARIANTS:
            image = distort(clean, rng) if variant == "noisy" else clean
            number = len(rows) + 1
            name = f"{number:03d}_{lang}_{font_name}_{size}_{variant}.png"
            image.save(out_dir / name)
            rows.append({"file": name, "lang": lang, "font": font_name,
                         "size": size, "variant": variant, "text": text})

    with open(out_dir / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "lang", "font", "size", "variant", "text"])
        writer.writeheader()
        writer.writerows(rows)

    Image.new("L", (400, 120), color=255).save(out_dir / "blank.png")
    (out_dir / "broken.png").write_text("this is not an image", encoding="utf-8")
    return rows


if __name__ == "__main__":
    rows = generate(DATASET_DIR)
    print(f"Generated {len(rows)} images in {DATASET_DIR}")
    print("First:", rows[0]["file"], "| Last:", rows[-1]["file"])
