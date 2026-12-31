"""Draws a car from above and paints each damaged part by who pays for it."""
import base64
import re
from functools import cache
from pathlib import Path

# One side is drawn (the right, at the top, because the car faces left) and mirrored for the other.
SIDED = {
    "headlamp": ("glass", "M73 48C84 39 98 34 114 32C110 44 104 54 96 62C84 66 74 76 66 92L57 98C58 80 63 62 73 48Z"),
    "fender": ("panel", "M118 31C138 27 160 25 186 24.5L206 24.5L206 72C172 66 136 64 100 63C108 54 114 44 118 31Z"),
    "front_door": ("panel", "M209 24.5L322 24L322 60C286 62 250 66 209 72Z"),
    "rear_door": ("panel", "M325 24L436 24.5L436 66C400 61 362 59.5 325 60Z"),
    "quarter": ("panel", "M439 24.5C480 25 520 28 552 36L560 62C536 66 512 72 486 80L439 91Z"),
    "taillamp": ("glass", "M556 37C570 41 581 46 589 52C595 62 599 74 602 88L579 94C576 82 572 72 565 62Z"),
    "mirror": ("panel", "M226 19C228 8 238 2 252 4L247 19Z"),
    "front_tyre": ("rubber", "M112 22L112 14C112 11 114 9 117 9L165 9C168 9 170 11 170 14L170 22Z"),
    "rear_tyre": ("rubber", "M466 22L466 14C466 11 468 9 471 9L519 9C522 9 524 11 524 14L524 22Z"),
    "step": ("rubber", "M216 19L434 19L428 12L222 12Z"),
}
SINGLE = {
    "front_bumper": ("panel", "M56 40C31 64 21 104 21 150C21 196 31 236 56 260L70 250C52 226 43 190 43 150C43 110 52 74 70 50Z"),
    "grille": ("rubber", "M48 104C46 118 45.500 134 45.500 150C45.500 166 46 182 48 196L56 192C54.500 178 54 164 54 150C54 136 54.500 122 56 108Z"),
    "bonnet": ("panel", "M70 93C78 77 88 68 99 66C136 67 172 69 205 75C196 98 191 124 191 150C191 176 196 202 205 225C172 231 136 233 99 234C88 232 78 223 70 207L58 200C56.500 184 56 167 56 150C56 133 56.500 116 58 100Z"),
    "windshield": ("glass", "M209 76C200 99 195 124 195 150C195 176 200 201 209 224C228 219 246 213 262 206C257 188 255 169 255 150C255 131 257 112 262 94C246 87 228 81 209 76Z"),
    "roof": ("panel", "M266 94C261 112 259 131 259 150C259 169 261 188 266 206C316 211 382 211 432 205C436 187 438 169 438 150C438 131 436 113 432 95C382 89 316 89 266 94Z"),
    "rear_glass": ("glass", "M436 95C440 113 442 131 442 150C442 169 440 187 436 205L482 217C489 196 492 173 492 150C492 127 489 104 482 83Z"),
    "boot": ("panel", "M486 83C493 104 496 127 496 150C496 173 493 196 486 217C512 226 536 232 560 236C570 210 574 180 574 150C574 120 570 90 560 64C536 68 512 74 486 83Z"),
    "rear_bumper": ("panel", "M594 55C612 80 620 112 620 150C620 188 612 220 594 245C600 234 604 223 606 209L582 204C577 187 578 168 578 150C578 132 577 113 582 96L606 91C604 77 600 66 594 55Z"),
}
BODY = "M58 36C90 22 130 20 180 20L450 20C520 20 570 26 592 46C614 70 622 108 622 150C622 192 614 230 592 254C570 274 520 280 450 280L180 280C130 280 90 278 58 264C30 238 18 196 18 150C18 104 30 62 58 36Z"
SIDE_WINDOWS = "M213 75C250 69 286 65 322 63.500L322 87C302 87.500 284 88.500 266 90C248 84 231 79 213 75ZM325 63.500C362 63 400 64.500 436 70L434 91C400 88 362 86.500 325 87Z"

# First match wins, so the more exact names come first.
NAMES = [
    (r"head\s*(?:lamp|light)", "headlamp"), (r"tail\s*(?:lamp|light)", "taillamp"), (r"mirror|orvm", "mirror"),
    (r"dic?k(?:e)?y|boot|tail\s*gate|trunk", "boot"), (r"tyres?|tires?|wheel|rim|alloy", "tyre"),
    (r"side\s*step|foot\s*board|running\s*board", "step"), (r"quarter", "quarter"), (r"fender", "fender"),
    (r"bumper", "bumper"), (r"bonnet|hood", "bonnet"), (r"grill|grille", "grille"), (r"doors?", "door"),
    (r"wind\s*(?:shield|screen)|(?:front|rear|back)\s+glass", "windshield"), (r"roof", "roof"), (r"^lights?$", "headlamp"),
]


def regions(part):
    """The places on the drawing that a name on a garage bill refers to."""
    has = lambda pattern: re.search(rf"\b(?:{pattern})\b", part, re.I) is not None
    place = next((region for pattern, region in NAMES if has(pattern)), None)
    if place is None:
        return set()
    rear = has("rear|back")
    if place == "windshield":
        place = "rear_glass" if rear else place
    elif place == "fender":
        place = "quarter" if rear else place
    elif place in ("bumper", "door", "tyre"):
        place = f"{'rear' if rear else 'front'}_{place}"
    if place in SINGLE:
        return {place}
    left, right = has("lh|lhs|left"), has("rh|rhs|right")
    return {f"{place}_{side}" for side, named in (("lh", left), ("rh", right)) if named or not (left or right)}


