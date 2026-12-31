"""One function per step. Each returns (what to announce, the fields with problems) for page.js."""
import streamlit as st

import session
import view
from estimate import MAX_LINES, find_flags, match_photo, materials, read_bill
from photo import PARTS, SCORE
from strings import MATERIALS, PART_NAMES
from texts import cite, pick, problem, rupees, t, verdict

state = st.session_state
CODE = "https://github.com/Johaan-Liju/hackmas"
MAX_YEARS = 40
LINE_WIDTHS = (2, 1.5, 1, 1, 1, 1.2)  # part and material are wider than the amounts
AMOUNTS = {"part_cost": "part_cost", "labour": "labour_cost", "paint": "paint_cost", "paint_material": "paint_material"}
CASE_LABELS = {**dict(zip(session.SAMPLES, ("case_front", "case_scrape", "case_suv"))), session.OWN: "case_own"}
POLICY_LABELS = {"age": "age", "cc": "cc", "premium": "premium", "ncb": "ncb", "deductible": "deductible_field",
                 "zero_dep": "zero_dep", "ncb_protected": "ncb_protected"}
UPLOADS = {"photo": "photo_{sample}", "csv": "csv_{version}", "policy": "policy_{sample}"}


def _button(key, label, on_click, lang, *args, primary=False):
    st.button(t(label, lang), key=key, type="primary" if primary else "secondary", on_click=on_click, args=args)


def _upload_problem(kind, lang):
    """[(field, message as HTML)] for a rejected upload, or []."""
    error = state.get(f"{kind}_error")
    if not error:
        return []
    return [(UPLOADS[kind].format(**state), view.mark(problem(error, lang), [], lang))]


# A message keeps its place while it is empty. A piece that came and went would move everything below it,
# and Streamlit would draw those widgets again, losing the keyboard focus.
def _summary(problems, lang):
    place = st.empty()
    if problems:
        place.html(view.errors(problems, lang))


def _under(field, problems):
    """The message right under a field that has a problem."""
    place = st.empty()
    message = dict(problems).get(field)
    if message:
        place.html(view.field_error(field, message))


def _addons(lang):
    with st.container(key="addons", horizontal=True, gap="medium"):
        st.toggle(t("zero_dep", lang), key="zero_dep")
        st.toggle(t("ncb_protected", lang), key="ncb_protected")


# ---- step 1: nothing is worked out until the user confirms the parts

def photo_step(lang):
    hero = st.container(key="hero")
    text, picture = hero.container(key="hero_text"), hero.container(key="hero_car")
    check = hero.container(key="hero_check") if state.photo else text
    title = "photo_blank" if not state.photo else "photo_ask" if state.found else "photo_none"
    problems = _upload_problem("photo", lang)
    with text:
        st.segmented_control(t("start_from", lang), list(CASE_LABELS), key="case", required=True, on_change=session.load_case,
                             format_func=lambda case: t(CASE_LABELS[case], lang), label_visibility="collapsed")
        st.html(view.headline(t(title, lang), t(f"{title}_sub", lang), lang))
        _summary(problems, lang)
    with check:
        _photo_check(problems, lang)
    picture.html(view.photo(state.photo, state.found, state.marked, lang) if state.photo else view.car([], lang))
    return t(title, lang), problems


def _photo_check(problems, lang):
    if state.photo:
        st.pills(t("damaged_parts", lang), list(PARTS), selection_mode="multi", key="marked",
                 format_func=lambda part: pick(PART_NAMES[part], lang), label_visibility="collapsed")
        _button("work_out", "work_out", session.work_out, lang, primary=True)
    field = UPLOADS["photo"].format(**state)
    st.file_uploader(t("own_photo", lang), type=["jpg", "jpeg", "png", "webp"], key=field, on_change=session.load_photo,
                     help=t("own_photo_help", lang))
    _under(field, problems)
    if not state.photo:
        _button("no_photo", "no_photo", session.work_out, lang)
    st.html(view.note(t("photo_note", lang, **SCORE)))
    if state.case in session.SAMPLES:
        st.html(view.credit(*session.SAMPLES[state.case][2], lang))
    st.html(f'<p class="cc-note">{view.link(t("source_code", lang), CODE, lang)}</p>')


# ---- step 2: the bill and the policy

