"""Experimental: suggests damaged parts from a photo. The only file that uses AI. It never returns prices."""
import base64
import io
from typing import Literal

import anthropic
from PIL import Image, ImageOps
from pydantic import BaseModel, ValidationError

from estimate import materials

MODEL = "claude-opus-5-6"
MAX_SIDE = 1568
PROMPT = """List the car parts with visible damage in this photo, as a garage would name them on a repair estimate \
(for example "Front bumper" or "Headlamp LH"). Use LH and RH from the driver's point of view. For each part pick the \
material it is usually made of. Include only damage you can see. Return an empty list if you see none or this is not a car."""


def shrink(data):
    """Smaller upload, and re-saving drops the location data stored in the photo."""
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except (OSError, Image.DecompressionBombError):
        raise ValueError("This file could not be opened as a photo. Try a JPG or PNG.") from None
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    image.info.clear()
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue()


def suggest_parts(data, rules, client=None):
    class Damage(BaseModel):
        part: str
        material: Literal[*materials(rules)]

    class Damages(BaseModel):
        damage: list[Damage]

    image = base64.standard_b64encode(shrink(data)).decode()
    try:
        client = client or anthropic.Anthropic(timeout=60, max_retries=1)
        reply = client.messages.parse(
            model=MODEL, max_tokens=16000, output_format=Damages,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image}},
                {"type": "text", "text": PROMPT}]}])
    except anthropic.AuthenticationError:
        raise ValueError("The API key was not accepted. Check ANTHROPIC_API_KEY and restart the app.") from None
    except anthropic.RateLimitError:
        raise ValueError("The photo service is busy. Wait a minute and try again.") from None
    except anthropic.APIConnectionError:
        raise ValueError("The photo service could not be reached. Check your internet connection.") from None
    except anthropic.APIStatusError as error:
        raise ValueError(f"The photo service returned an error ({error.status_code}). Add the parts yourself for now.") from None
    except ValidationError:
        raise ValueError("The photo could not be read. Add the parts yourself for now.") from None
    if reply.stop_reason != "end_turn" or reply.parsed_output is None:
        raise ValueError("The photo could not be read. Add the parts yourself for now.")
    return [(d.part, d.material) for d in reply.parsed_output.damage]
