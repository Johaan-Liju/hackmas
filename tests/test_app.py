import io
import re
import unittest
from html import unescape
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from streamlit.testing.v1 import AppTest

from strings import MATERIALS, PART_NAMES, TEXTS, WORDS

ROOT = Path(__file__).parent.parent
SAMPLES = ROOT / "samples"
STEPS = ("photo", "details", "answer", "choice")
NASTY = '<img src=x onerror=alert(1)>'
HEADER = b"part,material,part_cost,labour,paint\n"


def page(app):
    return " ".join(e.proto.body for e in app.get("html") if "<script>" not in e.proto.body and "<style>" not in e.proto.body)


def marker(app):
    html = next(e.proto.body for e in app.get("html") if 'id="cc-page"' in e.proto.body)
    return {name: unescape(value) for name, value in re.findall(r'data-([a-z]+)="([^"]*)"', html)}


class App(unittest.TestCase):
    step = "photo"

    def setUp(self):
        self.open(self.step)

    def open(self, step):
        self.app = AppTest.from_file("../app.py", default_timeout=30)
        self.app.query_params["step"] = step
        return self.run_app()

    def run_app(self):
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertNotIn(TEXTS["err_unexpected"][0], page(self.app))
        return page(self.app)

    def at(self):
        return marker(self.app)["step"]

    def press(self, key):
        self.app.button(key=key).click()
        return self.run_app()

    def choose(self, key, value):
        next(b for b in self.app.get("button_group") if b.key == key).set_value(value)
        return self.run_app()

    def type(self, key, text):
        self.app.text_input(key=key).set_value(text)
        return self.run_app()

    def number(self, key, value):
        self.app.number_input(key=key).set_value(value)
        return self.run_app()

    def toggle(self, key, value):
        self.app.toggle(key=key).set_value(value)
        return self.run_app()

    def upload(self, prefix, name, data, kind):
        next(u for u in self.app.get("file_uploader") if u.key.startswith(prefix)).set_value((name, data, kind))
        return self.run_app()

    def plain_photo(self):
        data = io.BytesIO()
        Image.new("RGB", (640, 480), "grey").save(data, "PNG")
        return self.upload("photo_", "car.png", data.getvalue(), "image/png")

    def rows(self):
        ids = self.app.session_state["ids"]
        return [(self.app.session_state[f"part_{i}"], self.app.session_state[f"material_{i}"]) for i in ids]


class Steps(App):
    def test_each_step_opens_from_its_address(self):
        headings = ("Is this right?", "Your bill and policy", "Claim it", "Claim or pay yourself?")
        for step, heading in zip(STEPS, headings):
            html = self.open(step)
            self.assertEqual(self.at(), step)
            self.assertEqual(html.count("<h1"), 1)
            self.assertIn(f">{heading}</h1>", html)
            self.assertIn("not an official claim assessment", html)

    def test_an_unknown_step_shows_the_photo(self):
        self.open("nowhere")
        self.assertEqual(self.at(), "photo")

    def test_the_step_links_change_the_address(self):
        for step in ("details", "answer", "choice", "photo"):
            self.press(f"nav_{step}")
            self.assertEqual(self.app.query_params["step"], [step])
            self.assertEqual(self.at(), step)

    def test_values_survive_every_step_change(self):
        self.press("nav_details")
        self.number("premium", 20000)
        self.number("rate_plastic", 10)
        self.type("part_cost_0", "9000")
        self.toggle("zero_dep", True)
        for step in ("choice", "photo"):
            self.press(f"nav_{step}")
        self.choose("marked", ["Bumper"])
        for step in ("answer", "details"):
            self.press(f"nav_{step}")
        self.assertEqual([self.app.number_input(key=k).value for k in ("premium", "rate_plastic", "years")], [20000, 10, 2])
        self.assertEqual(self.app.text_input(key="part_cost_0").value, "9000")
        self.assertTrue(self.app.toggle(key="zero_dep").value)
        self.assertEqual(self.app.session_state["marked"], ["Bumper"])

    def test_focus_is_asked_to_move_on_a_step_change_but_not_when_typing(self):
        self.press("nav_details")
        visit = int(marker(self.app)["visit"])
        self.type("part_0", "Rear bumper")
        self.toggle("zero_dep", True)
        self.assertEqual(int(marker(self.app)["visit"]), visit)
        self.press("show_answer")
        self.assertEqual(int(marker(self.app)["visit"]), visit + 1)
        self.assertEqual(marker(self.app)["focus"], "h1")


