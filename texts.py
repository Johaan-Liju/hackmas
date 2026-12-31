"""Every explanation in English and Malayalam. Fixed templates, so no AI and no key needed."""
import re

from calculator import money

TEXTS = {
    "disclaimer": (
        "This is not an official claim assessment. Your policy wording and your insurer's surveyor decide the final amount.",
        "ഇത് ഔദ്യോഗിക ക്ലെയിം വിലയിരുത്തലല്ല. നിങ്ങളുടെ പോളിസിയിലെ വ്യവസ്ഥകളും ഇൻഷുറൻസ് കമ്പനിയുടെ സർവേയറുമാണ് അന്തിമ തുക തീരുമാനിക്കുന്നത്."),
    "insurer_pays": ("Insurer pays", "ഇൻഷുറൻസ് കമ്പനി നൽകുന്നത്"),
    "you_pay": ("You pay", "നിങ്ങൾ നൽകേണ്ടത്"),
    "zero_dep_on": (
        "Zero dep saves you {diff} on this claim. Without it you would pay {other}.",
        "സീറോ ഡെപ് ഉള്ളതിനാൽ ഈ ക്ലെയിമിൽ നിങ്ങൾക്ക് {diff} ലാഭം. അതില്ലെങ്കിൽ നിങ്ങൾ {other} നൽകേണ്ടിവരും."),
    "zero_dep_off": (
        "With zero dep you would pay {other}, which is {diff} less.",
        "സീറോ ഡെപ് ഉണ്ടെങ്കിൽ നിങ്ങൾ {other} നൽകിയാൽ മതി. അതായത് {diff} കുറവ്."),
    "deductible": (
        "The first {amount} of every claim is yours to pay. It is taken once, not per part. Zero dep does not remove it.",
        "ഓരോ ക്ലെയിമിലും ആദ്യത്തെ {amount} നിങ്ങൾ നൽകണം. ഇത് ഓരോ ഭാഗത്തിനുമല്ല, ഒരു തവണ മാത്രം. സീറോ ഡെപ് ഉണ്ടെങ്കിലും ഇത് ഒഴിവാകില്ല."),
    "part_rule": (
        "{material} parts lose {rate}% for wear: {rate}% × {cost} = {cut}.",
        "തേയ്മാനത്തിന്റെ പേരിൽ {material} ഭാഗങ്ങളുടെ വിലയിൽ {rate}% കുറയ്ക്കും: {rate}% × {cost} = {cut}."),
    "metal_rule": (
        "Your car is {age} old, so metal parts lose {rate}% for wear: {rate}% × {cost} = {cut}.",
        "നിങ്ങളുടെ കാറിന് {age} പഴക്കമുണ്ട്. അതിനാൽ ലോഹ ഭാഗങ്ങളുടെ വിലയിൽ {rate}% കുറയ്ക്കും: {rate}% × {cost} = {cut}."),
    "labour": ("Labour is paid in full: {labour}.", "പണിക്കൂലി മുഴുവനായി ലഭിക്കും: {labour}."),
    "paint_assumed": (
        "The bill does not split the paint charge, so {share}% counts as material: {share}% × {paint} = {material}.",
        "ബില്ലിൽ പെയിന്റ് മെറ്റീരിയലിന്റെ വില പ്രത്യേകം കാണിച്ചിട്ടില്ല. അതിനാൽ {share}% മെറ്റീരിയലായി കണക്കാക്കുന്നു: {share}% × {paint} = {material}."),
    "paint_split": (
        "The bill shows {material} of the {paint} paint charge as material.",
        "ബില്ലിലെ {paint} പെയിന്റ് ചാർജിൽ {material} മെറ്റീരിയലിന്റെ വിലയാണ്."),
    "paint_rule": (
        "Paint material loses {rate}%: {rate}% × {material} = {cut}.",
        "പെയിന്റ് മെറ്റീരിയലിന്റെ വിലയിൽ {rate}% കുറയ്ക്കും: {rate}% × {material} = {cut}."),
    "covered": ("Zero dep covers this cut, so you do not pay it.", "സീറോ ഡെപ് ഉള്ളതിനാൽ ഈ തുക നിങ്ങൾ നൽകേണ്ട."),
    "left_out": (
        "Your zero dep leaves out this material, so you pay this cut.",
        "നിങ്ങളുടെ സീറോ ഡെപ്പിൽ ഈ മെറ്റീരിയൽ ഉൾപ്പെടുന്നില്ല. അതിനാൽ ഈ തുക നിങ്ങൾ നൽകണം."),
    "yours": ("You pay this cut.", "ഈ തുക നിങ്ങൾ നൽകണം."),
    "source": ("Source: {name}", "ഉറവിടം: {name}"),
    "own_figure": ("This is your own figure, not the usual one.", "ഇത് നിങ്ങൾ നൽകിയ കണക്കാണ്, സാധാരണ നിരക്കല്ല."),
    "sum": (
        "Insurer pays {total} − {part_cut} − {paint_cut} = {insurer}.",
        "ഇൻഷുറൻസ് കമ്പനി നൽകുന്നത്: {total} − {part_cut} − {paint_cut} = {insurer}."),
    "claim": ("Claim it", "ക്ലെയിം ചെയ്യുക"),
    "claim_sub": ("You come out {gain} ahead over {years} years", "{years} വർഷം കൊണ്ട് നിങ്ങൾക്ക് {gain} നേട്ടം"),
    "pay": ("Pay it yourself", "സ്വയം നൽകുക"),
    "pay_sub": ("Claiming would cost you {gain} more over {years} years", "ക്ലെയിം ചെയ്താൽ {years} വർഷം കൊണ്ട് {gain} അധികം ചെലവാകും"),
    "even": ("It is about even", "രണ്ടും ഒരുപോലെ"),
    "even_sub": ("The payout equals the discount you would lose", "ലഭിക്കുന്ന തുകയും നഷ്ടപ്പെടുന്ന ഡിസ്കൗണ്ടും തുല്യം"),
    "nothing": ("No payout", "തുക ലഭിക്കില്ല"),
    "nothing_sub": ("The deductible uses up everything the insurer would approve", "കമ്പനി അംഗീകരിക്കുന്ന തുക മുഴുവൻ ഡിഡക്ടിബിളിൽ തീരും"),
    "no_premium": ("Who pays what", "ആര് എത്ര നൽകും"),
    "no_premium_sub": ("Enter your own-damage premium to see if claiming is worth it", "ക്ലെയിം ലാഭകരമാണോ എന്നറിയാൻ ഓൺ ഡാമേജ് പ്രീമിയം നൽകുക"),
    "empty": ("Add your repair bill", "റിപ്പയർ ബിൽ ചേർക്കുക"),
    "empty_sub": ("Type in the parts from your garage estimate, or upload a CSV", "ഗാരേജ് എസ്റ്റിമേറ്റിലെ ഭാഗങ്ങൾ താഴെ ചേർക്കുക, അല്ലെങ്കിൽ CSV അപ്‌ലോഡ് ചെയ്യുക"),
    "bill_head": ("Repair bill", "റിപ്പയർ ബിൽ"),
    "why_head": ("Why this amount? Open a line to see the rule", "എന്തുകൊണ്ട് ഈ തുക? നിയമം കാണാൻ ഒരു വരി തുറക്കുക"),
    "deductible_label": ("Deductible", "ഡിഡക്ടിബിൾ"),
    "total": ("Total", "ആകെ"),
    "get_now": ("You get now", "ഇപ്പോൾ ലഭിക്കുന്നത്"),
    "give_up": ("You give up over {years} years", "{years} വർഷത്തിൽ നഷ്ടപ്പെടുന്നത്"),
    "ncb_head": ("Your no-claim discount at each renewal", "ഓരോ പുതുക്കലിലും നിങ്ങളുടെ നോ ക്ലെയിം ഡിസ്കൗണ്ട്"),
    "kept": ("What you keep if you claim", "ക്ലെയിം ചെയ്താലും ബാക്കിയുള്ളത്"),
    "lost": ("What you lose", "നഷ്ടപ്പെടുന്നത്"),
    "instead": ("{claim}% instead of {no_claim}%", "{no_claim}%-ന് പകരം {claim}%"),
    "same": ("{claim}% either way", "{claim}%, മാറ്റമില്ല"),
    "renewal": ("Renewal {n}", "വർഷം {n}"),
    "choice_head": ("Claim or pay yourself?", "ക്ലെയിം ചെയ്യണോ, സ്വയം നൽകണോ?"),
    "assumption": (
        "This assumes your own-damage premium stays at {premium} a year before discount, and you make no other claim. GST on the premium is not counted.",
        "നിങ്ങളുടെ ഓൺ ഡാമേജ് പ്രീമിയം ഡിസ്കൗണ്ടിന് മുമ്പ് വർഷം {premium} ആയി തുടരുമെന്നും മറ്റ് ക്ലെയിമുകൾ ഉണ്ടാകില്ലെന്നും കരുതിയാണ് ഈ കണക്ക്. പ്രീമിയത്തിന്റെ GST ഉൾപ്പെടുത്തിയിട്ടില്ല."),
    "protected": (
        "NCB protection keeps your {ncb}% at the next renewal, but you do not move up a step that year. Policies limit how many claims it covers, so check yours.",
        "NCB പ്രൊട്ടക്ഷൻ ഉള്ളതിനാൽ അടുത്ത പുതുക്കലിൽ നിങ്ങളുടെ {ncb}% നിലനിൽക്കും, പക്ഷേ ആ വർഷം അടുത്ത പടിയിലേക്ക് ഉയരില്ല. എത്ര ക്ലെയിമിന് ഇത് ബാധകമാണെന്ന് പോളിസിയിൽ നോക്കുക."),
    "flags_head": ("Ask your garage", "ഗാരേജിനോട് ചോദിക്കുക"),
    "no_flags": ("Nothing stands out in this estimate.", "ഈ എസ്റ്റിമേറ്റിൽ പ്രത്യേകിച്ച് ഒന്നും ചോദിക്കാനില്ല."),
    "duplicate": (
        "{parts}: this looks like the same item more than once. Ask your garage if each one is needed.",
        "{parts}: ഒരേ ഇനം ഒന്നിലധികം തവണ വന്നതായി തോന്നുന്നു. ഓരോന്നും ആവശ്യമാണോ എന്ന് ഗാരേജിനോട് ചോദിക്കുക."),
    "consumable": (
        "{parts}: many policies do not pay for consumables without an add-on, but the totals here count it as paid. Ask your garage what it is for.",
        "{parts}: ആഡ്-ഓൺ ഇല്ലെങ്കിൽ പല പോളിസികളും ഇത്തരം ഉപഭോഗ വസ്തുക്കൾക്ക് പണം നൽകില്ല. പക്ഷേ ഇവിടത്തെ കണക്കിൽ ഇത് ഉൾപ്പെടുത്തിയിട്ടുണ്ട്. ഇത് എന്തിനാണെന്ന് ഗാരേജിനോട് ചോദിക്കുക."),
    "not_accident": (
        "{parts}: this is often regular upkeep, not accident repair. Ask your garage why it is on the estimate.",
        "{parts}: ഇത് സാധാരണയായി അപകട റിപ്പയറല്ല, പതിവ് പരിപാലനമാണ്. ഇത് എസ്റ്റിമേറ്റിൽ വന്നത് എന്തുകൊണ്ടെന്ന് ഗാരേജിനോട് ചോദിക്കുക."),
    "odd_paint": (
        "{parts}: this has a paint charge, but this material is not usually painted. Ask your garage what the charge covers.",
        "{parts}: ഇതിന് പെയിന്റ് ചാർജ് ഉണ്ട്, പക്ഷേ ഈ മെറ്റീരിയൽ സാധാരണ പെയിന്റ് ചെയ്യാറില്ല. ഈ ചാർജ് എന്തിനാണെന്ന് ഗാരേജിനോട് ചോദിക്കുക."),
}

