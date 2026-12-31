import os
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from calculator import Line, assess, claim_or_pay, default_deductible, load_rules, metal_rate
from estimate import COLUMNS, find_flags, materials, read_csv
from photo import suggest_parts
from policy import find_values, read_pdf
from texts import MATERIALS, cite, esc, rupees, t, verdict
from view import bill, car, choice_chart, garage_notes, headline, plates

RULES = load_rules()
SAMPLES = {
    "City hatchback": ("1_city_bumper.csv", dict(years=2, months=6, cc=1197, premium=9000, ncb=25)),
    "Small scrape": ("2_small_scrape.csv", dict(years=1, months=2, cc=1197, premium=12000, ncb=50)),
    "Older SUV": ("3_old_suv.csv", dict(years=6, months=0, cc=2179, premium=14000, ncb=20)),
}
OWN = "Your own bill"
BLANK_CAR = dict(years=0, months=0, cc=1200, premium=0, ncb=0)
WHO, EDIT = "Who pays", "Edit the bill"
POLICY_LABELS = {
    "age": "Car age", "cc": "Engine size", "premium": "Own-damage premium", "ncb": "Current NCB",
    "deductible": "Deductible", "zero_dep": "Zero dep", "ncb_protected": "NCB protection",
}
state = st.session_state

def set_table(rows):
    state.table = pd.DataFrame(rows, columns=COLUMNS).astype(
        {"part": "string", "material": "string", **dict.fromkeys(COLUMNS[2:], "float")})
    state.edited = state.table
    state.version = state.get("version", 0) + 1  # a new key makes the table widget start again


def load_case():
    file, values = SAMPLES.get(state.case, (None, BLANK_CAR))
    set_table(map(vars, read_csv((Path(__file__).parent / "samples" / file).read_bytes(), RULES)) if file else [])
    state.update(values, deductible=default_deductible(values["cc"], RULES), zero_dep=False, ncb_protected=False)
    state.view = WHO if file else EDIT
    state.sample = state.get("sample", 0) + 1  # clears the policy upload
    for leftover in ("csv_error", "policy_found", "policy_error"):
        state.pop(leftover, None)


def keep_edits():
    set_table(state.edited)  # the table widget forgets its edits once it is hidden


def load_csv():
    file = state[f"csv_{state.version}"]
    if file:
        try:
            set_table(map(vars, read_csv(file.getvalue(), RULES)))
            state.case, state.view = OWN, WHO
            state.pop("csv_error", None)
        except ValueError as error:
            state.csv_error = str(error)


def load_policy():
    file = state[f"policy_{state.sample}"]
    state.pop("policy_found", None)
    state.pop("policy_error", None)
    if not file:
        return
    try:
        found = find_values(read_pdf(file.getvalue()), RULES, date.today())
    except ValueError as error:
        state.policy_error = str(error)
        return
    values = {name: item.value for name, item in found.items()}
    if "age" in values:
        state.years, state.months = divmod(values.pop("age"), 12)
    if "cc" in values and "deductible" not in values:
        values["deductible"] = default_deductible(values["cc"], RULES)
    state.update(values)
    state.policy_found = found


def add_suggestions():
    ticked = [s for i, s in enumerate(state.suggestions) if state.get(f"suggestion_{i}_{s[0]}")]
    set_table(state.edited.to_dict("records") + [{"part": part, "material": material} for part, material in ticked])
    del state.suggestions


def reset_deductible():
    state.deductible = default_deductible(state.cc, RULES)


def table_lines(table):
    """Turns the edited table into lines, skipping empty rows."""
    lines = []
    for number, row in enumerate(table.to_dict("records"), start=1):
        row = {k: None if pd.isna(v) else v for k, v in row.items()}
        if any(row.values()):
            lines.append(Line(row["part"] or f"Line {number}", row["material"] or "",
                              *(row[c] or 0 for c in ("part_cost", "labour", "paint")), row["paint_material"]))
    return lines


st.set_page_config(page_title="ClaimCheck", page_icon=":material/car_crash:", layout="wide")
st.html(Path(__file__).with_name("style.css"))
if "table" not in state:
    state.case, state.lang = "City hatchback", "English"
    load_case()

