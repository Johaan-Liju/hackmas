# ClaimCheck

**Start with a photo of the damaged car. ClaimCheck marks the damaged parts, you confirm them, and it works out what the insurer pays, what you pay, and whether claiming is worth it.**

**Try it online: [claimcheckforhackmas.streamlit.app](https://claimcheckforhackmas.streamlit.app/).** No account needed. If it is asleep, press the button to wake it and wait about a minute.

![Step 1. A photo of a crashed car with boxes around the bonnet and the bumper, and buttons to add or remove parts.](docs/photo.jpg)

![Step 3. The answer. The car is painted blue for the insurer's share and amber for the owner's.](docs/claim.jpg)

**This is not an official claim assessment.** Your policy wording and your insurer's surveyor decide the final amount. The sample photos are real, and the bills and policy that go with them are made up.

## Vertical and problem

**Vertical:** insurance. ClaimCheck is for car owners in India who are holding a garage's repair bill and deciding whether to claim.

After an accident, the garage gives you a bill and the insurer pays part of it. Few owners can tell why, or that a small claim can cost more in lost no-claim discount than it pays. ClaimCheck shows both, with the reason for every rupee, in English or Malayalam.

## Approach and logic

1. **AI only looks, rules decide.** A small photo model suggests damaged parts, and you confirm them. Every amount comes from fixed rules with a published source, so the same bill always gives the same answer.
2. **Show the working.** Each line of the bill opens to show the rule, the arithmetic and a link to where the rate comes from.
3. **Compare both choices.** The payout now is weighed against the no-claim discount lost over the next five renewals.
4. **Ask, never accuse.** Odd items on a bill become questions for the garage.

## How it works

| Step | What you do | What the app does |
|---|---|---|
| 1. Photo | Pick a sample or add your own photo, then correct the marked parts | Finds damaged parts with a 5 MB model that runs inside the app |
| 2. Bill and policy | Type the bill or upload a CSV, and fill in your policy or upload its PDF | Checks every value and says how to fix a wrong one |
| 3. Who pays | Turn zero dep or NCB protection on and off | Splits each line between the insurer and you, and lists what to ask the garage |
| 4. Claim or pay | Read the answer | Compares the payout with the discount you would lose |

A photo cannot show a price, so the prices always come from the garage's bill.

## Requirements, and where each one is met

| Requirement | Code | Test |
|---|---|---|
| The money maths, as plain functions | `calculator.py` | `tests/test_calculator.py` |
| Type or upload a bill, and see who pays per line and in total | `pages.py`, `estimate.py`, `view.py` | `tests/test_app.py`, `tests/test_estimate.py`, `tests/test_view.py` |
| "Why this amount?" for every line | `texts.py`, `view.py` | `tests/test_texts.py`, `tests/test_view.py` |
| Zero dep on and off, with the difference in rupees | `calculator.py`, `pages.py` | `tests/test_calculator.py`, `tests/test_app.py` |
| Claim or pay yourself, over 5 years, with NCB protection | `calculator.py`, `view.py` | `tests/test_calculator.py`, `tests/test_view.py` |
| Policy PDF fills in the fields, and every value can be changed | `policy.py`, `session.py` | `tests/test_policy.py`, `tests/test_app.py` |
| Repeated or unusual items become questions, never accusations | `estimate.py`, `rules.toml` | `tests/test_estimate.py`, `tests/test_texts.py` |
| English and Malayalam | `strings.py`, `texts.py` | `tests/test_texts.py`, `tests/test_app.py` |
| Photo to damaged parts, marked experimental and confirmed by you | `photo.py`, `model/`, `pages.py` | `tests/test_photo.py`, `tests/test_app.py` |
| All rates in one file that can be edited | `rules.toml` | `tests/test_calculator.py` |
| Money never comes from AI, and the app needs no API key | `calculator.py` | `tests/test_calculator.py` |
| Three sample cases with made-up bills | `samples/` | `tests/test_app.py` |
| Usable with a keyboard, a screen reader, high zoom and a phone | `page.js`, `style.css`, `view.py` | `tests/test_accessibility.py`, `tests/test_contrast.py` |

## Assumptions

- Your own-damage premium stays the same for five years, and you make no other claim. The app says so on the page.
- Repair amounts include GST. GST on the premium is left out, so the real loss from claiming is a little higher.
- The insurer approves every line on the bill. In real life the surveyor can refuse some.
- The rates are the common ones. If your policy differs, change them under "Rates used, if your policy differs", and the app stops crediting them to a source.
- After a claim, the no-claim discount (NCB) restarts at 0%. With NCB protection you keep your discount but do not move up that year.

It leaves out total loss, salvage value, and limits on the number of zero-dep claims. Items such as engine oil are flagged, but still counted as paid. Scanned or password-protected PDFs are not read, and the app asks you to type the values.

## Data, AI models and AI assistants used

| What | Used for |
|---|---|
| [India Motor Tariff](https://www.newindia.co.in/cms/2a38793a-2c85-4d42-bc23-d510918c432e/IMT%202002.pdf?guest=true) and insurers' published policy wordings | The rates, [listed below](#where-the-rates-come-from) |
| [AccDamRep on Roboflow](https://universe.roboflow.com/accdamrep/car-damage-detection-t0g92-afbxe), labelled CC BY 4.0 | Photos to train and test the photo model. Some carry stock-photo watermarks, so none are copied into this project |
| Three photos from Wikimedia Commons | The samples, [credited below](#credits-and-licences) |
| Our own model, trained from [YOLO11n](https://github.com/ultralytics/ultralytics) | The only AI in the app. It finds damaged parts in a photo |
| Claude Code, with Claude Opus 5.6, Sonnet 5.6 and Haiku 5.5 | AI coding assistant. It helped to write and test the code, the wording, the Malayalam and this README |

## Accessibility

The target is WCAG 2.2 AA. Streamlit's own controls miss parts of it, so `page.js` adds what a screen reader needs.

- **Keyboard:** everything works without a mouse. There is a skip link, a visible focus ring, and focus moves to the new heading on each step.
- **Screen readers:** landmarks, one main heading per step, labels on every field, table headers, and new totals read out when you change something.
- **Mistakes:** listed at the top of the page, each with a link to its field.
- **Seeing:** colour is never the only signal. Contrast is checked against the lightest and darkest parts of each background. It works at 320 px wide, at 200% zoom, with reduced motion and with forced colours, which Windows High Contrast uses.
- **Language:** every label, message and explanation is in both languages, and anything left in English on a Malayalam page is marked as English.
- **Plain words:** insurance terms are explained under "What do these words mean?"

The tests open every step in a real browser, in both languages, and run [axe](https://github.com/dequelabs/axe-core) on it.

**Not tested yet:** a real screen reader used by a person, and the Malayalam by a fluent speaker.

## Setup

Needs Python 3.11 or newer. It was tested on Python 3.12.

```
pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

It opens at http://localhost:8501, on this computer only. This one command runs every test:

```
python -m unittest
```

The browser tests need Edge or Chrome, and are skipped without one.

## 2-minute demo

The full words to say are in [docs/demo-transcript.md](docs/demo-transcript.md).

1. **0:00** "After a car accident, nobody tells you what insurance will really pay." The page opens on *Front crash*. "Our own model looked at this photo and marked the bonnet and the bumper. It missed the smashed headlight, so I add it." Choose **Light**.
2. **0:20** Press **Work out my claim**. Every part on the bill is now painted blue for the insurer's share and amber for yours. The insurer pays ₹35,800, you pay ₹11,300.
3. **0:35** Turn on **Zero dep**. The amber leaves the car, and your share drops by ₹10,300 to ₹1,000. Turn it off again.
4. **0:50** Scroll to the table, where the reason for **Front bumper** is already open. "Every rupee has a rule, the arithmetic, and a link to where the rate comes from." Under "Ask your garage", it says the windshield is on the bill but was not marked in the photo.
5. **1:10** Choose **Photo** at the top, pick **Small scrape** and press **Work out my claim**. The answer is "Pay it yourself". Press **See claim or pay**. "The insurer would pay ₹4,700, but claiming loses ₹15,000 of no-claim discount."
6. **1:30** Go back to **Photo**, pick **Older SUV** and press **Work out my claim**. Under "Ask your garage", it spots the same door listed twice, and engine oil on an accident bill. "We never accuse anyone. We give you the question to ask."
7. **1:50** Switch to **മലയാളം**. "The same app, in the language you think in."

To try your own car, pick **Your own car**. `samples/sample_policy.pdf` and `samples/sample_bill.csv` are made-up files to upload under **Bill and policy**.

## How good is the photo model?

It is experimental, so you confirm every part before anything is worked out. It never sets a price.

We trained it for one hour on a laptop, on 2,265 photos. Then we tested it on 479 photos it had never seen, with copies of the training photos kept out:

- **82%** of the parts it marked were right. The likely range is 78% to 85%.
- It found **62%** of the damaged parts. The likely range is 58% to 65%.
- It marked nothing on about 1 photo in 8.

| Part | Damaged ones it found |
|---|---|
| Windshield | 82% |
| Door | 74% |
| Bumper | 71% |
| Light | 59% |
| Bonnet | 57% |
| Fender | 45% |
| Boot | 24% |

**It missed our first target.** Before training, we said at least 75% of its marks had to be right. The first setting got 70% right and found 78%. We then made it stricter, because a wrong mark is worse here than a missed one. We picked the stricter setting on separate practice photos, but only after seeing the first score, so treat 82% as slightly hopeful.

The model's numbers are stored at half precision, which halves the file to 5 MB. On the same 479 photos it marks exactly the same parts as the full-size one. `model/train.py` repeats the training and the test. With `0` hours it only runs the test.

## How the money is worked out

The rates are in `rules.toml`, and can also be changed on the page for one claim.

- **Parts:** a percentage is cut by material, and by car age for metal.
- **Labour:** paid in full.
- **Paint:** 50% is cut from the material portion, which is 25% of the paint charge unless the bill splits it out.
- **Deductible:** the first part of every claim, which you pay. It is taken once, and zero dep does not remove it.
- **Claim or pay:** the payout is compared with the no-claim discount lost over the next 5 renewals.

### Where the rates come from

Checked on 31 December 2026. Page numbers are PDF pages.

| Rate | Source |
|---|---|
| Parts by material, and metal by age | [India Motor Tariff](https://www.newindia.co.in/cms/2a38793a-2c85-4d42-bc23-d510918c432e/IMT%202002.pdf?guest=true), GR.9, page 9. The same table is in the [Digit](https://godigit.com/content/dam/godigit/directportal/en/downloads/car/policy-wordings-digit-private-car-package-policy-multi-year.pdf) wording, page 2, and the [ICICI Lombard](https://www.americanexpress.com/content/dam/amex/in/Insurance/car-insurance-policy-wordings-icici.pdf) wording, page 1 |
| Paint: 50% of the material, taken as 25% of the charge | [Digit](https://godigit.com/content/dam/godigit/directportal/en/downloads/car/policy-wordings-digit-private-car-package-policy-multi-year.pdf) wording, page 2, and [ICICI Lombard](https://www.americanexpress.com/content/dam/amex/in/Insurance/car-insurance-policy-wordings-icici.pdf) wording, page 1 |
| Deductible: ₹1,000 up to 1500 cc, ₹2,000 above | [SBI General](https://www.sbigeneral.in/blog/motor-insurance/motor-decoding-insurance/deductibles-in-car-insurance) and [Tata AIG](https://www.tataaig.com/motor-insurance/car-insurance/deductibles-in-car-insurance). The 2002 tariff said ₹500 and ₹1,000 |
| No-claim discount: 20, 25, 35, 45, 50% | [India Motor Tariff](https://www.newindia.co.in/cms/2a38793a-2c85-4d42-bc23-d510918c432e/IMT%202002.pdf?guest=true), GR.27, page 16 |
| NCB protection keeps your slab | [Digit](https://godigit.com/content/dam/godigit/directportal/en/downloads/car/policy-wordings-digit-private-car-package-policy-multi-year.pdf) wording, page 17. Some add-ons move you up a slab instead |

The [four-layer policy rules](https://irdai.gov.in/document-detail?documentId=9987995) in force since 15 December 2026 leave own-damage cover to each insurer, so they do not change these rates.

**Not checked yet:** results against real settled claims, and policy PDFs from real insurers.

## Security, privacy and speed

- Photos, bills and policies are read by the app itself. They are not saved and not sent to anyone else. On your own computer they never leave it. An online copy reads them on the server it runs on.
- Every upload is checked: size, number of lines, number of pixels, and each amount. Text from a file is always escaped before it is shown.
- There are no keys, accounts or outside services, so there is nothing secret to leak.
- If something breaks, the page shows a plain message and the error goes to the server's log. For a file it cannot read, only the kind of error is logged.
- Streamlit runs one update at a time for each visitor, and drops the old one when something changes, so an old answer cannot replace a newer one.
- The photo is only checked when it changes, and the model is loaded once.
- Nothing runs long enough to need a stop button. On a laptop, the slowest job, a 48-megapixel photo, took under 2 seconds.

## Files

| File | Job |
|---|---|
| `app.py` | Starts the page and picks the step to show |
| `pages.py` | The four steps |
| `session.py` | What the app remembers while you use it |
| `view.py` | The parts of the page Streamlit has no widget for: the photo, the table, the bars |
| `page.js`, `style.css`, `static/` | Screen reader and keyboard support, the look, and the textures |
| `calculator.py` | The money maths, as pure functions |
| `estimate.py` | Reads the bill, compares it with the photo, and finds things to ask the garage |
| `policy.py` | Reads the policy PDF with fixed patterns, without AI |
| `photo.py`, `model/` | Finds damaged parts in a photo. The only part that uses AI |
| `car.py` | Draws the car and paints each part by who pays |
| `strings.py`, `texts.py` | Every word in both languages, and the code that fills in the amounts |
| `errors.py` | A problem you can fix, in either language |
| `rules.toml` | Every rate, deductible and NCB slab, and the source shown for each |
| `samples/` | Three real photos, each with a made-up bill, plus a made-up policy and bill to upload |
| `tests/` | Tests for all of it. `browser.py` opens the app in a real Edge or Chrome for the accessibility tests |

CSV columns: `part, material, part_cost, labour, paint`, and optionally `paint_material`.

## Credits and licences

No earlier project code is reused. The car drawing and the textures were made for this project. The sample photos are from Wikimedia Commons, made smaller, and each keeps its own licence:

- `1_front_crash.jpg`: [Altima-Accident](https://commons.wikimedia.org/wiki/File:Altima-Accident.jpg) by Ryanandlenny, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). It is also in the picture at the top of this page.
- `2_small_scrape.jpg`: [Howth, Co. Dublin - Ireland](https://commons.wikimedia.org/wiki/File:Howth,_Co._Dublin_-_Ireland_%285898219627%29.jpg) by Mic from Reading, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
- `3_old_suv.jpg`: [Unfall im Cape-Arid-Nationalpark](https://commons.wikimedia.org/wiki/File:Unfall_im_Cape-Arid-Nationalpark,_Australien_-_20030227.jpg) by Cookaa, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

The photo model was trained by us, starting from YOLO11n by Ultralytics. YOLO11n is licensed AGPL-3.0, so our model is too. The licence is in `model/LICENSE`.

Open-source libraries: Streamlit (screen), pdfplumber (PDF text), Pillow (photo resizing), ONNX Runtime (runs the photo model). The tests use axe-core (MPL-2.0), kept in `tests/axe.min.js`.
