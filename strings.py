"""Every word the app shows, as (English, Malayalam). Words only: the code that fills them in is in texts.py."""

TEXTS = {
    # ---- the frame around every page
    "skip": ("Skip to main content", "പ്രധാന ഭാഗത്തേക്ക് പോകുക"),
    "language": ("Language", "ഭാഷ"),
    "steps": ("Steps", "ഘട്ടങ്ങൾ"),
    "step_photo": ("Photo", "ഫോട്ടോ"),
    "step_details": ("Bill and policy", "ബില്ലും പോളിസിയും"),
    "step_answer": ("Who pays", "ആര് നൽകും"),
    "step_choice": ("Claim or pay", "ക്ലെയിം വേണോ"),
    "source_code": ("Source code", "സോഴ്സ് കോഡ്"),
    "new_tab": ("opens in a new tab", "പുതിയ ടാബിൽ തുറക്കും"),
    "busy": ("Working. Please wait.", "കണക്കാക്കുന്നു. ദയവായി കാത്തിരിക്കുക."),
    "help_for": ("Help for {label}", "{label}: സഹായം"),
    "upload_for": ("Upload. {label}", "Upload. {label}"),  # starts with the word Streamlit shows on the button
    "disclaimer": (
        "This is not an official claim assessment. Your policy wording and your insurer's surveyor decide the final amount.",
        "ഇത് ഔദ്യോഗിക ക്ലെയിം വിലയിരുത്തലല്ല. നിങ്ങളുടെ പോളിസിയിലെ വ്യവസ്ഥകളും ഇൻഷുറൻസ് കമ്പനിയുടെ സർവേയറുമാണ് അന്തിമ തുക തീരുമാനിക്കുന്നത്."),

    # ---- step 1: the photo
    "start_from": ("Choose a car", "ഒരു കാർ തിരഞ്ഞെടുക്കുക"),
    "case_front": ("Front crash", "മുൻവശത്തെ ഇടി"),
    "case_scrape": ("Small scrape", "ചെറിയ ഉരസൽ"),
    "case_suv": ("Older SUV", "പഴയ SUV"),
    "case_own": ("Your own car", "നിങ്ങളുടെ കാർ"),
    "photo_ask": ("Is this right?", "ഇത് ശരിയാണോ?"),
    "photo_ask_sub": (
        "These parts look damaged to our model. Choose a part to add or remove it.",
        "ഈ ഭാഗങ്ങൾക്ക് കേടുപാടുണ്ടെന്ന് ഞങ്ങളുടെ മോഡലിന് തോന്നുന്നു. ചേർക്കാനോ ഒഴിവാക്കാനോ ഒരു ഭാഗം തിരഞ്ഞെടുക്കുക."),
    "photo_none": ("Nothing marked", "ഒന്നും കണ്ടെത്തിയില്ല"),
    "photo_none_sub": (
        "Our model saw no damage it was sure of. Choose the parts that are damaged.",
        "ഉറപ്പുള്ള കേടുപാടുകളൊന്നും ഞങ്ങളുടെ മോഡൽ കണ്ടില്ല. കേടായ ഭാഗങ്ങൾ തിരഞ്ഞെടുക്കുക."),
    "photo_blank": ("Show the damage", "കേടുപാട് കാണിക്കുക"),
    "photo_blank_sub": (
        "Add a photo of your car, and the app marks the parts that look damaged",
        "നിങ്ങളുടെ കാറിന്റെ ഫോട്ടോ ചേർക്കുക. കേടായതായി തോന്നുന്ന ഭാഗങ്ങൾ ആപ്പ് അടയാളപ്പെടുത്തും"),
    "damaged_parts": ("Damaged parts", "കേടായ ഭാഗങ്ങൾ"),
    "work_out": ("Work out my claim", "എന്റെ ക്ലെയിം കണക്കാക്കുക"),
    "own_photo": ("Your own photo", "നിങ്ങളുടെ സ്വന്തം ഫോട്ടോ"),
    "own_photo_help": (
        "This app reads the photo itself. It does not save it or send it to anyone else.",
        "ഈ ആപ്പ് തന്നെയാണ് ഫോട്ടോ പരിശോധിക്കുന്നത്. അത് സൂക്ഷിക്കുകയോ മറ്റാർക്കെങ്കിലും അയയ്ക്കുകയോ ചെയ്യില്ല."),
    "no_photo": ("Go on without a photo", "ഫോട്ടോ ഇല്ലാതെ തുടരുക"),
    "photo_alt": ("Photo of the car. Marked as damaged: {parts}", "കാറിന്റെ ഫോട്ടോ. കേടായതായി അടയാളപ്പെടുത്തിയത്: {parts}"),
    "photo_alt_none": ("Photo of the car. No part is marked as damaged", "കാറിന്റെ ഫോട്ടോ. ഒരു ഭാഗവും കേടായതായി അടയാളപ്പെടുത്തിയിട്ടില്ല"),
    "photo_credit": (
        "Photo: {credit}, made smaller. The bill that goes with it is made up.",
        "ഫോട്ടോ: {credit}, വലുപ്പം കുറച്ചത്. ഇതിനൊപ്പമുള്ള ബിൽ സാങ്കൽപ്പികമാണ്."),
    "photo_note": (
        "Experimental. We tested it on {photos} photos it had never seen: {right}% of the parts it marked were right, and it found {found}% of the damaged parts. "
        "So check every part. It never sets a price.",
        "ഇത് പരീക്ഷണാടിസ്ഥാനത്തിലുള്ളതാണ്. മോഡൽ മുമ്പ് കണ്ടിട്ടില്ലാത്ത {photos} ഫോട്ടോകളിൽ പരീക്ഷിച്ചപ്പോൾ, അടയാളപ്പെടുത്തിയ ഭാഗങ്ങളിൽ {right}% ശരിയായിരുന്നു; "
        "കേടായ ഭാഗങ്ങളിൽ {found}% കണ്ടെത്തി. അതിനാൽ ഓരോ ഭാഗവും പരിശോധിക്കുക. ഇത് ഒരിക്കലും വില നിശ്ചയിക്കില്ല."),

    # ---- step 2: the bill and the policy
    "details_title": ("Your bill and policy", "നിങ്ങളുടെ ബില്ലും പോളിസിയും"),
    "details_sub": (
        "Check these against your papers, then see who pays",
        "ഇവ നിങ്ങളുടെ രേഖകളുമായി ഒത്തുനോക്കുക. എന്നിട്ട് ആര് നൽകുമെന്ന് കാണുക"),
    "bill_head": ("Repair bill", "റിപ്പയർ ബിൽ"),
    "bill_note": (
        "Type the amounts with GST included. Leave paint material empty if the bill does not show it.",
        "GST ഉൾപ്പെടെയുള്ള തുക ചേർക്കുക. പെയിന്റ് മെറ്റീരിയലിന്റെ വില ബില്ലിൽ ഇല്ലെങ്കിൽ ആ കളം ഒഴിച്ചിടുക."),
    "line_no": ("Line {n}", "വരി {n}"),
    "part": ("Part", "ഭാഗം"),
    "material": ("Material", "മെറ്റീരിയൽ"),
    "choose": ("Choose", "തിരഞ്ഞെടുക്കുക"),
    "part_cost": ("Part cost\u00a0₹", "ഭാഗത്തിന്റെ വില\u00a0₹"),
    "labour_cost": ("Labour\u00a0₹", "പണിക്കൂലി\u00a0₹"),
    "paint_cost": ("Paint\u00a0₹", "പെയിന്റ്\u00a0₹"),
    "paint_material": ("Paint material\u00a0₹", "പെയിന്റ് മെറ്റീരിയൽ\u00a0₹"),
    "add_line": ("Add a line", "ഒരു വരി ചേർക്കുക"),
    "remove_line": ("Remove line {n}", "വരി {n} ഒഴിവാക്കുക"),
    "csv_label": ("Or upload the bill as a CSV file", "അല്ലെങ്കിൽ ബിൽ CSV ഫയലായി അപ്‌ലോഡ് ചെയ്യുക"),
    "csv_help": (
        "A CSV is a table saved as plain text. Columns: part, material, part_cost, labour, paint, and optionally paint_material.",
        "പട്ടിക സാധാരണ ടെക്സ്റ്റായി സൂക്ഷിച്ച ഫയലാണ് CSV. കോളങ്ങൾ: part, material, part_cost, labour, paint. വേണമെങ്കിൽ paint_material കൂടി ചേർക്കാം."),
    "policy_head": ("Car and policy", "കാറും പോളിസിയും"),
    "policy_label": ("Fill this in from your policy (PDF)", "പോളിസിയിൽ (PDF) നിന്ന് ഇത് പൂരിപ്പിക്കുക"),
    "policy_help": ("Read by this app without AI. It is not saved or passed on.", "AI ഇല്ലാതെ ഈ ആപ്പ് തന്നെ വായിക്കുന്നു. അത് സൂക്ഷിക്കുകയോ കൈമാറുകയോ ചെയ്യില്ല."),
    "policy_read": (
        "Filled in from these lines of your policy. Check each one below.",
        "നിങ്ങളുടെ പോളിസിയിലെ ഈ വരികളിൽ നിന്ന് പൂരിപ്പിച്ചു. ഓരോന്നും താഴെ പരിശോധിക്കുക."),
    "policy_nothing": ("No values were recognised in this PDF.", "ഈ PDF-ൽ നിന്ന് വിവരങ്ങളൊന്നും കണ്ടെത്താനായില്ല."),
    "policy_missing": ("Not found, so not changed: {names}. Set these yourself.", "കണ്ടെത്താത്തതിനാൽ മാറ്റാത്തവ: {names}. ഇവ നിങ്ങൾ തന്നെ ചേർക്കുക."),
    "age": ("Car age", "കാറിന്റെ പഴക്കം"),
    "age_years": ("Car age, years", "കാറിന്റെ പഴക്കം, വർഷം"),
    "age_years_help": ("On the day of the damage. Count a part month as a full month.", "കേടുപാടുണ്ടായ ദിവസത്തെ പഴക്കം. മാസം പൂർത്തിയായിട്ടില്ലെങ്കിലും ഒരു മാസമായി കണക്കാക്കുക."),
    "age_months": ("Car age, extra months", "കാറിന്റെ പഴക്കം, ബാക്കി മാസം"),
    "cc": ("Engine size, cc", "എൻജിൻ വലുപ്പം, cc"),
    "premium": ("Own-damage premium\u00a0₹", "ഓൺ ഡാമേജ് പ്രീമിയം\u00a0₹"),
    "premium_help": (
        "What you pay each year to cover damage to your own car, before the no-claim discount.",
        "നിങ്ങളുടെ സ്വന്തം കാറിന്റെ കേടുപാടുകൾക്കുള്ള പരിരക്ഷയ്ക്ക് ഒരു വർഷം നൽകുന്ന തുക. നോ ക്ലെയിം ഡിസ്കൗണ്ടിന് മുമ്പുള്ളത്."),
    "ncb": ("No-claim discount (NCB) %", "നോ ക്ലെയിം ഡിസ്കൗണ്ട് (NCB) %"),
    "ncb_help": ("Your discount now, for years without a claim.", "ക്ലെയിം ചെയ്യാത്ത വർഷങ്ങൾക്ക് ഇപ്പോൾ ലഭിക്കുന്ന ഡിസ്കൗണ്ട്."),
    "deductible_field": ("Deductible\u00a0₹", "ഡിഡക്ടിബിൾ\u00a0₹"),
    "deductible_help": (
        "The part of every claim you pay yourself. Filled in from the engine size. Add any voluntary deductible in your policy.",
        "ഓരോ ക്ലെയിമിലും നിങ്ങൾ സ്വയം നൽകേണ്ട തുക. എൻജിൻ വലുപ്പമനുസരിച്ച് പൂരിപ്പിച്ചതാണ്. പോളിസിയിൽ വോളന്ററി ഡിഡക്ടിബിൾ ഉണ്ടെങ്കിൽ അതും കൂട്ടുക."),
    "zero_dep": ("Zero dep", "സീറോ ഡെപ്"),
    "ncb_protected": ("NCB protection", "NCB പ്രൊട്ടക്ഷൻ"),
    "rates_head": ("Rates used, if your policy differs", "ഉപയോഗിച്ച നിരക്കുകൾ, നിങ്ങളുടെ പോളിസിയിൽ വ്യത്യാസമുണ്ടെങ്കിൽ"),
    "rate": ("{material} %", "{material} %"),
    "rate_paint": ("Paint material %", "പെയിന്റ് മെറ്റീരിയൽ %"),
    "paint_share": ("Material share of paint charge %", "പെയിന്റ് ചാർജിൽ മെറ്റീരിയലിന്റെ പങ്ക് %"),
    "left_out_label": ("Zero dep leaves out", "സീറോ ഡെപ്പിൽ ഉൾപ്പെടാത്തവ"),
    "left_out_help": ("Some zero-dep add-ons do not cover tyres, tubes and batteries.", "ചില സീറോ ഡെപ് ആഡ്-ഓണുകളിൽ ടയർ, ട്യൂബ്, ബാറ്ററി എന്നിവ ഉൾപ്പെടില്ല."),
    "show_answer": ("Show who pays", "ആര് നൽകുമെന്ന് കാണിക്കുക"),

    # ---- problems. Each message says what to do next.
    "errors_head": ("There is a problem", "ഒരു പ്രശ്നമുണ്ട്"),
    "err_unexpected": (
        "Something went wrong on our side. Reload the page and try again.",
        "ഞങ്ങളുടെ ഭാഗത്ത് എന്തോ തകരാറുണ്ടായി. പേജ് വീണ്ടും തുറന്ന് ശ്രമിക്കുക."),
    "err_photo": ("This file could not be opened as a photo. Try a JPG or PNG.", "ഈ ഫയൽ ഫോട്ടോയായി തുറക്കാനായില്ല. JPG അല്ലെങ്കിൽ PNG ഫയൽ ഉപയോഗിക്കുക."),
    "err_photo_size": ("This photo is too large. Try one under {limit} megapixels.", "ഈ ഫോട്ടോ വളരെ വലുതാണ്. {limit} മെഗാപിക്സലിൽ താഴെയുള്ള ഒന്ന് ഉപയോഗിക്കുക."),
    "err_csv_unreadable": (
        "This file could not be read. Save it as CSV UTF-8 and upload it again.",
        "ഈ ഫയൽ വായിക്കാനായില്ല. CSV UTF-8 ആയി സേവ് ചെയ്ത് വീണ്ടും അപ്‌ലോഡ് ചെയ്യുക."),
    "err_csv_columns": ("The CSV needs these columns: {names}.", "CSV-യിൽ ഈ കോളങ്ങൾ വേണം: {names}."),
    "err_csv_long": ("The CSV has more than {limit} lines. Split the bill and upload one part.", "CSV-യിൽ {limit}-ൽ കൂടുതൽ വരികളുണ്ട്. ബിൽ വിഭജിച്ച് ഒരു ഭാഗം അപ്‌ലോഡ് ചെയ്യുക."),
    "err_csv_row": ("Row {row}: {problem}", "വരി {row}: {problem}"),
    "err_amount": ("'{text}' is not a valid amount. Type a number, such as 8000.", "'{text}' ശരിയായ തുകയല്ല. 8000 പോലെ ഒരു സംഖ്യ ചേർക്കുക."),
    "err_material": ("'{material}' is not a known material. Use {names}.", "'{material}' എന്ന മെറ്റീരിയൽ പട്ടികയിലില്ല. ഇവയിലൊന്ന് ഉപയോഗിക്കുക: {names}."),
    "err_no_material": ("{part}: choose a material from the list.", "{part}: പട്ടികയിൽ നിന്ന് മെറ്റീരിയൽ തിരഞ്ഞെടുക്കുക."),
    "err_negative": ("{part}: amounts must be zero or more.", "{part}: തുക പൂജ്യമോ അതിൽ കൂടുതലോ ആകണം."),
    "err_paint_split": (
        "{part}: paint material cannot be more than the paint charge.",
        "{part}: പെയിന്റ് മെറ്റീരിയലിന്റെ തുക പെയിന്റ് ചാർജിനേക്കാൾ കൂടരുത്."),
    "err_ncb": ("The no-claim discount must be one of {names}.", "നോ ക്ലെയിം ഡിസ്കൗണ്ട് ഇവയിലൊന്നാകണം: {names}."),
    "err_pdf_password": (
        "This PDF has a password. Save a copy without it and upload that, or type the values below.",
        "ഈ PDF-ന് പാസ്‌വേഡുണ്ട്. പാസ്‌വേഡില്ലാത്ത ഒരു പകർപ്പ് അപ്‌ലോഡ് ചെയ്യുക, അല്ലെങ്കിൽ വിവരങ്ങൾ താഴെ ചേർക്കുക."),
    "err_pdf_unreadable": ("This PDF could not be read. Type the values below instead.", "ഈ PDF വായിക്കാനായില്ല. വിവരങ്ങൾ താഴെ ചേർക്കുക."),
    "err_pdf_scan": (
        "This PDF looks like a scan, so there is no text to read. Type the values below instead.",
        "ഈ PDF സ്കാൻ ചെയ്തതാണെന്ന് തോന്നുന്നു, അതിനാൽ വായിക്കാൻ ടെക്സ്റ്റില്ല. വിവരങ്ങൾ താഴെ ചേർക്കുക."),
    "not_counted": ("Some lines are not counted yet, because they need a fix.", "ചില വരികൾ തിരുത്തേണ്ടതുള്ളതിനാൽ ഇതുവരെ കണക്കിൽ ചേർത്തിട്ടില്ല."),
    "fix_bill": ("Fix the bill", "ബിൽ തിരുത്തുക"),

    # ---- step 3: who pays
    "insurer_pays": ("Insurer pays", "ഇൻഷുറൻസ് കമ്പനി നൽകുന്നത്"),
    "you_pay": ("You pay", "നിങ്ങൾ നൽകേണ്ടത്"),
    "said_totals": ("Insurer pays {insurer}. You pay {you}.", "ഇൻഷുറൻസ് കമ്പനി നൽകുന്നത് {insurer}. നിങ്ങൾ നൽകേണ്ടത് {you}."),
    "car_alt": ("Drawing of the car from above. {parts}", "മുകളിൽ നിന്ന് കാണുന്ന കാറിന്റെ ചിത്രം. {parts}"),
    "car_alt_none": ("Drawing of the car from above. No part is painted yet", "മുകളിൽ നിന്ന് കാണുന്ന കാറിന്റെ ചിത്രം. ഒരു ഭാഗത്തിനും ഇതുവരെ നിറം നൽകിയിട്ടില്ല"),
    "zero_dep_on": (
        "Zero dep saves you {diff} on this claim. Without it you would pay {other}.",
        "സീറോ ഡെപ് ഉള്ളതിനാൽ ഈ ക്ലെയിമിൽ നിങ്ങൾക്ക് {diff} ലാഭം. അതില്ലെങ്കിൽ നിങ്ങൾ {other} നൽകേണ്ടിവരും."),
    "zero_dep_off": (
        "With zero dep you would pay {other}, which is {diff} less.",
        "സീറോ ഡെപ് ഉണ്ടെങ്കിൽ നിങ്ങൾ {other} നൽകിയാൽ മതി. അതായത് {diff} കുറവ്."),
    "to_choice": ("See claim or pay", "ക്ലെയിം വേണോ എന്ന് കാണുക"),
    "to_details": ("Change the bill or policy", "ബില്ലോ പോളിസിയോ മാറ്റുക"),
    "to_answer": ("Back to who pays", "ആര് നൽകും എന്നതിലേക്ക് മടങ്ങുക"),
    "to_photo": ("Back to the photo", "ഫോട്ടോയിലേക്ക് മടങ്ങുക"),
    "table_head": ("Who pays for each part", "ഓരോ ഭാഗത്തിനും ആര് നൽകും"),
    "why_line": ("Why this amount?", "എന്തുകൊണ്ട് ഈ തുക?"),
    "deductible_label": ("Deductible", "ഡിഡക്ടിബിൾ"),
    "total": ("Total", "ആകെ"),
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

    # ---- the verdict, on steps 3 and 4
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
    "empty_sub": ("Type in the parts from your garage estimate, or upload a CSV", "ഗാരേജ് എസ്റ്റിമേറ്റിലെ ഭാഗങ്ങൾ ചേർക്കുക, അല്ലെങ്കിൽ CSV അപ്‌ലോഡ് ചെയ്യുക"),
    "no_prices": ("Now add the prices", "ഇനി വില ചേർക്കുക"),
    "no_prices_sub": (
        "Type in what your garage quoted for each part, or upload the bill as a CSV",
        "ഓരോ ഭാഗത്തിനും ഗാരേജ് പറഞ്ഞ വില ചേർക്കുക, അല്ലെങ്കിൽ ബിൽ CSV ആയി അപ്‌ലോഡ് ചെയ്യുക"),

    # ---- step 4: claim or pay
    "choice_head": ("Claim or pay yourself?", "ക്ലെയിം ചെയ്യണോ, സ്വയം നൽകണോ?"),
    "verdict_line": ("{title}. {detail}.", "{title}. {detail}."),
    "get_now": ("You get now", "ഇപ്പോൾ ലഭിക്കുന്നത്"),
    "give_up": ("You give up over {years} years", "{years} വർഷത്തിൽ നഷ്ടപ്പെടുന്നത്"),
    "ncb_head": ("Your no-claim discount at each renewal", "ഓരോ പുതുക്കലിലും നിങ്ങളുടെ നോ ക്ലെയിം ഡിസ്കൗണ്ട്"),
    "kept": ("What you keep if you claim", "ക്ലെയിം ചെയ്താലും ബാക്കിയുള്ളത്"),
    "lost": ("What you lose", "നഷ്ടപ്പെടുന്നത്"),
    "instead": ("{claim}% instead of {no_claim}%", "{no_claim}%-ന് പകരം {claim}%"),
    "same": ("{claim}% either way", "{claim}%, മാറ്റമില്ല"),
    "renewal": ("Renewal {n}", "പുതുക്കൽ {n}"),
    "lose_amount": ("You lose {amount}", "നഷ്ടം {amount}"),
    "assumption": (
        "This assumes your own-damage premium stays at {premium} a year before discount, and you make no other claim. GST on the premium is not counted.",
        "നിങ്ങളുടെ ഓൺ ഡാമേജ് പ്രീമിയം ഡിസ്കൗണ്ടിന് മുമ്പ് വർഷം {premium} ആയി തുടരുമെന്നും മറ്റ് ക്ലെയിമുകൾ ഉണ്ടാകില്ലെന്നും കരുതിയാണ് ഈ കണക്ക്. പ്രീമിയത്തിന്റെ GST ഉൾപ്പെടുത്തിയിട്ടില്ല."),
    "protected": (
        "NCB protection keeps your {ncb}% at the next renewal, but you do not move up a step that year. Policies limit how many claims it covers, so check yours.",
        "NCB പ്രൊട്ടക്ഷൻ ഉള്ളതിനാൽ അടുത്ത പുതുക്കലിൽ നിങ്ങളുടെ {ncb}% നിലനിൽക്കും, പക്ഷേ ആ വർഷം അടുത്ത പടിയിലേക്ക് ഉയരില്ല. എത്ര ക്ലെയിമിന് ഇത് ബാധകമാണെന്ന് പോളിസിയിൽ നോക്കുക."),

    # ---- questions for the garage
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
    "not_marked": (
        "{parts}: on the bill, but not among the parts you marked in the photo. The damage may be out of view, so ask your garage to show it to you.",
        "{parts}: ബില്ലിലുണ്ട്, പക്ഷേ ഫോട്ടോയിൽ നിങ്ങൾ അടയാളപ്പെടുത്തിയ ഭാഗങ്ങളിൽ ഇല്ല. കേടുപാട് ഫോട്ടോയിൽ കാണാത്തതാകാം. അത് കാണിച്ചുതരാൻ ഗാരേജിനോട് ആവശ്യപ്പെടുക."),
    "not_billed": (
        "{parts}: you marked this as damaged, but the bill does not list it. Ask your garage if the repair is included.",
        "{parts}: കേടായതായി നിങ്ങൾ അടയാളപ്പെടുത്തി, പക്ഷേ ബില്ലിൽ ഇല്ല. ഇതിന്റെ റിപ്പയർ ഉൾപ്പെട്ടിട്ടുണ്ടോ എന്ന് ഗാരേജിനോട് ചോദിക്കുക."),

    # ---- short meanings
    "words_head": ("What do these words mean?", "ഈ വാക്കുകളുടെ അർത്ഥമെന്ത്?"),
}