def details_step(lang):
    rules, _ = session.current_rules()
    problems = _upload_problem("csv", lang) + _upload_problem("policy", lang) + (_bill_problems(rules, lang) if state.tried else [])
    with st.container(key="work"):
        st.html(view.headline(t("details_title", lang), t("details_sub", lang), lang))
        _summary(problems, lang)
        with st.container(key="bill_sheet"):
            _bill(rules, problems, lang)
        with st.container(key="policy_sheet"):
            _policy(problems, lang)
        _button("show_answer", "show_answer", session.show_answer, lang, primary=True)
        st.html(view.words(lang))
    say = t("policy_read" if state.policy_found else "policy_nothing", lang) if "policy_found" in state else ""
    return say, problems


def _bill_problems(rules, lang):
    rows = session.rows()
    names = [row["part"].strip() for row in rows]
    return [(p.field, view.mark(problem(p.error, lang), names, lang)) for p in read_bill(rows, rules, session.line_name)[1]]


def _bill(rules, problems, lang):
    st.html(f'<h2 id="bill-head">{t("bill_head", lang)}</h2><p class="cc-note">{t("bill_note", lang)}</p>')
    for number, row in enumerate(state.ids, start=1):
        _line(number, row, rules, problems, lang)
    st.button(t("add_line", lang), key="add_line", on_click=session.add_line, disabled=len(state.ids) >= MAX_LINES)
    field = UPLOADS["csv"].format(**state)
    st.file_uploader(t("csv_label", lang), type="csv", key=field, on_change=session.load_csv, help=t("csv_help", lang))
    _under(field, problems)


