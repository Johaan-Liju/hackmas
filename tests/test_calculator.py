import os
import subprocess
import sys
import tomllib
import unittest
from decimal import Decimal
from pathlib import Path

from calculator import Line, assess, claim_or_pay, default_deductible, load_rules, metal_rate
from errors import InputError

RULES = load_rules()
BUMPER = Line("Front bumper", "plastic", 8000, 1000, 4000)
BONNET = Line("Bonnet", "metal", 12000, 1500, 6000)
GLASS = Line("Windshield", "glass", 7000, 800, 0)
ROOT = Path(__file__).resolve().parents[1]


def claim(*lines, age=30, zero_dep=False, deductible=1000, rules=RULES):
    return assess(lines, age, zero_dep, deductible, rules)


class MetalRate(unittest.TestCase):
    def test_each_age_limit_is_inclusive(self):
        expected = {0: 0, 6: 0, 7: 5, 12: 5, 13: 10, 24: 10, 25: 15, 36: 15, 37: 25,
                    48: 25, 49: 35, 60: 35, 61: 40, 120: 40, 121: 50, 300: 50}
        self.assertEqual({m: metal_rate(m, RULES) for m in expected}, expected)


class Deductible(unittest.TestCase):
    def test_changes_above_1500_cc(self):
        self.assertEqual([default_deductible(cc, RULES) for cc in (1197, 1500, 1501)], [1000, 1000, 2000])

    def test_taken_once_per_claim(self):
        c = claim(BUMPER, BONNET, GLASS)
        self.assertEqual(sum(l.insurer_pays for l in c.lines) - c.insurer_pays, 1000)

    def test_payout_never_goes_below_zero(self):
        c = claim(Line("Clip panel", "metal", 600, 0, 0), age=3)
        self.assertEqual((c.insurer_pays, c.you_pay, c.deductible), (0, 600, 600))


class Depreciation(unittest.TestCase):
    def test_rate_for_every_non_metal_material(self):
        for material, cut in {"plastic": 500, "rubber": 500, "nylon": 500, "tyre": 500, "tube": 500,
                              "battery": 500, "airbag": 500, "fibreglass": 300, "glass": 0}.items():
            with self.subTest(material):
                self.assertEqual(claim(Line("x", material, 1000, 0, 0)).lines[0].part_cut, cut)

    def test_labour_is_never_cut(self):
        self.assertEqual(claim(Line("Refit", "", 0, 2500, 0)).lines[0].insurer_pays, 2500)

    def test_paint_uses_quarter_of_charge_when_not_split(self):
        l = claim(BUMPER).lines[0]
        self.assertEqual((l.paint_material, l.paint_cut), (1000, 500))

    def test_paint_uses_split_when_bill_shows_it(self):
        l = claim(Line("Door", "metal", 0, 0, 4000, paint_material=1800)).lines[0]
        self.assertEqual((l.paint_material, l.paint_cut), (1800, 900))

    def test_paint_split_of_zero_is_respected(self):
        self.assertEqual(claim(Line("Door", "metal", 0, 0, 4000, paint_material=0)).lines[0].paint_cut, 0)


class WholeClaim(unittest.TestCase):
    def test_worked_example(self):
        c = claim(BUMPER, BONNET, GLASS)
        self.assertEqual([(l.insurer_pays, l.you_pay) for l in c.lines], [(8500, 4500), (16950, 2550), (7800, 0)])
        self.assertEqual((c.total, c.insurer_pays, c.you_pay), (40300, 32250, 8050))

    def test_zero_dep_leaves_only_the_deductible(self):
        c = claim(BUMPER, BONNET, GLASS, zero_dep=True)
        self.assertEqual((c.insurer_pays, c.you_pay), (39300, 1000))

    def test_zero_dep_skips_materials_the_policy_leaves_out(self):
        rules = {**RULES, "zero_dep": {"not_covered": ["tyre"]}}
        c = claim(Line("Tyre", "tyre", 6000, 0, 0), BUMPER, zero_dep=True, rules=rules)
        self.assertEqual([l.part_cut for l in c.lines], [3000, 0])

    def test_paise_add_up_exactly(self):
        c = claim(Line("Trim", "plastic", 333.33, 0.1, 99.99), Line("Rail", "metal", 777.77, 0.2, 11.11))
        self.assertEqual(c.insurer_pays + c.you_pay, c.total)
        self.assertEqual(c.total, Decimal("1222.50"))

    def test_empty_estimate(self):
        self.assertEqual((claim().total, claim().insurer_pays, claim().you_pay), (0, 0, 0))


