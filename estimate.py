"""Reads a garage estimate and lists things worth asking the garage about."""
import csv
import io
import math
import re
from dataclasses import dataclass

from calculator import Line

NUMBERS = ["part_cost", "labour", "paint"]
COLUMNS = ["part", "material", *NUMBERS, "paint_material"]


def materials(rules):
    return ["metal", *rules["depreciation"]]


def _amount(text, row):
    cleaned = re.sub(r"₹|rs\.?|,|\s", "", text, flags=re.I)
    try:
        value = float(cleaned or 0)
    except ValueError:
        value = math.nan
    if not (math.isfinite(value) and value >= 0):
        raise ValueError(f"Row {row}: '{text}' is not a valid amount.")
    return value


def read_csv(data, rules):
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
        headers = [(h or "").strip().lower().replace(" ", "_") for h in reader.fieldnames or []]
        reader.fieldnames = headers
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error):
        raise ValueError("This file could not be read. Save it as CSV UTF-8 and upload it again.") from None
    missing = [c for c in COLUMNS[:-1] if c not in headers]
    if missing:
        raise ValueError(f"The CSV needs these columns: {', '.join(missing)}.")

    lines = []
    for number, row in enumerate(rows, start=2):
        cell = {c: (row.get(c) or "").strip() for c in COLUMNS}
        if not any(cell.values()):
            continue
        material = cell["material"].lower()
        if material and material not in materials(rules):
            raise ValueError(f"Row {number}: '{material}' is not a known material. Use {', '.join(materials(rules))}.")
        split = _amount(cell["paint_material"], number) if cell["paint_material"] else None
        lines.append(Line(cell["part"], material, *(_amount(cell[c], number) for c in NUMBERS), split))
    return lines


@dataclass(frozen=True)
class Flag:
    kind: str  # duplicate, consumable, not_accident or odd_paint
    parts: tuple[str, ...]


def _has_word(text, words):
    return re.search(rf"\b(?:{'|'.join(map(re.escape, words))})\b", text, re.I) is not None


def find_flags(lines, rules):
    checks, same = rules["checks"], {}
    for line in lines:
        same.setdefault(tuple(sorted(re.findall(r"\w+", line.part.lower()))), []).append(line.part)
    flags = [Flag("duplicate", tuple(parts)) for words, parts in same.items() if words and len(parts) > 1]
    for line in lines:
        if _has_word(line.part, checks["consumables"]):
            flags.append(Flag("consumable", (line.part,)))
        if _has_word(line.part, checks["not_accident"]):
            flags.append(Flag("not_accident", (line.part,)))
        if line.paint and line.material in checks["unpainted_materials"]:
            flags.append(Flag("odd_paint", (line.part,)))
    return flags