class PhotoStep(App):
    def test_opens_on_a_photo_and_shows_no_money_until_it_is_confirmed(self):
        first = page(self.app)
        self.assertIn("Is this right?", first)
        self.assertEqual(self.app.session_state["marked"], ["Bonnet", "Bumper"])
        self.assertNotIn("₹", first)
        self.assertIn("Experimental", first)
        self.assertIn("CC BY 3.0", first)  # the photographer is credited
        self.assertIn("₹35,800", self.press("work_out"))
        self.assertEqual(self.at(), "answer")

    def test_bill_items_missing_from_the_photo_become_questions_not_deductions(self):
        answer = self.press("work_out")
        self.assertIn("Windshield, Headlamp LH: on the bill, but not among the parts you marked", answer)
        self.press("to_photo")
        self.choose("marked", ["Bonnet", "Bumper", "Light", "Windshield", "Door"])
        answer = self.press("work_out")
        self.assertNotIn("not among the parts you marked", answer)
        self.assertIn("Door: you marked this as damaged", answer)
        self.assertIn("₹35,800", answer)

    def test_every_sample_photo_marks_a_part_that_is_on_its_bill(self):
        for case, parts in (("Small scrape", ["Bumper"]), ("Older SUV", ["Door", "Fender"])):
            self.open("photo")
            self.choose("case", case)
            self.assertEqual(self.app.session_state["marked"], parts)
            self.assertNotIn("the bill does not list it", self.press("work_out"))

    def test_your_own_photo_fills_the_bill_with_the_parts_you_mark(self):
        self.assertIn("Nothing marked", self.plain_photo())
        self.assertEqual(self.app.session_state["case"], "Your own car")
        self.choose("marked", ["Windshield", "Door"])
        self.press("work_out")
        self.assertEqual(self.at(), "details")
        self.assertEqual(self.rows(), [("Door", "metal"), ("Windshield", "glass")])
        self.press("nav_photo")
        self.choose("marked", ["Bonnet"])
        self.press("work_out")
        self.assertEqual(self.rows(), [("Bonnet", "metal")])  # no prices yet, so it starts again

    def test_a_file_that_is_not_a_photo_says_so_and_takes_focus(self):
        html = self.upload("photo_", "car.jpg", b"x", "image/jpeg")
        self.assertIn("could not be opened as a photo", html)
        self.assertIn('class="cc-errors"', html)
        self.assertEqual(marker(self.app)["focus"], "errors")
        self.assertEqual(marker(self.app)["problems"], f"photo_{self.app.session_state['sample']}")
        self.press("nav_details")
        self.assertNotIn("could not be opened", self.press("nav_photo"))

    def test_your_own_car_works_without_a_photo(self):
        self.assertIn("Show the damage", self.choose("case", "Your own car"))
        self.press("no_photo")
        self.assertEqual(self.at(), "details")
        self.assertEqual(self.rows(), [])
        self.assertIn("Add your repair bill", self.press("nav_answer"))
        self.assertIn("Add your repair bill. Type in the parts", self.press("nav_choice"))
        self.assertNotIn("₹", page(self.app))