class Rules(unittest.TestCase):
    def test_the_file_is_read_once(self):
        self.assertIs(load_rules(), load_rules())

    def test_editing_a_rate_in_the_file_changes_the_amounts(self):
        text = (ROOT / "rules.toml").read_text(encoding="utf-8")
        edited = tomllib.loads(text.replace("plastic = 50", "plastic = 40"))
        before, after = claim(BUMPER), claim(BUMPER, rules=edited)
        self.assertEqual((before.insurer_pays, before.you_pay), (7500, 5500))
        self.assertEqual((after.insurer_pays, after.you_pay), (8300, 4700))


class NoAI(unittest.TestCase):
    def test_money_runs_without_ai_network_or_api_key(self):
        code = """
import sys
from calculator import Line, assess, claim_or_pay, load_rules
rules = load_rules()
claim = assess([Line("Bumper", "plastic", 8000, 1000, 4000)], 30, False, 1000, rules)
claim_or_pay(claim.insurer_pays, 20, 10000, False, rules)
banned = ["onnxruntime", "photo", "requests", "urllib.request", "socket", "http.client"]
print([m for m in banned if m in sys.modules])
"""
        env = {k: v for k, v in os.environ.items() if "KEY" not in k.upper() and "TOKEN" not in k.upper()}
        # -S: a startup hook on some machines (pip's certificate patch) loads socket and urllib before any of our code
        run = subprocess.run([sys.executable, "-S", "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual((run.returncode, run.stdout.strip()), (0, "[]"), run.stderr)


class BadInput(unittest.TestCase):
    def test_each_problem_has_its_key_and_the_part_name(self):
        for key, line in (("err_no_material", Line("Door", "wood", 100, 0, 0)), ("err_no_material", Line("Door", "", 100, 0, 0)),
                          ("err_negative", Line("Door", "metal", -1, 0, 0)), ("err_negative", Line("Door", "metal", float("nan"), 0, 0)),
                          ("err_paint_split", Line("Door", "metal", 0, 0, 100, paint_material=101))):
            with self.subTest(line), self.assertRaisesRegex(InputError, "Door") as raised:
                claim(line)
            self.assertEqual(raised.exception.key, key)


class ClaimOrPay(unittest.TestCase):
    def choose(self, ncb, protected=False, payout=10000):
        return claim_or_pay(payout, ncb, 10000, protected, RULES)

    def test_yearly_discounts_with_and_without_a_claim(self):
        years = self.choose(20).years
        self.assertEqual([y.no_claim for y in years], [25, 35, 45, 50, 50])
        self.assertEqual([y.claim for y in years], [0, 20, 25, 35, 45])

    def test_discount_lost_from_every_slab(self):
        lost = {ncb: self.choose(ncb).ncb_lost for ncb in (0, 20, 25, 35, 45, 50)}
        self.assertEqual(lost, {0: 5000, 20: 8000, 25: 10500, 35: 12000, 45: 12500, 50: 12500})

    def test_protection_keeps_the_slab_but_does_not_step_up(self):
        c = self.choose(20, protected=True)
        self.assertEqual([y.claim for y in c.years], [20, 25, 35, 45, 50])
        self.assertEqual((c.ncb_lost, self.choose(50, protected=True).ncb_lost), (3000, 0))

    def test_gain_is_payout_minus_discount_lost(self):
        self.assertEqual((self.choose(20).gain, self.choose(50).gain), (2000, -2500))

    def test_unknown_slab_rejected(self):
        with self.assertRaisesRegex(InputError, "0, 20, 25, 35, 45, 50"):
            self.choose(30)


if __name__ == "__main__":
    unittest.main()
