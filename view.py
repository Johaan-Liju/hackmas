"""Builds the parts of the page that Streamlit has no widget for. Text from files is always escaped."""
import base64
from html import escape

from car import draw, regions
from texts import MATERIALS, cite, explain_flag, explain_line, pick, rupees, t


def headline(title, detail, lang):
    size = " long" if len(title) > 16 else ""
    return f'<h1 class="cc-verdict{size}" lang="{lang}">{escape(title)}</h1><p class="cc-sub">{escape(detail)}</p>'


def car(results, lang):
    svg = base64.b64encode(draw(results).encode()).decode()
    alt = "; ".join(f"{r.part}: {t('insurer_pays', lang)} {rupees(r.insurer_pays)}, {t('you_pay', lang)} {rupees(r.you_pay)}"
                    for r in results if regions(r.part))
    return f'<img class="cc-car" src="data:image/svg+xml;base64,{svg}" alt="{escape(alt)}">'


def plates(claim, lang):
    def plate(kind, label, amount):
        return f'<div class="cc-plate {kind}" style="flex-grow:{max(float(amount), 1):.0f}"><span>{label}</span><b>{rupees(amount)}</b></div>'
    return (f'<div class="cc-plates">{plate("insurer", t("insurer_pays", lang), claim.insurer_pays)}'
            f'{plate("you", t("you_pay", lang), claim.you_pay)}</div>')


def bill(claim, age_months, zero_dep, deductible, rules, lang):
    longest = max((line.total for line in claim.lines), default=0) or 1

    def step(text, source):
        label, url = source or ("", None)
        link = f'<a href="{escape(url)}" target="_blank">{escape(label)}</a>' if url else escape(label)
        return f"<li>{escape(text)}{f'<small>{link}</small>' if label else ''}</li>"

    def row(name, note, insurer, you, steps, is_open=False):
        bars = "".join(f'<i class="{kind}" style="width:{float(amount / longest * 100):.2f}%"></i>'
                       for kind, amount in (("insurer", insurer), ("you", you)) if amount > 0)
        return (f'<details class="cc-line"{" open" if is_open else ""}><summary><span class="name">{escape(name)}<small>{escape(note)}</small></span>'
                f'<span class="cc-bar">{bars}</span><span class="num">{rupees(insurer)}</span><span class="num">{rupees(you)}</span></summary>'
                f'<ul>{"".join(step(*s) for s in steps)}</ul></details>')

    rows = [row(line.part, pick(MATERIALS[line.material], lang) if line.material in MATERIALS else line.material,
                line.insurer_pays, line.you_pay, explain_line(line, age_months, zero_dep, rules, lang), i == 0)
            for i, line in enumerate(claim.lines)]
    rows.append(row(t("deductible_label", lang), "", -claim.deductible, claim.deductible, [(t("deductible", lang, amount=rupees(deductible)), cite("deductible", "deductible", rules, lang))]))
    return (f'<p class="cc-hint">{t("why_head", lang)}</p><div class="cc-bill" lang="{lang}">'
            f'<div class="cc-line cc-top"><span></span><span></span><span class="num">{t("insurer_pays", lang)}</span><span class="num">{t("you_pay", lang)}</span></div>'
            f'{"".join(rows)}<div class="cc-line cc-total"><span class="name">{t("total", lang)}</span><span></span>'
            f'<span class="num">{rupees(claim.insurer_pays)}</span><span class="num"><mark>{rupees(claim.you_pay)}</mark></span></div></div>')


def garage_notes(flags, lang):
    notes = "".join(f"<li>{escape(explain_flag(flag, lang))}</li>" for flag in flags)
    return f'<h3>{t("flags_head", lang)}</h3>' + (f'<ul class="cc-notes">{notes}</ul>' if notes else f'<p>{t("no_flags", lang)}</p>')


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
        columns += (f'<li><div class="stack">{gone}<i class="kept" style="height:{y.claim / top * 100:.0f}%"></i></div>'
                    f'<small>{t("renewal", lang, n=n)}</small><b>{rupees(y.lost)}</b><span>{rate}</span></li>')
    return (f'{choice_bars(choice, lang)}<h3>{t("ncb_head", lang)}</h3><p class="cc-key"><span><i class="kept"></i>{t("kept", lang)}</span>'
            f'<span><i class="gone"></i>{t("lost", lang)}</span></p><ol class="cc-years">{columns}</ol>')