# The answer sits at the top of the page but depends on the inputs, so the places are laid out first and filled later.
with st.container(key="top", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.html('<p class="cc-logo">ClaimCheck</p>')
    lang = "ml" if st.segmented_control("Explain in", ["English", "മലയാളം"], key="lang", required=True,
                                        label_visibility="collapsed") == "മലയാളം" else "en"
with st.container(key="hero"):
    hero_text = st.container(key="hero_text")
    hero_car = st.container(key="hero_car")
hero_text.segmented_control("Start from", [*SAMPLES, OWN], key="case", required=True, on_change=load_case, label_visibility="collapsed")
with st.container(key="work"):
    left, right = st.columns([7, 5], gap="medium")
bill_sheet, policy_sheet = left.container(key="bill_sheet"), right.container(key="policy_sheet")
choice_place = st.container(key="choice")

# ---- Repair bill
with bill_sheet:
    with st.container(key="bill_head", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.html(f"<h2>{t('bill_head', lang)}</h2>")
        st.segmented_control("Show", [WHO, EDIT], key="view", required=True, on_change=keep_edits, label_visibility="collapsed")
    if state.view == EDIT:
        amount = lambda label, **kw: st.column_config.NumberColumn(label, min_value=0, format="localized", **kw)
        state.edited = st.data_editor(
            state.table, key=f"table_{state.version}", num_rows="dynamic", hide_index=True, placeholder="",
            column_config={
                "part": st.column_config.TextColumn("Part"),
                "material": st.column_config.SelectboxColumn("Material", options=materials(RULES)),
                "part_cost": amount("Part cost ₹"), "labour": amount("Labour ₹"), "paint": amount("Paint ₹"),
                "paint_material": amount("Paint material ₹", help="Only if the bill splits it out. Leave empty otherwise."),
            })
        st.caption("Amounts include GST. Leave paint material empty if the bill does not show it.")
        st.file_uploader("Or upload the estimate as a CSV", type="csv", key=f"csv_{state.version}", on_change=load_csv,
                         help="Columns: part, material, part_cost, labour, paint, and optionally paint_material.")
        if "csv_error" in state:
            st.error(state.csv_error)
        with st.expander("Suggest parts from a photo (experimental)"):
            if not os.environ.get("ANTHROPIC_API_KEY"):
                st.markdown("This needs an Anthropic API key, which is not set. Everything else works without one.")
            else:
                st.markdown("AI guesses which parts are damaged. It can be wrong, and it never sets a price. "
                            "The photo is sent to Anthropic, so cover number plates and faces first.")
                photo = st.file_uploader("Photo of the damage", type=["jpg", "jpeg", "png", "webp"])
                if st.button("Suggest parts", disabled=photo is None):
                    state.pop("suggestions", None)
                    try:
                        with st.spinner("Looking at the photo"):
                            state.suggestions = suggest_parts(photo.getvalue(), RULES)
                    except ValueError as error:
                        st.error(str(error))
                if state.get("suggestions"):
                    st.markdown("Tick only the parts you agree are damaged.")
                    for i, (part, material) in enumerate(state.suggestions):
                        st.checkbox(f"{esc(part)} ({material})", key=f"suggestion_{i}_{part}")
                    st.button("Add ticked parts to the table", on_click=add_suggestions)
                    st.caption("Then type in the prices from your garage.")
                elif "suggestions" in state:
                    st.markdown("No damaged parts were found. Add them to the table yourself.")
    bill_place = st.container()

# ---- Car and policy
with policy_sheet:
    st.html("<h2>Car and policy</h2>")
    st.file_uploader("Fill this in from your policy (PDF)", type="pdf", key=f"policy_{state.sample}", on_change=load_policy,
                     help="Read by this app without AI. It is not saved or passed on.")
    if "policy_error" in state:
        st.error(state.policy_error)
    if "policy_found" in state:
        missing = [label for name, label in POLICY_LABELS.items() if name not in state.policy_found]
        read = [f"- {label}: “{esc(state.policy_found[name].source)}”" for name, label in POLICY_LABELS.items() if name in state.policy_found]
        st.markdown("\n".join(["**Filled in from these lines of your policy. Check each one below.**", *read]) if read
                    else "**No values were recognised in this PDF.**")
        if missing:
            st.warning(f"Not found, so not changed: {', '.join(missing)}. Set these yourself.")
    left, right = st.container(key="age").columns(2)
    left.number_input("Car age, years", 0, 40, key="years", help="On the day of the damage. Count a part month as a full month.")
    right.number_input("and months", 0, 11, key="months")
    left, right = st.columns(2)
    left.number_input("Engine size, cc", 1, 10000, key="cc", on_change=reset_deductible)
    right.number_input("Own-damage premium ₹", 0, key="premium", step=500, help="One year, before the NCB discount.")
    left, right = st.columns(2)
    left.selectbox("Current NCB %", RULES["ncb"]["slabs"], key="ncb")
    right.number_input("Deductible ₹", 0, key="deductible", step=500,
                       help="Filled in from the engine size. Add any voluntary deductible in your policy.")
    age = state.years * 12 + state.months

    with st.expander("Rates used, if your policy differs"):
        usual = {"metal": metal_rate(age, RULES), **RULES["depreciation"]}
        rates, columns = {}, st.columns(2)
        for i, (material, default) in enumerate(usual.items()):
            # the metal key includes the rate, so a new car age brings its own default
            key = f"rate_metal_{default}" if material == "metal" else f"rate_{material}"
            rates[material] = columns[i % 2].number_input(f"{MATERIALS.get(material, (material,))[0]} %", 0, 100, default, key=key)
        left, right = st.columns(2)
        paint_rate = left.number_input("Paint material %", 0, 100, RULES["paint"]["depreciation"], key="rate_paint")
        paint_share = right.number_input("Material share of paint charge %", 0, 100, RULES["paint"]["material_share"], key="paint_share")
        left_out = st.multiselect("Zero dep leaves out", materials(RULES), RULES["zero_dep"]["not_covered"], key="left_out",
                                  help="Some zero-dep add-ons do not cover tyres, tubes and batteries.")
    paint = {"depreciation": paint_rate, "material_share": paint_share}
    used = {**rates, **paint, "deductible": state.deductible}
    usual = {**usual, **RULES["paint"], "deductible": default_deductible(state.cc, RULES)}
    rules = {**RULES, "changed": {name for name in used if used[name] != usual[name]},
             "depreciation": {k: v for k, v in rates.items() if k != "metal"},
             "metal_by_age": {"bands": [], "older": rates["metal"]},
             "paint": paint,
             "zero_dep": {"not_covered": left_out}}

# ---- The answer
lines = []
for line in table_lines(state.edited):
    try:
        assess([line], age, state.zero_dep, 0, rules)
        lines.append(line)
    except ValueError as error:
        bill_place.warning(f"Not counted yet. {esc(str(error))}.")

claim = assess(lines, age, state.zero_dep, state.deductible, rules)
other = assess(lines, age, not state.zero_dep, state.deductible, rules)
choice = claim_or_pay(claim.insurer_pays, state.ncb, state.premium, state.ncb_protected, rules)
if not lines:
    title, detail = t("empty", lang), t("empty_sub", lang)
elif not state.premium:
    title, detail = t("no_premium", lang), t("no_premium_sub", lang)
else:
    title, detail = verdict(choice, lang)

with hero_text:
    st.html(headline(title, detail, lang))
    if lines:
        st.html(plates(claim, lang))
    with st.container(key="addons", horizontal=True, gap="medium"):
        st.toggle("Zero dep", key="zero_dep")
        st.toggle("NCB protection", key="ncb_protected")
    if lines:
        st.markdown(t("zero_dep_on" if state.zero_dep else "zero_dep_off", lang,
                      diff=rupees(abs(claim.you_pay - other.you_pay)), other=rupees(other.you_pay)))
    st.caption(t("disclaimer", lang))
hero_car.html(car(claim.lines, lang))

if lines:
    with bill_place:
        if state.view == WHO:
            st.html(bill(claim, age, state.zero_dep, state.deductible, rules, lang))
        st.html(garage_notes(find_flags(lines, rules), lang))
    if state.premium:
        with choice_place:
            st.html(f"<h2>{t('choice_head', lang)}</h2>{choice_chart(choice, lang)}")
            notes = [t("assumption", lang, premium=rupees(state.premium))]
            if state.ncb_protected:
                notes.insert(0, t("protected", lang, ncb=state.ncb))
            label, url = cite("ncb", "ncb", rules, lang)
            st.caption(f"{' '.join(notes)} [{label}]({url})")
elif state.view == WHO:
    bill_place.markdown(t("empty_sub", lang))
