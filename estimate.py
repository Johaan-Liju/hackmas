"""Reads a garage estimate and lists things worth asking the garage about."""
import csv
import io
import logging
import math
import re
from dataclasses import dataclass

from calculator import Line, money
from car import regions
from errors import InputError

COLUMNS = ["part", "material", "part_cost", "labour", "paint", "paint_material"]
NUMBERS = COLUMNS[2:5]  # the amounts every bill has; paint material is only there when the bill splits it out
MAX_LINES = 100
MAX_AMOUNT = 1e9  # rupees: far above any repair, and far below what the money maths cannot hold
log = logging.getLogger(__name__)


def materials(rules):
    return ["metal", *rules["depreciation"]]


def read_amount(text):
    """An amount as typed, with or without a rupee sign, commas and spaces. Empty is 0."""
    cleaned = re.sub(r"₹|rs\.?|,|\s", "", text, flags=re.I)
    try:
        value = float(cleaned or 0)
    except ValueError:
        value = math.nan
    if not 0 <= value <= MAX_AMOUNT:  # also false for "nan"
        raise InputError("err_amount", text=text)
    return value


def read_csv(data, rules):
    """The rows of an uploaded bill, as text, ready for the form."""
    try:
        return _csv_rows(data, rules)
    except InputError as error:
        log.warning("CSV rejected: %s (%s)", error.key, type(error.__context__ or error).__name__)
        raise


def _csv_rows(data, rules):
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
        headers = [(h or "").strip().lower().replace(" ", "_") for h in reader.fieldnames or []]
        missing = [c for c in COLUMNS[:-1] if c not in headers]
        if missing:
            raise InputError("err_csv_columns", names=", ".join(missing))
        reader.fieldnames = headers
        rows = []
        for number, row in enumerate(reader, start=2):
            cell = {c: (row.get(c) or "").strip() for c in COLUMNS}
            if not any(cell.values()):
                continue
            if len(rows) == MAX_LINES:
                raise InputError("err_csv_long", limit=MAX_LINES)
            rows.append(_csv_row(cell, number, rules))
        return rows
    except (UnicodeDecodeError, csv.Error):
        raise InputError("err_csv_unreadable") from None


def _csv_row(cell, number, rules):
    cell["material"] = cell["material"].lower()
    try:
        if cell["material"] and cell["material"] not in materials(rules):
            raise _unknown_material(cell["material"], rules)
        for column in COLUMNS[2:]:
            read_amount(cell[column])
    except InputError as error:
        raise InputError("err_csv_row", row=number, problem=error) from None
    return cell


def _unknown_material(material, rules):
    return InputError("err_material", material=material, names=", ".join(materials(rules)))


@dataclass(frozen=True)
class Problem:
    field: str  # the form field, as column_id
    error: InputError


def read_bill(rows, rules, line_name):
    """The lines that can be counted, and everything that is wrong with the rest. Empty rows are skipped but keep their number."""
    lines, problems = [], []
    for number, row in enumerate(rows, start=1):
        if not any(row[c].strip() for c in COLUMNS):
            continue
        name = row["part"].strip() or line_name(number)
        line, errors = _read_line(row, name, rules)
        if line:
            lines.append(line)
        problems += [Problem(f"{c}_{row['id']}", errors[c]) for c in COLUMNS if c in errors]
    return lines, problems


def _read_line(row, name, rules):
    """(line, {}) for a good row, or (None, {column: error})."""
    amounts, errors = {}, {}
    for column in COLUMNS[2:]:
        try:
            amounts[column] = read_amount(row[column])
        except InputError as error:
            errors[column] = error
    material = row["material"].strip().lower()
    if material and material not in materials(rules):
        errors["material"] = _unknown_material(material, rules)
    elif not material and amounts.get("part_cost", 1):  # a cost that cannot be read still needs a material
        errors["material"] = InputError("err_no_material", part=name)
    split = amounts.get("paint_material") if row["paint_material"].strip() else None
    if split is not None and "paint" in amounts and money(split) > money(amounts["paint"]):
        errors["paint_material"] = InputError("err_paint_split", part=name)
    if errors:
        return None, errors
    return Line(name, material, *(amounts[c] for c in NUMBERS), split), errors


@dataclass(frozen=True)
class Flag:
    kind: str  # duplicate, consumable, not_accident, odd_paint, not_marked or not_billed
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


# What the photo model calls each place on the drawing. Places it was not trained on, such as tyres, are left out.
PHOTO_NAMES = {"bonnet": "Bonnet", "front_bumper": "Bumper", "rear_bumper": "Bumper", "boot": "Boot", "front_door": "Door", "rear_door": "Door",
               "fender": "Fender", "quarter": "Fender", "headlamp": "Light", "taillamp": "Light", "windshield": "Windshield", "rear_glass": "Windshield"}


def match_photo(marked, lines):
    """Parts that are only on the bill, or only among those the user marked in the photo."""
    if not marked:
        return []
    billed = {line.part: {PHOTO_NAMES.get(re.sub("_[lr]h$", "", place)) for place in regions(line.part)} - {None} for line in lines}
    only_billed = tuple(part for part, names in billed.items() if names and not names & set(marked))
    only_marked = tuple(part for part in marked if not any(part in names for names in billed.values()))
    return [Flag(kind, parts) for kind, parts in (("not_marked", only_billed), ("not_billed", only_marked)) if parts]
