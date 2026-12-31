"""Fills the words in strings.py with figures, in English or Malayalam. Fixed templates, so no AI and no key needed."""
import re

from calculator import money
from errors import InputError
from strings import MATERIALS, PART_NAMES, TEXTS


def pick(pair, lang):
    return pair[lang == "ml"]


def t(key, lang, **values):
    return pick(TEXTS[key], lang).format(**values)


def rupees(amount):
    amount = money(amount)
    whole, paise = f"{abs(amount):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    if head:
        tail = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," + tail
    return ("−" if amount < 0 else "") + "₹" + tail + ("" if paise == "00" else f".{paise}")


def age_text(months, lang):
    def count(n, one, many, ml):
        return [f"{n} {ml if lang == 'ml' else one if n == 1 else many}"] if n else []
    years, rest = divmod(months, 12)
    parts = count(years, "year", "years", "വർഷം") + count(rest, "month", "months", "മാസം")
    return " ".join(parts) or pick(("under 1 month", "ഒരു മാസത്തിൽ താഴെ"), lang)


def cite(kind, figure, rules, lang):
    """The (label, link) for a figure. A figure the user changed is never credited to the source."""
    if figure in rules.get("changed", ()):
        return t("own_figure", lang), None
    name, url = rules["sources"][kind]
    return t("source", lang, name=name), url


def _who_pays(rule_cut, cut, zero_dep, lang):
    if not rule_cut:
        return ""
    return " " + t("covered" if not cut else "left_out" if zero_dep else "yours", lang)


def _part_steps(line, age_months, zero_dep, rules, lang):
    if not line.part_cost:
        return []
    values = dict(rate=line.part_rate, cost=rupees(line.part_cost), cut=rupees(line.part_rule_cut))
    if line.material == "metal":
        rule = t("metal_rule", lang, age=age_text(age_months, lang), **values)
    else:
        rule = t("part_rule", lang, material=pick(MATERIALS.get(line.material, (line.material,) * 2), lang), **values)
    return [(rule + _who_pays(line.part_rule_cut, line.part_cut, zero_dep, lang), cite("parts", line.material, rules, lang))]


def _paint_steps(line, zero_dep, rules, lang):
    if not line.paint:
        return []
    material, paint = rupees(line.paint_material), rupees(line.paint)
    if line.paint_is_split:
        split = t("paint_split", lang, material=material, paint=paint), None
    else:
        split = (t("paint_assumed", lang, share=rules["paint"]["material_share"], material=material, paint=paint),
                 cite("paint", "material_share", rules, lang))
    rule = t("paint_rule", lang, rate=rules["paint"]["depreciation"], material=material, cut=rupees(line.paint_rule_cut))
    return [split, (rule + _who_pays(line.paint_rule_cut, line.paint_cut, zero_dep, lang), cite("paint", "depreciation", rules, lang))]


def explain_line(line, age_months, zero_dep, rules, lang):
    """The steps behind one line of the bill, as (text, source or None)."""
    labour = [(t("labour", lang, labour=rupees(line.labour)), None)] if line.labour else []
    total = t("sum", lang, total=rupees(line.total), part_cut=rupees(line.part_cut),
              paint_cut=rupees(line.paint_cut), insurer=rupees(line.insurer_pays))
    return [*_part_steps(line, age_months, zero_dep, rules, lang), *labour, *_paint_steps(line, zero_dep, rules, lang), (total, None)]


def verdict(choice, lang):
    key = "nothing" if not choice.payout else "claim" if choice.gain > 0 else "pay" if choice.gain < 0 else "even"
    return t(key, lang), t(f"{key}_sub", lang, gain=rupees(abs(choice.gain)), years=len(choice.years))


def explain_flag(flag, lang):
    # only "not_billed" lists parts named by the photo model; every other name is as typed on the bill
    parts = [pick(PART_NAMES[part], lang) for part in flag.parts] if flag.kind == "not_billed" else flag.parts
    return t(flag.kind, lang, parts=", ".join(dict.fromkeys(parts)))


def problem(error, lang):
    """An InputError in the page language, with any problem inside it."""
    return t(error.key, lang, **{name: problem(v, lang) if isinstance(v, InputError) else v for name, v in error.values.items()})
