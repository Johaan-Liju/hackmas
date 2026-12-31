"""Reads a policy schedule PDF with fixed patterns. No AI. The user checks every value."""
import io
import re
from dataclasses import dataclass
from datetime import date

import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException

PAGES = 5  # shortcut: only the schedule at the front is read, raise this if yours comes later
AMOUNT = r"[^\d\n]*([\d,]*\d)(?:\.\d{1,2})?"
NOT_TAKEN = r"\bnot\b|\bno\b(?!\.)|\bn/?a\b|\bexcluded\b|(?<![\d.,])0(?:\.0+)?\s*$"


@dataclass(frozen=True)
class Found:
    value: int | bool
    source: str  # the line in the PDF, shown to the user


def read_pdf(data):
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages[:PAGES])
    except PdfminerException as error:
        if "Password" in repr(error.args):
            raise ValueError("This PDF has a password. Save a copy without it and upload that, or type the values below.") from None
        raise ValueError("This PDF could not be read. Type the values below instead.") from None
    if not text.strip():
        raise ValueError("This PDF looks like a scan, so there is no text to read. Type the values below instead.")
    return text


def _whole(text):
    return int(text.replace(",", ""))


def _age(day, month, year, today):
    try:
        start = date(int(year), int(month), int(day))
    except ValueError:
        return None
    months = (today.year - start.year) * 12 + today.month - start.month + (today.day > start.day)
    return months if start <= today and months <= 480 else None


def find_values(text, rules, today):
    def ncb(m):
        return int(m[1]) if int(m[1]) in rules["ncb"]["slabs"] else None

    def cc(m):
        size = int(m[1] or m[2])
        return size if size <= 10000 else None

    def taken(m):
        return not re.search(NOT_TAKEN, m.string[m.end():], re.I)

    patterns = {
        "age": (r"(?:date of registration|registration date)\D*(\d{1,2})[/-](\d{1,2})[/-](\d{4})", lambda m: _age(*m.groups(), today)),
        "cc": (r"(?:cubic capacity|engine capacity|\bcc\b)\D{0,20}(\d{3,5})\b|\b(\d{3,5})\s*cc\b", cc),
        "premium": (r"basic\s+(?:own[\s-]*damage|od)\b" + AMOUNT, lambda m: _whole(m[1])),
        "ncb": (r"(?:no claim bonus|\bncb\b)(?!\s*prot)[^%]*?(\d{1,2})\s*%", ncb),
        "compulsory": (r"compulsory\s+(?:deductible|excess)" + AMOUNT, lambda m: _whole(m[1])),
        "voluntary": (r"voluntary\s+(?:deductible|excess)" + AMOUNT, lambda m: _whole(m[1])),
        "zero_dep": (r"(?:zero|nil)\s*dep\w*|depreciation\s+(?:cover|waiver|reimbursement|shield)|bumper\s*to\s*bumper", taken),
        "ncb_protected": (r"(?:ncb|no claim bonus)\s*(?:prot\w*|retention)", taken),
    }
    found = {}
    for line in text.splitlines():
        for name, (pattern, read) in patterns.items():
            match = name not in found and re.search(pattern, line, re.I)
            value = read(match) if match else None
            if value is not None:
                found[name] = Found(value, line.strip())

    parts = [found.pop(name) for name in ("compulsory", "voluntary") if name in found]
    if parts:
        found["deductible"] = Found(sum(p.value for p in parts), " / ".join(p.source for p in parts))
    return found
