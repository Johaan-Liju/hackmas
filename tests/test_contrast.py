"""Contrast of the colours in style.css against the darkest and lightest parts of the textures they sit on (WCAG 2.2 AA)."""
import re
import unittest
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent.parent
TEXT, BORDER = 4.5, 3  # the least contrast allowed
EXTREMES = (.01, .99)  # darkest and lightest pixels, leaving out single specks
LIGHT = .5  # relative luminance above which a colour is meant for a dark surface
CONTROLS = re.compile(r"input|select|button|dropzone|checkbox|toggle|gone|focus", re.I)
COLOUR = re.compile(r"#[0-9a-f]{6}\b|#[0-9a-f]{3}\b|rgba?\([^)]*\)", re.I)


def luminance(rgb):
    value = np.asarray(rgb, float) / 255
    linear = np.where(value <= .04045, value / 12.92, ((value + .055) / 1.055) ** 2.4)
    return linear @ (.2126, .7152, .0722)


def parse(colour):
    """(r, g, b, alpha) of a hex or rgb() colour."""
    if colour.startswith("#"):
        digits = colour[1:] if len(colour) == 7 else "".join(c * 2 for c in colour[1:])
        return (*bytes.fromhex(digits), 1)
    numbers = [float(n) / (100 if n.endswith("%") else 1) for n in re.findall(r"[\d.]+%?", colour)]
    return (*numbers[:3], numbers[3] if len(numbers) > 3 else 1)


@lru_cache(maxsize=None)
def surfaces(texture):
    """The darkest and the lightest colour of a texture."""
    pixels = np.asarray(Image.open(ROOT / "static" / f"{texture}.jpg").convert("RGB")).reshape(-1, 3)
    order = np.argsort(luminance(pixels))
    return tuple(tuple(pixels[order[int(q * (len(order) - 1))]]) for q in EXTREMES)


def contrast(colour, surface):
    *rgb, alpha = colour
    seen = np.multiply(rgb, alpha) + np.multiply(surface, 1 - alpha)
    low, high = sorted((luminance(seen), luminance(surface)))
    return (high + .05) / (low + .05)


def read_style():
    """The :root variables, and (selector, property, value) for every declaration outside forced colours."""
    css = re.sub(r"/\*.*?\*/", "", (ROOT / "style.css").read_text(encoding="utf-8"), flags=re.S)
    css = re.sub(r"@media[^{]*forced-colors[^{]*\{(?:[^{}]*\{[^{}]*\})*\s*\}", "", css)
    variables = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", css))
    found = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for declaration in body.split(";"):
            name, _, value = declaration.partition(":")
            value = re.sub(r"var\((--[\w-]+)\)", lambda m: variables.get(m[1], "").strip(), value)
            found.append((" ".join(selector.split()), name.strip(), value.strip()))
    return variables, found


class Contrast(unittest.TestCase):
    def setUp(self):
        self.variables, self.declarations = read_style()

    def check(self, colours, textures, least):
        """colours: {where it is used: css colour}"""
        low = [f"{where}: {colour} on {texture} is {ratio:.2f}:1, needs {least}:1"
               for where, colour in colours.items() for texture in textures
               if (ratio := min(contrast(parse(colour), surface) for surface in surfaces(texture))) < least]
        if low:
            self.fail("\n" + "\n".join(low))

    def text_colours(self, light):
        colours = {name: self.variables[name].strip() for name in ("--ink", "--quiet")}
        colours |= {selector: match[0] for selector, name, value in self.declarations
                    if name == "color" and (match := COLOUR.search(value))}
        chosen = {where: c for where, c in colours.items() if (luminance(parse(c)[:3]) > LIGHT) == light}
        self.assertTrue(chosen, "no such text colour found in style.css")
        return chosen

    def test_dark_text_on_concrete_and_paper(self):
        self.check(self.text_colours(light=False), ("concrete", "paper"), TEXT)

    def test_light_text_on_blue(self):
        self.check(self.text_colours(light=True), ("blue",), TEXT)

    def test_ink_on_amber(self):
        self.check({"--ink": self.variables["--ink"].strip()}, ("amber",), TEXT)

    def test_borders_of_controls_on_concrete_and_paper(self):
        borders = {f"{selector} {name}": match[0] for selector, name, value in self.declarations
                   if re.fullmatch(r"(border|outline)(-(top|bottom|left|right))?(-color)?", name) and CONTROLS.search(selector)
                   and (match := COLOUR.search(value)) and luminance(parse(match[0])[:3]) <= LIGHT}  # light ones are the focus ring's halo
        self.assertTrue(borders, "no control borders found in style.css")
        self.check(borders, ("concrete", "paper"), BORDER)


if __name__ == "__main__":
    unittest.main()
