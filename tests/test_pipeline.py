import pytest
from PIL import Image, ImageDraw, ImageFont

from textsys.pipeline import Pipeline, timed

FONT_PATH = r"C:\Windows\Fonts\arial.ttf"


@pytest.fixture(scope="module")
def pipeline():
    return Pipeline(steps=["gray"], lang="eng")


def test_timed_returns_value_and_seconds():
    @timed
    def add(a, b):
        return a + b

    value, seconds = add(2, 3)
    assert value == 5
    assert seconds >= 0
    assert add.__name__ == "add"


def test_missing_file_is_error(pipeline, tmp_path):
    result = pipeline.process(tmp_path / "nope.png")
    assert result.status == "error"
    assert result.error.startswith("FileNotFoundError")


def test_broken_file_is_error(pipeline, tmp_path):
    path = tmp_path / "broken.png"
    path.write_text("this is not an image", encoding="utf-8")
    result = pipeline.process(path)
    assert result.status == "error"
    assert result.error.startswith("UnidentifiedImageError")


def test_blank_image_is_empty(pipeline, tmp_path):
    path = tmp_path / "blank.png"
    Image.new("L", (400, 120), color=255).save(path)
    result = pipeline.process(path)
    assert result.status == "empty"
    assert result.stats.word_count == 0


def test_rendered_text_is_recognised(pipeline, tmp_path):
    path = tmp_path / "hello.png"
    image = Image.new("L", (700, 120), color=255)
    font = ImageFont.truetype(FONT_PATH, 36)
    ImageDraw.Draw(image).text((30, 35), "Hello world from pipeline", font=font, fill=0)
    image.save(path)
    result = pipeline.process(path)
    assert result.status == "ok"
    assert "pipeline" in result.text.lower()
    assert result.t_total >= result.t_ocr > 0


def test_unknown_step_is_not_swallowed(tmp_path):
    path = tmp_path / "blank.png"
    Image.new("L", (100, 50), color=255).save(path)
    with pytest.raises(ValueError):
        Pipeline(steps=["blur"]).process(path)