MATERIALS = {
    "metal": ("Metal", "ലോഹ"), "plastic": ("Plastic", "പ്ലാസ്റ്റിക്"), "rubber": ("Rubber", "റബ്ബർ"),
    "nylon": ("Nylon", "നൈലോൺ"), "tyre": ("Tyre", "ടയർ"), "tube": ("Tube", "ട്യൂബ്"),
    "battery": ("Battery", "ബാറ്ററി"), "airbag": ("Air bag", "എയർബാഗ്"),
    "fibreglass": ("Fibreglass", "ഫൈബർഗ്ലാസ്"), "glass": ("Glass", "ഗ്ലാസ്"),
}


def pick(pair, lang):
    return pair[lang == "ml"]


def t(key, lang, **values):
    return pick(TEXTS[key], lang).format(**values)


def esc(text):
    """Part names come from uploaded files, so show them as plain text, not as Markdown."""
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", text)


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


def explain_line(line, age_months, zero_dep, rules, lang):
    """The steps behind one line of the bill, as (text, source or None)."""
    def who_pays(rule_cut, cut):
        if not rule_cut:
            return ""
        return " " + t("covered" if not cut else "left_out" if zero_dep else "yours", lang)

    out = []
    if line.part_cost:
        values = dict(rate=line.part_rate, cost=rupees(line.part_cost), cut=rupees(line.part_rule_cut))
        if line.material == "metal":
            rule = t("metal_rule", lang, age=age_text(age_months, lang), **values)
        else:
            rule = t("part_rule", lang, material=pick(MATERIALS.get(line.material, (line.material,) * 2), lang), **values)
        out.append((rule + who_pays(line.part_rule_cut, line.part_cut), cite("parts", line.material, rules, lang)))
    if line.labour:
        out.append((t("labour", lang, labour=rupees(line.labour)), None))
    if line.paint:
        material, paint = rupees(line.paint_material), rupees(line.paint)
        if line.paint_is_split:
            out.append((t("paint_split", lang, material=material, paint=paint), None))
        else:
            out.append((t("paint_assumed", lang, share=rules["paint"]["material_share"], material=material, paint=paint),
                        cite("paint", "material_share", rules, lang)))
        out.append((t("paint_rule", lang, rate=rules["paint"]["depreciation"], material=material,
                      cut=rupees(line.paint_rule_cut)) + who_pays(line.paint_rule_cut, line.paint_cut),
                    cite("paint", "depreciation", rules, lang)))
    out.append((t("sum", lang, total=rupees(line.total), part_cut=rupees(line.part_cut),
                  paint_cut=rupees(line.paint_cut), insurer=rupees(line.insurer_pays)), None))
    return out


def verdict(choice, lang):
    key = "nothing" if not choice.payout else "claim" if choice.gain > 0 else "pay" if choice.gain < 0 else "even"
    return t(key, lang), t(f"{key}_sub", lang, gain=rupees(abs(choice.gain)), years=len(choice.years))


def explain_flag(flag, lang):
    return t(flag.kind, lang, parts=", ".join(dict.fromkeys(flag.parts)))
