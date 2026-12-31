import re
import string
import unittest
from decimal import Decimal
from pathlib import Path

from calculator import Line, assess, claim_or_pay, load_rules
from errors import InputError
from estimate import Flag, materials
from photo import PARTS
from strings import MATERIALS, PART_NAMES, TEXTS, WORDS
from texts import explain_flag, explain_line, problem, rupees, verdict

RULES = load_rules()
# every (English, Malayalam) pair in strings.py, by name
PAIRS = {**TEXTS, **{f"material {k}": v for k, v in MATERIALS.items()}, **{f"part {k}": v for k, v in PART_NAMES.items()},
         **{f"word {word[0]} {i}": pair for word, meaning in WORDS for i, pair in enumerate((word, meaning))}}


def steps(line, lang="en", zero_dep=False, rules=RULES):
    return explain_line(assess([line], 30, zero_dep, 0, rules).lines[0], 30, zero_dep, rules, lang)


def explain(line, lang="en", zero_dep=False, rules=RULES):
    return " ".join(text for text, _ in steps(line, lang, zero_dep, rules))


class Rupees(unittest.TestCase):
    def test_indian_grouping_and_paise(self):
        cases = {0: "₹0", 999: "₹999", 1000: "₹1,000", 123456: "₹1,23,456", 12345678: "₹1,23,45,678",
                 Decimal("1000.50"): "₹1,000.50", -2500: "−₹2,500"}
        self.assertEqual({k: rupees(k) for k in cases}, cases)


class Languages(unittest.TestCase):
    def test_both_languages_use_the_same_values(self):
        fields = lambda text: sorted({f for _, f, _, _ in string.Formatter().parse(text) if f})
        for key, (en, ml) in PAIRS.items():
            with self.subTest(key):
                self.assertTrue(en and ml)
                self.assertEqual(fields(en), fields(ml))

    def test_english_is_not_left_in_the_malayalam(self):
        same = {key for key, (en, ml) in PAIRS.items() if en == ml}
        self.assertEqual(same - {"rate", "verdict_line", "upload_for"}, set())

    def test_every_material_and_part_has_a_name(self):
        self.assertEqual(set(MATERIALS), set(materials(RULES)))
        self.assertEqual(set(PART_NAMES), set(PARTS))

    def test_every_error_key_in_the_code_exists(self):
        code = "".join(f.read_text(encoding="utf-8") for f in Path(__file__).parent.parent.glob("*.py") if f.name != "strings.py")
        used = set(re.findall(r'"(err_\w+)"', code))
        self.assertGreater(len(used), 10)
        self.assertEqual(used - set(TEXTS), set())

    def test_never_accuses_anyone(self):
        self.assertNotIn("fraud", str(TEXTS).lower())


class Problem(unittest.TestCase):
    def test_a_problem_inside_another_is_in_the_same_language(self):
        error = InputError("err_csv_row", row=3, problem=InputError("err_amount", text="abc"))
        self.assertEqual(problem(error, "en"), str(error))
        self.assertIn("'abc' is not a valid amount", str(error))
        said = problem(error, "ml")
        self.assertTrue(said.startswith("വരി 3: 'abc'"))
        self.assertNotIn("valid", said)


class ExplainLine(unittest.TestCase):
    bumper = Line("Front bumper", "plastic", 8000, 1000, 4000)

    def test_shows_rule_and_arithmetic_in_both_languages(self):
        for lang in ("en", "ml"):
            text = explain(self.bumper, lang)
            for piece in ("50% × ₹8,000 = ₹4,000", "25% × ₹4,000 = ₹1,000", "50% × ₹1,000 = ₹500",
                          "₹13,000 − ₹4,000 − ₹500 = ₹8,500"):
                with self.subTest(lang=lang, piece=piece):
                    self.assertIn(piece, text)

    def test_metal_mentions_car_age(self):
        self.assertIn("2 years 6 months", explain(Line("Bonnet", "metal", 100, 0, 0)))

    def test_zero_dep_says_the_cut_is_covered(self):
        text = explain(self.bumper, zero_dep=True)
        self.assertIn("Zero dep covers", text)
        self.assertIn("₹13,000 − ₹0 − ₹0 = ₹13,000", text)

    def test_zero_dep_exclusion_is_explained(self):
        rules = {**RULES, "zero_dep": {"not_covered": ["tyre"]}}
        self.assertIn("leaves out", explain(Line("Tyre", "tyre", 100, 0, 0), zero_dep=True, rules=rules))

    def test_every_rate_links_to_its_source(self):
        names = [source and source[0] for _, source in steps(self.bumper)]
        self.assertEqual(names, ["Source: India Motor Tariff, GR.9", None, "Source: Digit policy wording", "Source: Digit policy wording", None])
        self.assertTrue(all(source[1].startswith("https://") for _, source in steps(self.bumper) if source))

    def test_a_changed_rate_is_not_credited_to_the_source(self):
        rules = {**RULES, "changed": {"plastic", "material_share"}}
        own = ("This is your own figure, not the usual one.", None)
        sources = [source for _, source in steps(self.bumper, rules=rules)]
        self.assertEqual([sources[0], sources[2]], [own, own])
        self.assertEqual(sources[3][0], "Source: Digit policy wording")


class Verdict(unittest.TestCase):
    def test_each_outcome(self):
        for payout, premium, start in ((35800, 9000, "Claim it"), (4700, 12000, "Pay it yourself"),
                                       (0, 9000, "No payout"), (10500, 10000, "It is about even")):
            with self.subTest(start):
                self.assertTrue(verdict(claim_or_pay(payout, 25, premium, False, RULES), "en")[0].startswith(start))


class ExplainFlag(unittest.TestCase):
    def test_every_kind_asks_the_garage(self):
        for kind in ("duplicate", "consumable", "not_accident", "odd_paint"):
            self.assertIn("ask your garage", explain_flag(Flag(kind, ("A", "B")), "en").lower())

    def test_photo_parts_are_named_in_the_page_language_and_bill_names_stay(self):
        self.assertTrue(explain_flag(Flag("not_billed", ("Door", "Light")), "ml").startswith("ഡോർ, ലൈറ്റ്:"))
        self.assertTrue(explain_flag(Flag("not_marked", ("Door",)), "ml").startswith("Door:"))


if __name__ == "__main__":
    unittest.main()
