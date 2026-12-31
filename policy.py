"""Reads a policy schedule PDF with fixed patterns. No AI. The user checks every value."""
import io
import logging
import re
from dataclasses import dataclass
from datetime import date

import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException

from errors import InputError

PAGES = 5  # shortcut: only the schedule at the front is read, raise this if yours comes later
AMOUNT = r"[^\d\n]*([\d,]*\d)(?:\.\d{1,2})?"
NOT_TAKEN = r"\bnot\b|\bno\b(?!\.)|\bn/?a\b|\bexcluded\b|(?<![\d.,])0(?:\.0+)?\s*$"
MAX_CC = 10000  # a bigger engine size is a misread number
MAX_AGE_MONTHS = 480  # the form takes cars up to 40 years old
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Found:
    value: int | bool
    source: str  # the line in the PDF, shown to the user


def read_pdf(data):
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages[:PAGES])
    except Exception as error:  # broad on purpose: a damaged PDF can raise almost anything inside pdfminer
        locked = isinstance(error, PdfminerException) and "Password" in repr(error.args)
        raise _rejected("err_pdf_password" if locked else "err_pdf_unreadable", type(error).__name__) from None
    if not text.strip():
        raise _rejected("err_pdf_scan", "no text")
    return text


def _rejected(key, cause):
    log.warning("PDF rejected: %s (%s)", key, cause)
    return InputError(key)


def _whole(text):
    return int(text.replace(",", ""))


def _age(day, month, year, today):
    try:
        start = date(int(year), int(month), int(day))
    except ValueError:
        return None
    months = (today.year - start.year) * 12 + today.month - start.month + (today.day > start.day)
    return months if start <= today and months <= MAX_AGE_MONTHS else None


def _patterns(rules, today):
    """{name: (pattern, reader)}. A reader turns a match into the value, or None when it cannot be right."""
    def ncb(m):
        return int(m[1]) if int(m[1]) in rules["ncb"]["slabs"] else None

    def cc(m):
        size = int(m[1] or m[2])
        return size if size <= MAX_CC else None

    def taken(m):
        return not re.search(NOT_TAKEN, m.string[m.end():], re.I)

    return {
        "age": (r"(?:date of registration|registration date)\D*(\d{1,2})[/-](\d{1,2})[/-](\d{4})", lambda m: _age(*m.groups(), today)),
        "cc": (r"(?:cubic capacity|engine capacity|\bcc\b)\D{0,20}(\d{3,5})\b|\b(\d{3,5})\s*cc\b", cc),
        "premium": (r"basic\s+(?:own[\s-]*damage|od)\b" + AMOUNT, lambda m: _whole(m[1])),
        "ncb": (r"(?:no claim bonus|\bncb\b)(?!\s*prot)[^%]*?(\d{1,2})\s*%", ncb),
        "compulsory": (r"compulsory\s+(?:deductible|excess)" + AMOUNT, lambda m: _whole(m[1])),
        "voluntary": (r"voluntary\s+(?:deductible|excess)" + AMOUNT, lambda m: _whole(m[1])),
        "zero_dep": (r"(?:zero|nil)\s*dep\w*|depreciation\s+(?:cover|waiver|reimbursement|shield)|bumper\s*to\s*bumper", taken),
        "ncb_protected": (r"(?:ncb|no claim bonus)\s*(?:prot\w*|retention)", taken),
    }


def find_values(text, rules, today):
    patterns, found = _patterns(rules, today), {}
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
