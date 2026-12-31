# ClaimCheck

Tells an Indian car owner what a repair claim will pay, what they will pay, and whether claiming is worth it.

**This is not an official claim assessment.** Your policy wording and your insurer's surveyor decide the final amount. All sample data is made up.

## Setup

Needs Python 3.11 or newer.

```
pip install -r requirements.txt
python -m streamlit run app.py
```

It opens at http://localhost:8501. Run the tests with `python -m unittest`.

The photo step is optional and needs an Anthropic API key. Set it before starting the app, in PowerShell:

```
$env:ANTHROPIC_API_KEY = "your-key"
```

Everything else works without a key.

## 2-minute demo

1. **0:00** "After a car accident, nobody tells you what insurance will really pay." The page opens on *City hatchback*. Point at the car: every damaged part is painted blue for the insurer's share and amber for yours. The insurer pays ₹35,800, you pay ₹11,300.
2. **0:20** Turn on **Zero dep**. The amber leaves the car, and your share drops by ₹10,300 to ₹1,000. "Zero dep never removes the deductible." Turn it off again.
3. **0:40** Scroll to **Repair bill**, where **Front bumper** is already open. Open another line. "Every rupee has a rule and the arithmetic behind it."
4. **0:55** Scroll back up and pick **Small scrape**. The answer changes to "Pay it yourself". Scroll to "Claim or pay yourself?". "The insurer would pay ₹4,700, but claiming loses ₹15,000 of no-claim discount."
5. **1:20** Pick **Older SUV** and scroll to "Ask your garage". It spots the same door listed twice, and engine oil on an accident bill. "We never accuse anyone. We give you the question to ask."
6. **1:40** Upload `samples/sample_policy.pdf` under **Car and policy**. The fields fill in, with the line each value came from.
7. **1:50** Switch to **മലയാളം**. "The same explanations, in the language you think in."

To try your own estimate, pick **Your own bill** and type in the parts, or upload a CSV there.

## How the money is worked out

Fixed rules only, never AI. The rates are in `rules.toml`, and can also be changed on the page for one claim.

- **Parts:** a percentage is cut by material, and by car age for metal.
- **Labour:** paid in full.
- **Paint:** 50% is cut from the material portion, which is 25% of the paint charge unless the bill splits it out.
- **Deductible:** taken once per claim. Zero dep does not remove it.
- **Claim or pay:** the payout is compared with the no-claim discount lost over the next 5 renewals. After a claim, NCB restarts at 0%. With NCB protection you keep your slab but do not move up that year.

### What it leaves out

- Total loss, salvage value, and limits on the number of zero-dep claims.
- Consumables such as engine oil are flagged, but still counted as paid.
- GST on the premium. Enter repair amounts with GST included.
- Scanned or password-protected policy PDFs. The app asks you to type the values.

## Files

| File | Job |
|---|---|
| `rules.toml` | Every rate, deductible and NCB slab |
| `calculator.py` | The money maths, as pure functions |
| `estimate.py` | Reads the CSV and finds things to ask the garage |
| `policy.py` | Reads the policy PDF with fixed patterns, on your computer |
| `photo.py` | Experimental photo suggestions. The only file that uses AI |
| `texts.py` | English and Malayalam explanations |
| `app.py` | The screen and its inputs |
| `view.py` | The parts of the page Streamlit has no widget for: the bill, the plates, the chart |
| `car.py` | Draws the car and paints each part by who pays |
| `style.css`, `static/` | The look: three colours on concrete, paper, paint and glass |
| `samples/` | Three made-up estimates and a made-up policy |

CSV columns: `part, material, part_cost, labour, paint`, and optionally `paint_material`.

## Reused code

No earlier project code is reused. There was no `extractor.py` in the folder, so `policy.py` was written new.

The car drawing and the textures were made for this project, with no stock images.

Open-source libraries: Streamlit (screen), pdfplumber (PDF text), Pillow (photo resizing), Anthropic SDK (photo step).
