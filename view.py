"""Builds the parts of the page that Streamlit has no widget for. Text from files is always escaped."""
import base64
import io
import re
from functools import cache, lru_cache
from html import escape
from pathlib import Path

from PIL import Image

from car import draw, regions
from strings import MATERIALS, PART_NAMES, WORDS
from texts import cite, explain_flag, explain_line, pick, rupees, t

LONG_TITLE = 16  # characters: a longer verdict gets a smaller size


@cache
def asset(name):
    """A file beside this one, read once while the app runs."""
    return Path(__file__).with_name(name).read_text(encoding="utf-8")


def mark(text, names, lang):
    """Escaped text, with names that stay in English on a Malayalam page marked as English."""
    found = sorted({escape(name) for name in names if name and name.isascii()}, key=len, reverse=True)
    if lang != "ml" or not found:
        return escape(text)
    return re.sub("|".join(map(re.escape, found)), lambda m: f'<span lang="en">{m[0]}</span>', escape(text))


def english(text, lang):
    return mark(text, [text], lang)


def link(label, url, lang):
    """A link that opens a new tab, and says so to a screen reader. The label is HTML."""
    return f'<a href="{escape(url)}" target="_blank">{label}<span class="cc-vh"> ({escape(t("new_tab", lang))})</span></a>'


def header(lang):
    return f'<a class="cc-skip" href="#main">{escape(t("skip", lang))}</a><p class="cc-logo" lang="en">ClaimCheck</p>'


def headline(title, detail, lang):
    size = " long" if len(title) > LONG_TITLE else ""
    return f'<h1 class="cc-verdict{size}" lang="{lang}">{escape(title)}</h1><p class="cc-sub">{escape(detail)}</p>'


def car(results, lang):
    svg = base64.b64encode(draw(results).encode()).decode()
    parts = "; ".join(f"{r.part}: {t('insurer_pays', lang)} {rupees(r.insurer_pays)}, {t('you_pay', lang)} {rupees(r.you_pay)}"
                      for r in results if r.total and regions(r.part))
    alt = t("car_alt", lang, parts=parts) if parts else t("car_alt_none", lang)
    return f'<img class="cc-car" src="data:image/svg+xml;base64,{svg}" alt="{escape(alt)}">'


@lru_cache(maxsize=4)
def _encoded(data):
    return Image.open(io.BytesIO(data)).size, base64.b64encode(data).decode()


def photo(data, found, marked, lang):
    (w, h), encoded = _encoded(data)
    boxes = ""
    for part, (x, y, box_w, box_h) in found.items():
        if part in marked:
            # the name goes inside a big box, or beside a small one so that it does not cover the damage
            place = "inside" if box_w > .35 and box_h > .25 else "above" if y > .12 else "below"
            # two boxes often start at the same corner, so every other name goes to the opposite one
            side = " other" if boxes.count("cc-mark") % 2 or x > .7 else ""
            boxes += (f'<span class="cc-mark {place}{side}" style="left:{x:.1%};top:{y:.1%};width:{box_w:.1%};height:{box_h:.1%}">'
                      f'<b>{escape(pick(PART_NAMES[part], lang))}</b></span>')
    names = ", ".join(pick(PART_NAMES[part], lang) for part in marked)
    alt = t("photo_alt", lang, parts=names) if marked else t("photo_alt_none", lang)
    return (f'<figure class="cc-photo" style="aspect-ratio:{w}/{h};--shape:{w / h:.3f}">'
            f'<img src="data:image/jpeg;base64,{encoded}" alt="{escape(alt)}">{boxes}</figure>')


def credit(author, url, licence, lang):
    who = f'{link(english(author, lang), url, lang)}, <span lang="en">{escape(licence)}</span>'
    return f'<p class="cc-note">{escape(t("photo_credit", lang, credit="{}")).replace("{}", who)}</p>'


def note(text):
    return f'<p class="cc-note">{escape(text)}</p>'


def plates(claim, lang):
    def plate(kind, label, amount):
        return f'<div class="cc-plate {kind}" style="flex-grow:{max(float(amount), 1):.0f}"><span>{label}</span><b>{rupees(amount)}</b></div>'
    return (f'<div class="cc-plates">{plate("insurer", t("insurer_pays", lang), claim.insurer_pays)}'
            f'{plate("you", t("you_pay", lang), claim.you_pay)}</div>')


def _steps(steps, names, lang):
    def item(text, source):
        label, url = source or ("", None)
        label_html = mark(label, [label.split(": ", 1)[-1]], lang)  # the source's name stays in English
        small = link(label_html, url, lang) if url else label_html
        return f"<li>{mark(text, names, lang)}{f'<small>{small}</small>' if label else ''}</li>"
    return "".join(item(*step) for step in steps)


