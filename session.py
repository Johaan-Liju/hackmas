"""What the page remembers between runs, and what its buttons and uploads change. Nothing is drawn here."""
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

import streamlit as st

from calculator import Choice, Claim, assess, claim_or_pay, default_deductible, load_rules, metal_rate
from errors import InputError
from estimate import COLUMNS, MAX_LINES, NUMBERS, Problem, read_bill, read_csv
from photo import PARTS, find_damage, shrink
from policy import find_values, read_pdf
from texts import t

RULES = load_rules()
FILES = Path(__file__).parent / "samples"
COMMONS = "https://commons.wikimedia.org/wiki/File:"
SAMPLES = {  # real photos with made-up bills: file name, car and policy, photo credit (author, page, licence)
    "Front crash": ("1_front_crash", dict(years=2, months=6, cc=1197, premium=9000, ncb=25),
                    ("Ryanandlenny", f"{COMMONS}Altima-Accident.jpg", "CC BY 3.0")),
    "Small scrape": ("2_small_scrape", dict(years=1, months=2, cc=1197, premium=12000, ncb=50),
                     ("Mic from Reading", f"{COMMONS}Howth,_Co._Dublin_-_Ireland_%285898219627%29.jpg", "CC BY 2.0")),
    "Older SUV": ("3_old_suv", dict(years=6, months=0, cc=2179, premium=14000, ncb=20),
                  ("Cookaa", f"{COMMONS}Unfall_im_Cape-Arid-Nationalpark,_Australien_-_20030227.jpg", "CC BY-SA 3.0")),
}
OWN = "Your own car"
BLANK_CAR = dict(years=0, months=0, cc=1200, premium=0, ncb=0)
STEPS = ("photo", "details", "answer", "choice")
LANGUAGES = {"English": "en", "മലയാളം": "ml"}
# Streamlit forgets a widget's value on a run that does not draw it, and each step draws only its own.
KEPT = ("case", "lang", "marked", "zero_dep", "ncb_protected", "years", "months", "cc", "premium", "ncb", "deductible",
        "paint_share", "left_out")
state = st.session_state


def start():
    """Runs first on every run: fills a new session, and holds on to values whose widgets are on another step."""
    if "ids" not in state:
        state.update(case=next(iter(SAMPLES)), lang=next(iter(LANGUAGES)), ids=[], next_id=0, visit=0, tried=False)
        load_case()
    fields = [f"{column}_{row}" for row in state.ids for column in COLUMNS]
    for key in [*KEPT, *fields, *(k for k in state if str(k).startswith("rate_"))]:
        if key in state:
            state[key] = state[key]


def language():
    return LANGUAGES[state.lang]


def current_step():
    step = st.query_params.get("step")
    return step if step in STEPS else STEPS[0]


def focus(target):
    """Asks page.js to move focus: "h1", "errors", a field key or the id of a heading."""
    state.focus = target


def arrive(step):
    """(visit, target). The visit number goes up when the step changes or focus must move, so page.js moves it once."""
    changed = state.get("last_step", step) != step
    if changed or "focus" in state:
        state.visit += 1
        state.target = state.pop("focus", "h1")
    state.last_step = step
    return state.visit, state.get("target", "h1")


def go(step):
    st.query_params["step"] = step
    for leftover in ("photo_error", "csv_error", "policy_error"):
        state.pop(leftover, None)
    focus("h1")


# ---- the bill: state.ids lists the lines, and each cell is the widget key column_id

def rows():
    return [{"id": row, **{column: state[f"{column}_{row}"] for column in COLUMNS}} for row in state.ids]


def set_rows(new):
    for row in state.ids:
        for column in COLUMNS:
            state.pop(f"{column}_{row}", None)
    state.ids = []
    state.tried = False
    state.version = state.get("version", 0) + 1  # a new key empties the CSV uploader
    for row in new:
        _append(row)


def _append(values):
    row = state.next_id
    state.next_id += 1
    state.ids.append(row)
    for column in COLUMNS:
        state[f"{column}_{row}"] = values.get(column, "")
    return row


def add_line():
    if len(state.ids) < MAX_LINES:
        focus(f"part_{_append({})}")


def remove_line(row):
    state.ids.remove(row)
    for column in COLUMNS:
        state.pop(f"{column}_{row}", None)
    focus("bill-head")


def line_name(number):
    return t("line_no", language(), n=number)


# ---- the case and the uploads

@lru_cache(maxsize=len(SAMPLES))
def _sample_photo(name):
    data = (FILES / f"{name}.jpg").read_bytes()
    return data, find_damage(data)


