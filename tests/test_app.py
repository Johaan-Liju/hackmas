import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def page(app):
    text = [e.value for kind in ("markdown", "caption", "warning", "info", "error", "subheader") for e in app.get(kind)]
    return " ".join(text + [e.proto.body for e in app.get("html")])


class App(unittest.TestCase):
    def setUp(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        self.app = AppTest.from_file("../app.py", default_timeout=30).run()

    def choose(self, key, value):
        next(b for b in self.app.get("button_group") if b.key == key).set_value(value).run()
        self.assertFalse(self.app.exception)
        return page(self.app)

    def upload(self, label, name, data, kind):
        next(u for u in self.app.get("file_uploader") if u.label.startswith(label)).set_value((name, data, kind)).run()
        self.assertFalse(self.app.exception)

    def test_opens_on_the_first_sample_with_the_disclaimer(self):
        self.assertFalse(self.app.exception)
        self.assertIn("not an official claim assessment", page(self.app))
        self.assertIn("₹35,800", page(self.app))

    def test_samples_reach_different_answers(self):
        self.assertIn("Claim it", page(self.app))
        self.assertIn("Pay it yourself", self.choose("case", "Small scrape"))
        third = self.choose("case", "Older SUV")
        self.assertIn("same item more than once", third)
        self.assertIn("Engine oil", third)

    def test_zero_dep_toggle_shows_the_difference(self):
        self.app.toggle(key="zero_dep").set_value(True).run()
        self.assertIn("Zero dep saves you ₹10,300", page(self.app))
        self.assertIn("₹46,100", page(self.app))

    def test_malayalam(self):
        self.assertIn("ക്ലെയിം ചെയ്യുക", self.choose("lang", "മലയാളം"))

    def test_engine_size_updates_the_deductible_and_it_stays_editable(self):
        self.app.number_input(key="cc").set_value(1998).run()
        self.assertEqual(self.app.number_input(key="deductible").value, 2000)
        self.app.number_input(key="deductible").set_value(3500).run()
        self.assertIn("₹33,300", page(self.app))

    def test_policy_upload_fills_values_that_stay_editable(self):
        pdf = (Path(__file__).parent.parent / "samples/sample_policy.pdf").read_bytes()
        self.upload("Fill this in from your policy", "policy.pdf", pdf, "application/pdf")
        self.assertEqual([self.app.number_input(key=k).value for k in ("premium", "deductible", "cc")], [9120, 3500, 1197])
        self.assertTrue(self.app.toggle(key="zero_dep").value)
        self.app.toggle(key="zero_dep").set_value(False).run()
        self.assertFalse(self.app.toggle(key="zero_dep").value)

    def test_works_without_an_api_key(self):
        self.assertIn("Everything else works without one", self.choose("view", "Edit the bill"))

    def test_photo_parts_need_a_tick_every_time(self):
        def ask(*parts):
            with patch("photo.suggest_parts", return_value=list(parts)):
                self.button("Suggest parts").click().run()
            self.assertFalse(self.app.exception)
            return self.app.checkbox

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}):
            self.choose("view", "Edit the bill")
            self.upload("Photo of the damage", "car.jpg", b"x", "image/jpeg")
            ask(("Grille", "plastic"), ("Fender LH", "metal"))[0].check().run()
            boxes = ask(("Mirror RH", "plastic"), ("Roof", "metal"))
            self.assertEqual([b.value for b in boxes], [False, False])
            boxes[1].check().run()
            self.button("Add ticked parts to the table").click().run()
        self.assertFalse(self.app.exception)
        parts = list(self.app.session_state["table"]["part"])
        self.assertEqual(parts[-2:], ["Headlamp LH", "Roof"])

    def button(self, label):
        return next(b for b in self.app.button if b.label == label)

    def test_policy_rate_overrides_the_default(self):
        self.assertNotIn("your own figure", page(self.app))
        self.app.number_input(key="rate_plastic").set_value(0).run()
        self.assertIn("₹43,050", page(self.app))
        self.assertEqual(page(self.app).count("your own figure"), 2)  # the two plastic parts, and nothing else

    def test_a_deductible_you_type_is_not_credited_to_a_source(self):
        self.assertIn("Source: Tata AIG", page(self.app))
        self.app.number_input(key="deductible").set_value(5000).run()
        self.assertNotIn("Source: Tata AIG", page(self.app))
        self.assertIn("Source: India Motor Tariff, GR.27", page(self.app))

    def test_your_own_bill_starts_empty_and_takes_a_csv(self):
        self.assertIn("Add your repair bill", self.choose("case", "Your own bill"))
        self.upload("Or upload", "bill.csv", b"part,material,part_cost,labour,paint\nBonnet,metal,10000,500,0\n", "text/csv")
        self.assertIn("Bonnet", page(self.app))
        self.assertIn("Enter your own-damage premium", page(self.app))
        self.assertEqual(self.app.session_state["view"], "Who pays")

    def test_table_edits_survive_closing_the_table(self):
        self.choose("view", "Edit the bill")
        edited = self.app.session_state["edited"].copy()
        edited.loc[0, "part_cost"] = 9000.0
        self.app.session_state["edited"] = edited  # the test tool cannot type into the table widget
        with patch("streamlit.data_editor", return_value=edited):
            self.app.run()
            self.assertIn("₹9,000", self.choose("view", "Who pays"))


if __name__ == "__main__":
    unittest.main()