def _row(name, note_text, amounts, longest, steps, lang, is_open=False):
    insurer, you = amounts
    bars = "".join(f'<i class="{kind}" style="width:{float(amount / longest * 100):.2f}%"></i>'
                   for kind, amount in (("insurer", insurer), ("you", you)) if amount > 0)
    label = english(name, lang)
    return (f'<tr class="cc-item"><th scope="row">{label}{f" <small>{escape(note_text)}</small>" if note_text else ""}'
            f'<span class="cc-bar" aria-hidden="true">{bars}</span></th><td class="num">{rupees(insurer)}</td><td class="num">{rupees(you)}</td></tr>'
            f'<tr class="cc-why"><td colspan="3"><details{" open" if is_open else ""}><summary>{t("why_line", lang)}'
            f'<span class="cc-vh"> {label}</span></summary><ul>{steps}</ul></details></td></tr>')


def table(claim, age_months, zero_dep, deductible, rules, lang):
    longest = max((line.total for line in claim.lines), default=0) or 1
    rows = ""
    for i, line in enumerate(claim.lines):
        material = pick(MATERIALS[line.material], lang) if line.material in MATERIALS else line.material
        steps = _steps(explain_line(line, age_months, zero_dep, rules, lang), [], lang)
        rows += _row(line.part, material, (line.insurer_pays, line.you_pay), longest, steps, lang, i == 0)
    first = (t("deductible", lang, amount=rupees(deductible)), cite("deductible", "deductible", rules, lang))
    rows += _row(t("deductible_label", lang), "", (-claim.deductible, claim.deductible), longest, _steps([first], [], lang), lang)
    heads = "".join(f'<th scope="col">{escape(t(key, lang))}</th>' for key in ("part", "insurer_pays", "you_pay"))
    return (f'<table class="cc-table" lang="{lang}"><caption class="cc-vh">{escape(t("table_head", lang))}</caption><thead><tr>{heads}</tr></thead>'
            f'<tbody>{rows}</tbody><tfoot><tr><th scope="row">{t("total", lang)}</th><td class="num">{rupees(claim.insurer_pays)}</td>'
            f'<td class="num"><mark>{rupees(claim.you_pay)}</mark></td></tr></tfoot></table>')


def garage_notes(flags, lang):
    notes = "".join(f"<li>{mark(explain_flag(flag, lang), flag.parts, lang)}</li>" for flag in flags)
    return f'<h2>{t("flags_head", lang)}</h2>' + (f'<ul class="cc-notes">{notes}</ul>' if notes else f'<p>{t("no_flags", lang)}</p>')


def choice_bars(choice, lang):
    biggest = max(choice.payout, choice.ncb_lost) or 1

    def bar(kind, label, amount):
        return (f'<div class="cc-weigh"><span>{label}</span><b>{rupees(amount)}</b>'
                f'<i class="{kind}" style="width:{max(float(amount / biggest * 100), .5):.1f}%"></i></div>')
    return (bar("insurer", t("get_now", lang), choice.payout)
            + bar("you", t("give_up", lang, years=len(choice.years)), choice.ncb_lost))


def choice_chart(choice, lang):
    top = max(max(y.no_claim, y.claim) for y in choice.years) or 1
    columns = ""
    for n, y in enumerate(choice.years, start=1):
        gone = f'<i class="gone" style="height:{(y.no_claim - y.claim) / top * 100:.0f}%"></i>' if y.no_claim > y.claim else ""
        rate = t("instead" if gone else "same", lang, claim=y.claim, no_claim=y.no_claim)
        columns += (f'<li><div class="stack" aria-hidden="true">{gone}<i class="kept" style="height:{y.claim / top * 100:.0f}%"></i></div>'
                    f'<small>{t("renewal", lang, n=n)}</small><b>{t("lose_amount", lang, amount=rupees(y.lost))}</b><span>{rate}</span></li>')
    return (f'{choice_bars(choice, lang)}<h2>{t("ncb_head", lang)}</h2><p class="cc-key"><span><i class="kept"></i>{t("kept", lang)}</span>'
            f'<span><i class="gone"></i>{t("lost", lang)}</span></p><ol class="cc-years">{columns}</ol>')


def assumptions(notes, source, lang):
    label, url = source
    label_html = mark(label, [label.split(": ", 1)[-1]], lang)
    return f'<p class="cc-note">{escape(" ".join(notes))} {link(label_html, url, lang) if url else label_html}</p>'


def words(lang):
    terms = "".join(f"<dt>{escape(pick(word, lang))}</dt><dd>{escape(pick(meaning, lang))}</dd>" for word, meaning in WORDS)
    return f'<details class="cc-words"><summary>{escape(t("words_head", lang))}</summary><dl>{terms}</dl></details>'


def errors(problems, lang):
    """The summary of what is wrong. problems is a list of (field key, message as HTML); page.js moves focus to the field."""
    items = "".join(f'<li><a href="#" data-field="{escape(field)}">{message}</a></li>' for field, message in problems)
    return f'<div class="cc-errors" id="cc-errors" tabindex="-1"><h2>{escape(t("errors_head", lang))}</h2><ul>{items}</ul></div>'


def field_error(field, message):
    return f'<p class="cc-err" id="err-{escape(field)}">{message}</p>'


def marker(**data):
    """What page.js needs to know about this run. It is the last thing on the page."""
    attributes = " ".join(f'data-{name}="{escape(str(value))}"' for name, value in data.items())
    return f'<div id="cc-page" hidden {attributes}></div>'