class Details(App):
    step = "details"

    def test_add_edit_and_remove_a_line(self):
        self.press("add_line")
        new = self.app.session_state["ids"][-1]
        self.assertEqual(marker(self.app)["focus"], f"part_{new}")
        self.type(f"part_{new}", "Boot")
        self.app.selectbox(key=f"material_{new}").set_value("metal")
        self.type(f"part_cost_{new}", "₹1,000")
        self.assertIn("Boot", self.press("show_answer"))
        self.press("to_details")
        self.press(f"remove_{new}")
        self.assertEqual(marker(self.app)["focus"], "bill-head")
        self.assertNotIn(new, self.app.session_state["ids"])
        self.assertNotIn("Boot", self.press("show_answer"))

    def test_a_bill_cannot_grow_without_limit(self):
        with patch("estimate.MAX_LINES", 4), patch("session.MAX_LINES", 4), patch("pages.MAX_LINES", 4):
            self.run_app()
            self.assertTrue(self.app.button(key="add_line").disabled)

    def test_problems_stop_the_answer_link_to_their_fields_and_go_when_fixed(self):
        self.type("part_cost_0", "eight thousand")
        self.app.selectbox(key="material_1").set_value("")
        self.assertNotIn("cc-errors", self.run_app())  # not while still typing
        html = self.press("show_answer")
        self.assertEqual(self.at(), "details")
        self.assertEqual(marker(self.app)["focus"], "errors")
        self.assertEqual(marker(self.app)["problems"], "part_cost_0 material_1")
        for field in ("part_cost_0", "material_1"):
            self.assertIn(f'data-field="{field}"', html)
            self.assertIn(f'id="err-{field}"', html)
        self.assertIn("is not a valid amount", html)
        self.assertIn("Bonnet: choose a material", html)
        self.type("part_cost_0", "8000")
        self.assertEqual(marker(self.app)["problems"], "material_1")
        self.app.selectbox(key="material_1").set_value("metal")
        self.assertNotIn("cc-errors", self.run_app())
        self.press("show_answer")
        self.assertEqual(self.at(), "answer")

    def test_paint_material_cannot_exceed_the_paint_charge(self):
        self.type("paint_material_0", "5000")
        self.assertIn("paint material cannot be more than the paint charge", self.press("show_answer"))
        self.assertEqual(marker(self.app)["problems"], "paint_material_0")

    def test_answer_says_which_lines_are_not_counted(self):
        self.type("part_cost_0", "abc")
        self.press("nav_answer")
        self.assertIn("not counted yet", page(self.app))
        self.press("fix_bill")
        self.assertEqual(self.at(), "details")
        self.assertEqual(marker(self.app)["focus"], "errors")

    def test_a_csv_replaces_the_bill_and_the_sample_photo(self):
        self.upload("csv_", "bill.csv", HEADER + b"Front door LH,metal,10000,500,0\n", "text/csv")
        self.assertEqual(self.app.session_state["case"], "Your own car")
        self.assertEqual(self.rows(), [("Front door LH", "metal")])
        self.assertNotIn("in the photo", self.press("show_answer"))  # never compared with a sample photo

    def test_a_csv_problem_links_to_the_uploader(self):
        html = self.upload("csv_", "bill.csv", b"a,b\n1,2\n", "text/csv")
        field = f"csv_{self.app.session_state['version']}"
        self.assertIn("The CSV needs these columns", html)
        self.assertEqual(marker(self.app)["focus"], "errors")
        self.assertIn(f'data-field="{field}"', html)
        self.assertIn(f'id="err-{field}"', html)
        self.assertEqual(len(self.rows()), 4)

    def test_policy_upload_fills_values_that_stay_editable(self):
        html = self.upload("policy_", "policy.pdf", (SAMPLES / "sample_policy.pdf").read_bytes(), "application/pdf")
        self.assertEqual([self.app.number_input(key=k).value for k in ("premium", "deductible", "cc")], [9120, 3500, 1197])
        self.assertIn("Filled in from these lines", html)
        self.assertEqual(marker(self.app)["say"], TEXTS["policy_read"][0])
        self.assertTrue(self.app.toggle(key="zero_dep").value)
        self.toggle("zero_dep", False)
        self.assertFalse(self.app.toggle(key="zero_dep").value)

    def test_a_scanned_policy_says_so(self):
        html = self.upload("policy_", "scan.pdf", (ROOT / "tests/files/blank.pdf").read_bytes(), "application/pdf")
        self.assertIn("looks like a scan", html)
        self.assertEqual(marker(self.app)["focus"], "errors")

    def test_engine_size_updates_the_deductible_and_it_stays_editable(self):
        self.number("cc", 1998)
        self.assertEqual(self.app.number_input(key="deductible").value, 2000)
        self.number("deductible", 3500)
        self.assertIn("₹33,300", self.press("show_answer"))


