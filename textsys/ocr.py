import pytesseract
from pytesseract import Output
from PIL import Image

LANG = "ukr+eng"


def load_image(source):
    if isinstance(source, Image.Image):
        return source
    return Image.open(source)


def ocr_image(source, lang=LANG, psm=3):
    img = load_image(source)
    return pytesseract.image_to_string(img, lang=lang, config=f"--psm {psm}")


def mean_confidence(source, lang=LANG, psm=3):
    img = load_image(source)
    data = pytesseract.image_to_data(img, lang=lang, config=f"--psm {psm}", output_type=Output.DICT)
    confs = [c for c, word in zip(data["conf"], data["text"]) if c >= 0 and word.strip()]
    if not confs:
        return 0.0
    return sum(confs) / len(confs)