def load_case():
    name, values, _ = SAMPLES.get(state.case, (None, BLANK_CAR, None))
    set_rows(read_csv((FILES / f"{name}.csv").read_bytes(), RULES) if name else [])
    state.update(values, deductible=default_deductible(values["cc"], RULES), zero_dep=False, ncb_protected=False)
    state.sample = state.get("sample", 0) + 1  # a new key empties the photo and policy uploaders
    for leftover in ("csv_error", "photo_error", "policy_found", "policy_error"):
        state.pop(leftover, None)
    use_photo(*(_sample_photo(name) if name else (None, {})))


def use_photo(data, found):
    state.photo, state.found, state.marked = data, found, list(found)


def _rejected(kind, error):
    state[f"{kind}_error"] = error
    focus("errors")


def load_photo():
    file = state[f"photo_{state.sample}"]
    state.pop("photo_error", None)
    if not file:
        return
    try:
        data = shrink(file.getvalue())
    except InputError as error:
        _rejected("photo", error)
        return
    if state.case != OWN:
        state.case = OWN
        load_case()
    use_photo(data, find_damage(data))


def load_csv():
    file = state[f"csv_{state.version}"]
    state.pop("csv_error", None)
    if not file:
        return
    try:
        new = read_csv(file.getvalue(), RULES)
    except InputError as error:
        _rejected("csv", error)
        return
    set_rows(new)
    if state.case != OWN:
        use_photo(None, {})  # the sample's photo does not show this car
        state.case = OWN


def load_policy():
    file = state[f"policy_{state.sample}"]
    state.pop("policy_found", None)
    state.pop("policy_error", None)
    if not file:
        return
    try:
        found = find_values(read_pdf(file.getvalue()), RULES, date.today())
    except InputError as error:
        _rejected("policy", error)
        return
    values = {name: item.value for name, item in found.items()}
    if "age" in values:
        state.years, state.months = divmod(values.pop("age"), 12)
    if "cc" in values and "deductible" not in values:
        values["deductible"] = default_deductible(values["cc"], RULES)
    state.update(values)
    state.policy_found = found


def reset_deductible():
    state.deductible = default_deductible(state.cc, RULES)


# ---- moving on

def work_out():
    """Leaves the photo step. A bill with no prices yet is filled with the parts the user marked."""
    if any(row[column].strip(" 0") for row in rows() for column in NUMBERS):
        go("answer")
        return
    set_rows([{"part": part, "material": PARTS[part]} for part in PARTS if part in state.marked])
    go("details")


def show_answer():
    if read_bill(rows(), current_rules()[0], line_name)[1]:
        state.tried = True
        focus("errors")
    else:
        go("answer")


def fix_bill():
    go("details")
    state.tried = True
    focus("errors")


# ---- the answer

def usual_rates(age):
    return {"metal": metal_rate(age, RULES), **RULES["depreciation"]}


def rate_key(material, usual):
    # the metal key includes the rate, so a new car age brings its own default
    return f"rate_metal_{usual}" if material == "metal" else f"rate_{material}"


def current_rules():
    """(rules with the user's own rates, car age in months)."""
    age = state.years * 12 + state.months
    usual = usual_rates(age)
    rates = {material: state.setdefault(rate_key(material, rate), rate) for material, rate in usual.items()}
    paint = {"depreciation": state.setdefault("rate_paint", RULES["paint"]["depreciation"]),
             "material_share": state.setdefault("paint_share", RULES["paint"]["material_share"])}
    left_out = state.setdefault("left_out", list(RULES["zero_dep"]["not_covered"]))
    used = {**rates, **paint, "deductible": state.deductible}
    usual = {**usual, **RULES["paint"], "deductible": default_deductible(state.cc, RULES)}
    rules = {**RULES, "changed": {name for name in used if used[name] != usual[name]},
             "depreciation": {k: v for k, v in rates.items() if k != "metal"},
             "metal_by_age": {"bands": [], "older": rates["metal"]},
             "paint": paint,
             "zero_dep": {"not_covered": left_out}}
    return rules, age


@dataclass(frozen=True)
class Answer:
    rules: dict
    age: int
    lines: list
    problems: list[Problem]
    claim: Claim
    other: Claim  # the same bill with zero dep switched the other way
    choice: Choice

    @property
    def priced(self):
        return any(line.part_cost or line.labour or line.paint for line in self.lines)


def answer():
    rules, age = current_rules()
    lines, problems = read_bill(rows(), rules, line_name)
    claim = assess(lines, age, state.zero_dep, state.deductible, rules)
    other = assess(lines, age, not state.zero_dep, state.deductible, rules)
    choice = claim_or_pay(claim.insurer_pays, state.ncb, state.premium, state.ncb_protected, rules)
    return Answer(rules, age, lines, problems, claim, other, choice)
