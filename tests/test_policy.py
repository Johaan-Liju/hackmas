import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from calculator import load_rules
from errors import InputError
from policy import find_values, read_pdf

TODAY = date(2026, 12, 31)


def values(text):
    return {k: v.value for k, v in find_values(text, load_rules(), TODAY).items()}


class FindValues(unittest.TestCase):
    def test_sample_policy_pdf(self):
        text = read_pdf((Path(__file__).parent.parent / "samples/sample_policy.pdf").read_bytes())
        self.assertEqual(values(text), {"age": 46, "cc": 1197, "premium": 9120, "ncb": 25, "deductible": 3500,
                                        "zero_dep": True, "ncb_protected": False})

    def test_other_common_wordings(self):
        self.assertEqual(values("Nil Dep Cover Yes 1,250.00\nNCB Protect Cover N/A\nNCB: 50 %\n1498 CC\nCompulsory Excess ₹ 1000"),
                         {"zero_dep": True, "ncb_protected": False, "ncb": 50, "cc": 1498, "deductible": 1000})

    def test_add_on_listed_but_not_taken(self):
        for line in ("Zero Depreciation: No", "Bumper to bumper - not covered", "Depreciation waiver 0.00"):
            with self.subTest(line):
                self.assertEqual(values(line), {"zero_dep": False})

    def test_claim_count_is_not_read_as_no(self):
        self.assertEqual(values("Zero Depreciation (No. of claims: 2) Yes"), {"zero_dep": True})

    def test_discounted_premium_is_not_used(self):
        self.assertEqual(values("Total Own Damage Premium 6,840.00"), {})

    def test_impossible_values_are_ignored(self):
        self.assertEqual(values("NCB 30%\nCC 99999\nDate of registration 45/13/2020\nDate of registration 01/01/2030"), {})

    def test_part_month_counts_as_a_full_month(self):
        self.assertEqual(values("Registration date: 21/06/2026"), {"age": 7})
        self.assertEqual(values("Registration date: 30/06/2026"), {"age": 7})
        self.assertEqual(values("Registration date: 31-12-2025"), {"age": 12})

    def test_source_line_is_kept_for_checking(self):
        found = find_values("Page 1\nNCB   20%\n", load_rules(), TODAY)
        self.assertEqual(found["ncb"].source, "NCB   20%")


class ReadPdf(unittest.TestCase):
    def rejected(self, data):
        with self.assertLogs("policy", "WARNING") as logs, self.assertRaises(InputError) as raised:
            read_pdf(data)
        self.assertEqual(len(logs.output), 1)
        return raised.exception.key, logs.output[0]

    def test_not_a_pdf(self):
        key, log = self.rejected(b"hello my secret")
        self.assertEqual(key, "err_pdf_unreadable")
        self.assertIn("PdfminerException", log)
        self.assertNotIn("secret", log)

    def test_password_and_scanned_files_have_their_own_message(self):
        folder = Path(__file__).parent / "files"
        for name, key in (("locked.pdf", "err_pdf_password"), ("blank.pdf", "err_pdf_scan")):
            with self.subTest(name):
                self.assertEqual(self.rejected((folder / name).read_bytes())[0], key)

    def test_anything_pdfminer_raises_on_a_damaged_page_is_caught(self):
        with mock.patch("pdfplumber.open", side_effect=KeyError("secret")):
            key, log = self.rejected(b"")
        self.assertEqual(key, "err_pdf_unreadable")
        self.assertIn("KeyError", log)
        self.assertNotIn("secret", log)


if __name__ == "__main__":
    unittest.main()