# (word, meaning) for each term, shown under "What do these words mean?".
WORDS = [
    (("Zero dep", "സീറോ ഡെപ്"),
     ("Short for zero depreciation. An add-on that pays the cut for wear, so you do not.", "സീറോ ഡിപ്രീസിയേഷൻ എന്നതിന്റെ ചുരുക്കം. തേയ്മാനത്തിനുള്ള കുറവ് നിങ്ങൾക്ക് പകരം കമ്പനി നൽകുന്ന ആഡ്-ഓൺ.")),
    (("Deductible", "ഡിഡക്ടിബിൾ"),
     ("The first part of every claim, which you always pay yourself.", "ഓരോ ക്ലെയിമിലും നിങ്ങൾ എപ്പോഴും സ്വയം നൽകേണ്ട ആദ്യ തുക.")),
    (("No-claim discount (NCB)", "നോ ക്ലെയിം ഡിസ്കൗണ്ട് (NCB)"),
     ("Money off your premium for each year without a claim. A claim usually resets it to zero.", "ക്ലെയിം ചെയ്യാത്ത ഓരോ വർഷത്തിനും പ്രീമിയത്തിൽ ലഭിക്കുന്ന കുറവ്. ക്ലെയിം ചെയ്താൽ ഇത് സാധാരണ പൂജ്യമാകും.")),
    (("NCB protection", "NCB പ്രൊട്ടക്ഷൻ"),
     ("An add-on that lets you claim without losing that discount.", "ആ ഡിസ്കൗണ്ട് നഷ്ടപ്പെടാതെ ക്ലെയിം ചെയ്യാൻ സഹായിക്കുന്ന ആഡ്-ഓൺ.")),
    (("Own-damage premium", "ഓൺ ഡാമേജ് പ്രീമിയം"),
     ("The part of your yearly payment that covers your own car, not other people's.", "മറ്റുള്ളവരുടേതല്ല, നിങ്ങളുടെ സ്വന്തം കാറിന്റെ പരിരക്ഷയ്ക്കായി വർഷം തോറും നൽകുന്ന ഭാഗം.")),
    (("Surveyor", "സർവേയർ"),
     ("The person the insurer sends to check the damage and approve the amount.", "കേടുപാട് പരിശോധിച്ച് തുക അംഗീകരിക്കാൻ ഇൻഷുറൻസ് കമ്പനി അയയ്ക്കുന്ന വ്യക്തി.")),
]

MATERIALS = {
    "metal": ("Metal", "ലോഹം"), "plastic": ("Plastic", "പ്ലാസ്റ്റിക്"), "rubber": ("Rubber", "റബ്ബർ"),
    "nylon": ("Nylon", "നൈലോൺ"), "tyre": ("Tyre", "ടയർ"), "tube": ("Tube", "ട്യൂബ്"),
    "battery": ("Battery", "ബാറ്ററി"), "airbag": ("Air bag", "എയർബാഗ്"),
    "fibreglass": ("Fibreglass", "ഫൈബർഗ്ലാസ്"), "glass": ("Glass", "ഗ്ലാസ്"),
}

# The parts the photo model knows. The English name is also the one used in the data.
PART_NAMES = {
    "Bonnet": ("Bonnet", "ബോണറ്റ്"), "Bumper": ("Bumper", "ബമ്പർ"), "Boot": ("Boot", "ഡിക്കി"), "Door": ("Door", "ഡോർ"),
    "Fender": ("Fender", "ഫെൻഡർ"), "Light": ("Light", "ലൈറ്റ്"), "Windshield": ("Windshield", "വിൻഡ്ഷീൽഡ്"),
}
