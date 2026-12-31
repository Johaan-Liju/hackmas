import io
import unittest

from PIL import Image

from calculator import Line, assess, claim_or_pay, load_rules
from estimate import Flag
from view import assumptions, car, choice_chart, credit, errors, garage_notes, mark, marker, photo, plates, table, words

RULES = load_rules()
NASTY = '<img src=x onerror=alert(1)>'


class View(unittest.TestCase):
    def claim(self, *lines, zero_dep=False):
        return assess(lines, 30, zero_dep, 1000, RULES)

    def table(self, claim, deductible=1000, rules=RULES, lang="en"):
        return table(claim, 30, False, deductible, rules, lang)

    def picture(self, marked, lang="en"):
        data = io.BytesIO()
        Image.new("RGB", (600, 400)).save(data, "JPEG")
        return photo(data.getvalue(), {"Bumper": (.1, .5, .25, .4), "Door": (0, 0, 1, 1)}, marked, lang)

    def test_file_text_is_never_treated_as_html(self):
        c = self.claim(Line(NASTY, "plastic", 8000, 0, 0))
        for html in (self.table(c), self.table(c, lang="ml"), garage_notes([Flag("duplicate", (NASTY,))], "en"),
                     garage_notes([Flag("duplicate", (NASTY,))], "ml"), car(c.lines, "en"), marker(say=NASTY), mark(NASTY, [NASTY], "ml")):
            self.assertNotIn("<img src=x", html)

    def test_table_shows_each_line_the_rule_and_the_totals(self):
        html = self.table(self.claim(Line("Front bumper", "plastic", 8000, 1000, 4000)))
        for piece in ("Front bumper", "₹8,500", "₹4,500", "50% × ₹8,000 = ₹4,000", "Deductible", "₹7,500", "₹5,500"):
            self.assertIn(piece, html)

    def test_table_has_headers_for_rows_and_columns_and_names_each_reason(self):
        html = self.table(self.claim(Line("Bonnet", "metal", 100, 0, 0), Line("Boot", "metal", 100, 0, 0)))
        self.assertIn("<caption", html)
        self.assertEqual(html.count('<th scope="col">'), 3)
        self.assertEqual(html.count('<th scope="row">'), 4)  # two parts, the deductible and the total
        self.assertIn('<span class="cc-vh"> Boot</span></summary>', html)
        self.assertEqual(html.count("<details open>"), 1)

    def test_each_deduction_links_to_its_source(self):
        c = self.claim(Line("Front bumper", "plastic", 8000, 1000, 4000))
        html = self.table(c)
        for kind in ("parts", "paint", "deductible"):
            self.assertIn(f'href="{RULES["sources"][kind][1]}" target="_blank"', html)
        self.assertIn("(opens in a new tab)", html)
        self.assertNotIn(RULES["sources"]["deductible"][1], self.table(c, 5000, {**RULES, "changed": {"deductible"}}))

    def test_names_that_stay_english_are_marked_on_a_malayalam_page_only(self):
        c = self.claim(Line("Bonnet", "metal", 100, 0, 0))
        self.assertIn('<span lang="en">Bonnet</span>', self.table(c, lang="ml"))
        self.assertIn('<span lang="en">India Motor Tariff, GR.9</span>', self.table(c, lang="ml"))
        self.assertNotIn('<span lang="en">', self.table(c))
        self.assertEqual(mark("ബമ്പർ", ["ബമ്പർ"], "ml"), "ബമ്പർ")
        self.assertIn('<span lang="en">Ryanandlenny</span>', credit("Ryanandlenny", "https://example.org", "CC BY 3.0", "ml"))

    def test_photo_shows_a_box_only_for_parts_still_marked(self):
        html = self.picture(["Bumper", "Light"])
        self.assertIn("left:10.0%;top:50.0%;width:25.0%;height:40.0%", html)
        self.assertEqual(html.count('class="cc-mark'), 1)
        self.assertIn("aspect-ratio:600/400", html)
        self.assertIn('alt="Photo of the car. Marked as damaged: Bumper, Light"', html)
        self.assertIn("No part is marked", self.picture([]))
        self.assertIn("<b>ബമ്പർ</b>", self.picture(["Bumper"], "ml"))

    def test_the_drawing_is_described(self):
        self.assertIn("No part is painted", car([], "en"))
        self.assertIn("Bonnet: Insurer pays", car(self.claim(Line("Bonnet", "metal", 100, 0, 0)).lines, "en"))

    def test_plates_carry_both_totals(self):
        html = plates(self.claim(Line("Bonnet", "metal", 10000, 0, 0)), "en")
        self.assertIn("₹7,500", html)
        self.assertIn("₹2,500", html)

    def test_chart_shows_every_renewal(self):
        html = choice_chart(claim_or_pay(35800, 25, 9000, False, RULES), "en")
        for piece in ("₹35,800", "₹9,450", "Renewal 5", "You lose ₹3,150", "0% instead of 35%", "<ol"):
            self.assertIn(piece, html)

    def test_chart_says_so_when_a_renewal_loses_nothing(self):
        html = choice_chart(claim_or_pay(35800, 25, 9000, True, RULES), "en")
        self.assertIn("50% either way", html)
        self.assertNotIn("50% instead of 50%", html)
        self.assertNotIn('class="gone" style="height:0%"', html)

    def test_assumptions_with_a_figure_of_your_own_have_no_link(self):
        self.assertNotIn("<a ", assumptions(["Note."], ("your own figure", None), "en"))

    def test_summary_links_each_problem_to_its_field(self):
        html = errors([("part_cost_3", "Type a number")], "en")
        self.assertIn('<a href="#" data-field="part_cost_3">Type a number</a>', html)

    def test_word_meanings_are_a_list(self):
        self.assertIn("<dl><dt>Zero dep</dt><dd>", words("en"))


if __name__ == "__main__":
    unittest.main()
