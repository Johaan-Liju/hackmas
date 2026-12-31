import unittest

from calculator import Line, load_rules
from estimate import find_flags, read_csv

RULES = load_rules()
HEADER = "part,material,part_cost,labour,paint,paint_material\n"


def flags(*lines):
    return [(f.kind, f.parts) for f in find_flags(lines, RULES)]


class ReadCsv(unittest.TestCase):
    def test_reads_rupee_signs_commas_and_blanks(self):
        data = (HEADER + 'Bumper, Plastic ,"₹8,000",,Rs. 400,\nDoor,metal,1,2,300,120\n').encode("utf-8-sig")
        self.assertEqual(read_csv(data, RULES), [Line("Bumper", "plastic", 8000, 0, 400, None),
                                                 Line("Door", "metal", 1, 2, 300, 120)])

    def test_paint_material_column_is_optional(self):
        self.assertEqual(read_csv(b"Part,Material,Part Cost,Labour,Paint\nHood,metal,5,0,0\n", RULES),
                         [Line("Hood", "metal", 5, 0, 0, None)])

    def test_skips_empty_rows(self):
        self.assertEqual(read_csv((HEADER + ",,,,,\n").encode(), RULES), [])

    def test_problems_name_the_row_or_column(self):
        for text, message in ((b"part,material\nx,metal\n", "part_cost"),
                              ((HEADER + "Hood,metal,abc,0,0,\n").encode(), "Row 2.*abc"),
                              ((HEADER + "Hood,metal,-5,0,0,\n").encode(), "Row 2"),
                              ((HEADER + "Hood,metal,nan,0,0,\n").encode(), "Row 2"),
                              ((HEADER + "Hood,wood,5,0,0,\n").encode(), "Row 2.*wood"),
                              (b"\xff\xfe\x00\x01", "CSV"), (b"", "part")):
            with self.subTest(text), self.assertRaisesRegex(ValueError, message):
                read_csv(text, RULES)


class Flags(unittest.TestCase):
    def test_duplicate_ignores_case_and_word_order(self):
        self.assertEqual(flags(Line("Front door LH", "metal", 1, 0, 0), Line("door lh  FRONT", "metal", 1, 0, 0)),
                         [("duplicate", ("Front door LH", "door lh  FRONT"))])

    def test_left_and_right_are_not_duplicates(self):
        self.assertEqual(flags(Line("Lamp LH", "plastic", 1, 0, 0), Line("Lamp RH", "plastic", 1, 0, 0)), [])

    def test_consumables_and_non_accident_items(self):
        self.assertEqual(flags(Line("Engine Oil 4L", "metal", 1, 0, 0), Line("Teflon coating", "", 0, 9, 0)),
                         [("consumable", ("Engine Oil 4L",)), ("not_accident", ("Teflon coating",))])

    def test_words_match_whole_words_only(self):
        self.assertEqual(flags(Line("Donut trim", "plastic", 1, 0, 0), Line("Eclipse badge", "plastic", 1, 0, 0)), [])

    def test_paint_on_glass(self):
        self.assertEqual(flags(Line("Windshield", "glass", 1, 0, 500)), [("odd_paint", ("Windshield",))])

    def test_ordinary_estimate_has_no_flags(self):
        self.assertEqual(flags(Line("Bonnet", "metal", 1, 1, 1), Line("Grille", "plastic", 1, 0, 0)), [])


if __name__ == "__main__":
    unittest.main()