def _line(number, row, rules, problems, lang):
    with st.container(key=f"line_{row}"):
        with st.container(key=f"head_{row}", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.html(f"<h3>{t('line_no', lang, n=number)}</h3>")
            st.button(t("remove_line", lang, n=number), key=f"remove_{row}", type="tertiary", on_click=session.remove_line, args=(row,))
        part, material, *amounts = st.columns(LINE_WIDTHS)
        with part:
            st.text_input(t("part", lang), key=f"part_{row}")
        with material:
            st.selectbox(t("material", lang), ["", *materials(rules)], key=f"material_{row}",
                         format_func=lambda m: pick(MATERIALS.get(m, (m, m)), lang) if m else t("choose", lang))
            _under(f"material_{row}", problems)
        for column, (name, label) in zip(amounts, AMOUNTS.items()):
            with column:
                st.text_input(t(label, lang), key=f"{name}_{row}")
                _under(f"{name}_{row}", problems)


def _policy(problems, lang):
    st.html(f"<h2>{t('policy_head', lang)}</h2>")
    field = UPLOADS["policy"].format(**state)
    st.file_uploader(t("policy_label", lang), type="pdf", key=field, on_change=session.load_policy, help=t("policy_help", lang))
    _under(field, problems)
    if "policy_found" in state:
        _policy_found(lang)
    _policy_fields(lang)
    _addons(lang)
    with st.expander(t("rates_head", lang)):
        _rates(lang)


def _policy_found(lang):
    found = state.policy_found
    read = "".join(f'<li>{t(label, lang)}: “{view.english(found[name].source, lang)}”</li>'
                   for name, label in POLICY_LABELS.items() if name in found)
    html = f'<p><strong>{t("policy_read", lang)}</strong></p><ul>{read}</ul>' if read else f'<p><strong>{t("policy_nothing", lang)}</strong></p>'
    missing = ", ".join(t(label, lang) for name, label in POLICY_LABELS.items() if name not in found)
    if missing:
        html += f'<p class="cc-callout">{t("policy_missing", lang, names=missing)}</p>'
    st.html(f'<div class="cc-found">{html}</div>')


def _policy_fields(lang):
    years, months, cc = st.container(key="age").columns(3)
    years.number_input(t("age_years", lang), 0, MAX_YEARS, key="years", help=t("age_years_help", lang))
    months.number_input(t("age_months", lang), 0, 11, key="months")
    cc.number_input(t("cc", lang), 1, 10000, key="cc", on_change=session.reset_deductible)
    premium, ncb, deductible = st.columns(3)
    premium.number_input(t("premium", lang), 0, key="premium", step=500, help=t("premium_help", lang))
    ncb.selectbox(t("ncb", lang), session.RULES["ncb"]["slabs"], key="ncb", help=t("ncb_help", lang))
    deductible.number_input(t("deductible_field", lang), 0, key="deductible", step=500, help=t("deductible_help", lang))


def _rates(lang):
    columns = st.columns(2)
    for i, (material, usual) in enumerate(session.usual_rates(state.years * 12 + state.months).items()):
        name = pick(MATERIALS.get(material, (material, material)), lang)
        columns[i % 2].number_input(t("rate", lang, material=name), 0, 100, key=session.rate_key(material, usual))
    left, right = st.columns(2)
    left.number_input(t("rate_paint", lang), 0, 100, key="rate_paint")
    right.number_input(t("paint_share", lang), 0, 100, key="paint_share")
    st.multiselect(t("left_out_label", lang), materials(session.RULES), key="left_out", placeholder=t("choose", lang),
                   format_func=lambda m: pick(MATERIALS.get(m, (m, m)), lang), help=t("left_out_help", lang))


# ---- steps 3 and 4

def _title(answer, lang):
    """The verdict and the line under it, or what is still missing."""
    if not answer.lines:
        return t("empty", lang), t("empty_sub", lang)
    if not answer.priced:
        return t("no_prices", lang), t("no_prices_sub", lang)
    if not state.premium:
        return t("no_premium", lang), t("no_premium_sub", lang)
    return verdict(answer.choice, lang)


def answer_step(lang):
    answer = session.answer()
    title, detail = _title(answer, lang)
    with st.container(key="hero"):
        text, picture = st.container(key="hero_text"), st.container(key="hero_car")
    with text:
        _verdict(answer, title, detail, lang)
    picture.html(view.car(answer.claim.lines, lang))
    with st.container(key="work"):
        if answer.problems:
            st.html(f'<p class="cc-callout">{t("not_counted", lang)}</p>')
            _button("fix_bill", "fix_bill", session.fix_bill, lang)
        if answer.priced:
            _table(answer, lang)
        _onward(answer, lang)
        st.html(view.words(lang))
    said = t("said_totals", lang, insurer=rupees(answer.claim.insurer_pays), you=rupees(answer.claim.you_pay))
    return (f'{said} {t("verdict_line", lang, title=title, detail=detail)}' if answer.priced else title), []


def _verdict(answer, title, detail, lang):
    st.html(view.headline(title, detail, lang))
    if answer.priced:
        st.html(view.plates(answer.claim, lang))
    _addons(lang)
    if answer.priced:
        difference = rupees(abs(answer.claim.you_pay - answer.other.you_pay))
        key = "zero_dep_on" if state.zero_dep else "zero_dep_off"
        st.html(f"<p>{t(key, lang, diff=difference, other=rupees(answer.other.you_pay))}</p>")


def _table(answer, lang):
    with st.container(key="bill_sheet"):
        st.html(f"<h2>{t('table_head', lang)}</h2>")
        st.html(view.table(answer.claim, answer.age, state.zero_dep, state.deductible, answer.rules, lang))
        st.html(view.garage_notes(find_flags(answer.lines, answer.rules) + match_photo(state.marked, answer.lines), lang))


def _onward(answer, lang):
    with st.container(key="onward", horizontal=True):
        if answer.priced:
            _button("to_choice", "to_choice", session.go, lang, "choice", primary=True)
        _button("to_details", "to_details", session.go, lang, "details", primary=not answer.priced)
        _button("to_photo", "to_photo", session.go, lang, "photo")


def choice_step(lang):
    answer = session.answer()
    worth = answer.priced and state.premium
    title, detail = _title(answer, lang)
    # without a premium the line under the heading only asks for it; anything else missing is named first
    sub = detail if answer.priced and not state.premium else t("verdict_line", lang, title=title, detail=detail)
    with st.container(key="choice"):
        st.html(view.headline(t("choice_head", lang), sub, lang))
        if worth:
            st.html(view.choice_chart(answer.choice, lang))
            st.html(view.assumptions(_assumptions(lang), cite("ncb", "ncb", answer.rules, lang), lang))
        else:
            _button("to_details", "to_details", session.go, lang, "details", primary=True)
        _button("to_answer", "to_answer", session.go, lang, "answer")
        st.html(view.words(lang))
    return sub, []


def _assumptions(lang):
    notes = [t("assumption", lang, premium=rupees(state.premium))]
    if state.ncb_protected:
        notes.insert(0, t("protected", lang, ncb=state.ncb))
    return notes


STEPS = dict(zip(session.STEPS, (photo_step, details_step, answer_step, choice_step)))
