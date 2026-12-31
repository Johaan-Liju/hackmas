"""Experimental: marks damaged parts in a photo with a small model we trained. It runs inside the app and never returns prices."""
import io
import logging
from functools import cache
from pathlib import Path

import numpy as np
import onnxruntime
from PIL import Image, ImageOps

from errors import InputError

# The parts the model was trained on, in its order, with the material each is usually made of.
PARTS = {"Bonnet": "metal", "Bumper": "plastic", "Boot": "metal", "Door": "metal", "Fender": "metal", "Light": "plastic", "Windshield": "glass"}
SURE = .3  # guesses below this score are dropped, see "How good is the photo model?" in README.md
SCORE = dict(photos=479, right=82, found=62)  # measured with this file on photos the model never saw
SIDE = 320  # the model looks at a square this wide
MAX_SIDE = 1200
MAX_PIXELS = 50_000_000  # a larger photo takes too much memory to open
log = logging.getLogger(__name__)


def shrink(data):
    """A smaller copy to show on the page. Re-saving drops the location data stored in the photo."""
    try:
        image = Image.open(io.BytesIO(data))  # reads only the header, so the size is checked before any pixel is decoded
        fits = image.width * image.height <= MAX_PIXELS
        if fits:
            image = ImageOps.exif_transpose(image).convert("RGB")
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise _too_large(type(error).__name__) from None
    except (OSError, SyntaxError, ValueError) as error:  # Pillow raises all three for damaged files
        log.warning("Photo rejected: err_photo (%s)", type(error).__name__)
        raise InputError("err_photo") from None
    if not fits:
        raise _too_large("over MAX_PIXELS")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    image.info.clear()
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue()


def _too_large(cause):
    log.warning("Photo rejected: err_photo_size (%s)", cause)
    return InputError("err_photo_size", limit=MAX_PIXELS // 1_000_000)


@cache
def _model():
    return onnxruntime.InferenceSession(Path(__file__).parent / "model" / "parts.onnx", providers=["CPUExecutionProvider"])


def find_damage(data, model=None):
    """The surest box for each damaged part, as (left, top, width, height) in shares of the photo."""
    photo = Image.open(io.BytesIO(data)).convert("RGB")
    scale = SIDE / max(photo.size)
    w, h = (max(1, round(side * scale)) for side in photo.size)
    left, top = (SIDE - w) // 2, (SIDE - h) // 2
    square = Image.new("RGB", (SIDE, SIDE), (114, 114, 114))  # the grey border the model was trained with
    square.paste(photo.resize((w, h), Image.Resampling.BILINEAR), (left, top))
    pixels = np.asarray(square, np.float32).transpose(2, 0, 1)[None] / 255

    rows = (model or _model()).run(None, {"images": pixels})[0][0].T  # centre x, centre y, width, height, then a score per part
    rows, names = rows[np.argsort(rows[:, 4:].max(axis=1))], list(PARTS)
    found = {}
    for x, y, box_w, box_h, *scores in rows[rows[:, 4:].max(axis=1) >= SURE].tolist():
        x1, x2 = (min(max((x + side - left) / w, 0), 1) for side in (-box_w / 2, box_w / 2))
        y1, y2 = (min(max((y + side - top) / h, 0), 1) for side in (-box_h / 2, box_h / 2))
        found[names[scores.index(max(scores))]] = tuple(round(v, 4) for v in (x1, y1, x2 - x1, y2 - y1))  # the surest comes last and stays
    return {part: found[part] for part in PARTS if part in found}