@cache
def _texture(name):
    data = base64.b64encode((Path(__file__).parent / "static" / f"{name}.jpg").read_bytes()).decode()
    size = 64 if name == "rubber" else 150
    return (f'<pattern id="{name}" width="{size}" height="{size}" patternUnits="userSpaceOnUse">'
            f'<image href="data:image/jpeg;base64,{data}" width="{size}" height="{size}"/></pattern>')


def _place(path, turned, mirrored=False):
    """Turns the car round or draws a part on its other side. An SVG transform would do, but browsers light such shapes black."""
    def point(m):
        x, y = float(m[1]), float(m[2])
        return f"{640 - x if turned else x:g} {300 - y if turned != mirrored else y:g}"
    return re.sub(r"([\d.]+) ([\d.]+)", point, path)


def _box(path):
    numbers = [float(n) for n in re.findall(r"[\d.]+", path)]
    xs, ys = numbers[::2], numbers[1::2]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def _part(region, material, path, share):
    lit = 'filter="url(#pressed)"'
    if share is None:
        return f'<path d="{path}" fill="url(#{material})" {lit}/>'
    x, y, w, h = _box(path)
    # the insurer's share starts at the left of the part, or at its top when the part is tall and thin
    yours = (x, y + h * share, w, h) if h > w * 2 else (x + w * share, y, w, h)
    rect = "".join(f' {k}="{v:.1f}"' for k, v in zip(("x", "y", "width", "height"), yours))
    return (f'<g data-region="{region}" data-insurer="{share * 100:.1f}"><clipPath id="c-{region}"><rect{rect}/></clipPath>'
            f'<g {lit}><path d="{path}" fill="url(#blue)"/><path d="{path}" fill="url(#amber)" clip-path="url(#c-{region})"/></g></g>')


def _cost_shares(results):
    """The insurer's share of each damaged place, and whether the car is turned so that the damaged end faces into the page."""
    paid = {}
    for line in results:
        for region in regions(line.part):
            insurer, total = paid.get(region, (0, 0))
            paid[region] = insurer + line.insurer_pays, total + line.total
    share = {region: float(insurer / total) for region, (insurer, total) in paid.items() if total}

    def cost_at(end):
        return sum(paid[r][1] for r in share if r.startswith(end))

    return share, cost_at(("rear", "tail", "quarter", "boot")) > cost_at(("front", "head", "fender", "bonnet", "wind", "grille"))


def _defs():
    """The textures, and the lighting that makes the shapes look pressed from metal."""
    return f'''<defs>
{"".join(map(_texture, ("panel", "blue", "amber", "glass", "rubber")))}
<filter id="pressed" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur in="SourceAlpha" stdDeviation="2.600" result="h"/>
<feDiffuseLighting in="h" surfaceScale="3.200" diffuseConstant="1.180" lighting-color="#fff" result="l"><feDistantLight azimuth="225" elevation="58"/></feDiffuseLighting>
<feBlend in="SourceGraphic" in2="l" mode="multiply" result="b"/><feComposite in="b" in2="SourceAlpha" operator="in"/></filter>
<filter id="body" x="-8%" y="-12%" width="116%" height="130%"><feGaussianBlur in="SourceAlpha" stdDeviation="15" result="h"/>
<feDiffuseLighting in="h" surfaceScale="17" diffuseConstant="1.120" lighting-color="#fff" result="l"><feDistantLight azimuth="225" elevation="64"/></feDiffuseLighting>
<feBlend in="SourceGraphic" in2="l" mode="multiply" result="b"/><feComposite in="b" in2="SourceAlpha" operator="in" result="c"/>
<feDropShadow in="c" dx="7" dy="13" stdDeviation="10" flood-color="#0b1730" flood-opacity=".5"/></filter></defs>'''


def draw(results):
    share, turned = _cost_shares(results)
    parts = []
    for side, mirrored in (("rh", False), ("lh", True)):
        parts += [_part(f"{name}_{side}", material, _place(path, turned, mirrored), share.get(f"{name}_{side}"))
                  for name, (material, path) in SIDED.items() if name != "step" or f"step_{side}" in share]
        parts.append(_part("", "glass", _place(SIDE_WINDOWS, turned, mirrored), None))
    parts += [_part(name, material, _place(path, turned), share.get(name)) for name, (material, path) in SINGLE.items()]
    # no crease lines over a painted bonnet
    creases = "" if "bonnet" in share else _place("M64 122C108 110 150 104 190 106M64 178C108 190 150 196 190 194", turned)
    wipers = _place("M203 118C214 132 218 148 216 168M205 172C216 184 222 196 224 208", turned)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -14 664 344" width="1328" height="688">{_defs()}
<g filter="url(#body)"><path d="{_place(BODY, turned)}" fill="url(#rubber)"/>{"".join(parts)}
<path d="{creases}" fill="none" stroke="#12305e" stroke-opacity=".22" stroke-width="1.200"/>
<path d="{wipers}" fill="none" stroke="#0b1424" stroke-width="2.200" stroke-linecap="round"/></g></svg>'''