class Answer(App):
    step = "answer"

    def test_shows_the_first_sample(self):
        self.assertIn("₹35,800", page(self.app))
        self.assertIn("₹11,300", page(self.app))
        self.assertIn("<table", page(self.app))

    def test_samples_reach_different_answers(self):
        self.assertIn("Claim it", page(self.app))
        for case, expected in (("Small scrape", "Pay it yourself"), ("Older SUV", "same item more than once")):
            self.press("nav_photo")
            self.choose("case", case)
            self.assertIn(expected, self.press("work_out"))
        self.assertIn("Engine oil", page(self.app))

    def test_zero_dep_toggle_shows_the_difference_and_says_the_new_totals(self):
        self.assertIn("Insurer pays ₹35,800. You pay ₹11,300.", marker(self.app)["say"])
        self.toggle("zero_dep", True)
        self.assertIn("Zero dep saves you ₹10,300", page(self.app))
        self.assertIn("Insurer pays ₹46,100. You pay ₹1,000.", marker(self.app)["say"])

    def test_policy_rate_overrides_the_default(self):
        self.assertNotIn("your own figure", page(self.app))
        self.press("to_details")
        self.number("rate_plastic", 0)
        self.assertIn("₹43,050", self.press("show_answer"))
        self.assertEqual(page(self.app).count("your own figure"), 2)  # the two plastic parts, and nothing else

    def test_a_deductible_you_type_is_not_credited_to_a_source(self):
        self.assertIn("Source: Tata AIG", page(self.app))
        self.press("to_details")
        self.number("deductible", 5000)
        html = self.press("show_answer")
        self.assertNotIn("Tata AIG", html)
        self.assertIn("India Motor Tariff, GR.27", self.press("to_choice"))

    def test_without_a_premium_the_choice_asks_for_it(self):
        self.press("to_details")
        self.number("premium", 0)
        self.assertIn("Who pays what", self.press("show_answer"))
        self.assertIn("Enter your own-damage premium", self.press("to_choice"))
        self.assertNotIn("cc-years", page(self.app))
        self.press("to_details")
        self.assertEqual(self.at(), "details")


class Safety(App):
    step = "details"

    def test_file_text_is_escaped_in_the_marker_table_and_summary(self):
        self.upload("csv_", "bill.csv", HEADER + f"{NASTY},plastic,8000,0,0\n{NASTY} two,,500,0,0\n".encode(), "text/csv")
        summary = self.press("show_answer")
        answer = self.press("nav_answer")
        for html in (summary, answer):
            self.assertNotIn("<img src=x", html)
            self.assertIn("&lt;img src=x", html)
        self.assertIn(NASTY, marker(self.app)["say"] + unescape(answer))

    def test_an_unexpected_error_gives_a_plain_message_and_is_logged(self):
        with patch("view.words", side_effect=RuntimeError("secret detail")), self.assertLogs(level="ERROR") as logged:
            self.app.run()
        self.assertFalse(self.app.exception)
        self.assertIn(TEXTS["err_unexpected"][0], page(self.app))
        self.assertNotIn("secret detail", page(self.app))
        self.assertIn("secret detail", "\n".join(logged.output))
        self.assertEqual(marker(self.app)["step"], "details")


class Malayalam(App):
    """Every English string the app has must be gone from a Malayalam page, or be marked as English."""

    def visible(self):
        html = re.sub(r'<span lang="en">.*?</span>', "", page(self.app))
        for row in self.app.session_state["ids"]:  # the drawing's description repeats the bill, and cannot mark a language inside it
            name = self.app.session_state[f"part_{row}"]
            html = html.replace(f"{name}: {TEXTS['insurer_pays'][1]}", "")
        texts = [html]
        for kind in ("button", "text_input", "number_input", "selectbox", "multiselect", "toggle", "button_group", "file_uploader", "expander"):
            for element in self.app.get(kind):
                texts.append(getattr(element, "label", "") or "")
                texts.append(getattr(element.proto, "help", "") if hasattr(element, "proto") else "")
                if kind in ("selectbox", "multiselect", "button_group"):
                    texts += [str(getattr(option, "content", option)) for option in element.options if option != "English"]
        return unescape(" ".join(texts))

    def assert_translated(self):
        pairs = [*TEXTS.values(), *MATERIALS.values(), *PART_NAMES.values(), *(pair for word in WORDS for pair in word)]
        english = {en for en, ml in pairs if en != ml and "{" not in en}
        seen = self.visible()
        left = [en for en in english if re.search(rf"(?<![A-Za-z_]){re.escape(en)}(?![A-Za-z_])", seen)]
        self.assertEqual(left, [], f"on the {self.at()} step")

    def test_every_step(self):
        self.choose("lang", "മലയാളം")
        for step in STEPS:
            self.press(f"nav_{step}")
            self.assertEqual(marker(self.app)["lang"], "ml")
            self.assert_translated()

    def test_problems_and_missing_things(self):
        self.choose("lang", "മലയാളം")
        self.press("nav_details")
        self.type("part_cost_0", "abc")
        self.press("show_answer")
        self.assert_translated()
        self.upload("policy_", "policy.pdf", (SAMPLES / "sample_policy.pdf").read_bytes(), "application/pdf")
        self.assert_translated()
        self.press("nav_photo")
        self.choose("case", "Your own car")
        self.assert_translated()
        for step in ("answer", "choice"):
            self.press(f"nav_{step}")
            self.assert_translated()


if __name__ == "__main__":
    unittest.main()
