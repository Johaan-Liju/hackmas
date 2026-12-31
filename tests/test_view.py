import unittest

from calculator import Line, assess, claim_or_pay, load_rules
from estimate import Flag
from view import bill, choice_chart, garage_notes, plates

RULES = load_rules()
NASTY = '<img src=x onerror=alert(1)>'


class View(unittest.TestCase):
    def claim(self, *lines, zero_dep=False):
        return assess(lines, 30, zero_dep, 1000, RULES)

    def test_file_text_is_never_treated_as_html(self):
        c = self.claim(Line(NASTY, "plastic", 8000, 0, 0))
        self.assertNotIn("<img", bill(c, 30, False, 1000, RULES, "en"))
        self.assertNotIn("<img", garage_notes([Flag("duplicate", (NASTY,))], "en"))

    def test_bill_shows_each_line_the_rule_and_the_totals(self):
        html = bill(self.claim(Line("Front bumper", "plastic", 8000, 1000, 4000)), 30, False, 1000, RULES, "en")
        for piece in ("Front bumper", "₹8,500", "₹4,500", "50% × ₹8,000 = ₹4,000", "Deductible", "₹7,500", "₹5,500"):
            self.assertIn(piece, html)

    def test_each_deduction_links_to_its_source(self):
        c = self.claim(Line("Front bumper", "plastic", 8000, 1000, 4000))
        html = bill(c, 30, False, 1000, RULES, "en")
        for kind in ("parts", "paint", "deductible"):
            self.assertIn(f'href="{RULES["sources"][kind][1]}" target="_blank"', html)
        self.assertNotIn(RULES["sources"]["deductible"][1], bill(c, 30, False, 5000, {**RULES, "changed": {"deductible"}}, "en"))

    def test_plates_carry_both_totals(self):
        html = plates(self.claim(Line("Bonnet", "metal", 10000, 0, 0)), "en")
        self.assertIn("₹7,500", html)
        self.assertIn("₹2,500", html)

    def test_chart_shows_every_renewal(self):
        html = choice_chart(claim_or_pay(35800, 25, 9000, False, RULES), "en")
        for piece in ("₹35,800", "₹9,450", "Renewal 5", "₹3,150", "0% instead of 35%"):
            self.assertIn(piece, html)

    def test_chart_says_so_when_a_renewal_loses_nothing(self):
        html = choice_chart(claim_or_pay(35800, 25, 9000, True, RULES), "en")
        self.assertIn("50% either way", html)
        self.assertNotIn("50% instead of 50%", html)
        self.assertNotIn('class="gone" style="height:0%"', html)


if __name__ == "__main__":
    unittest.main()
