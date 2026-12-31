import unittest

from calculator import Line, load_rules
from errors import InputError
from estimate import COLUMNS, MAX_LINES, find_flags, match_photo, read_amount, read_bill, read_csv

RULES = load_rules()
HEADER = "part,material,part_cost,labour,paint,paint_material\n"


def flags(*lines):
    return [(f.kind, f.parts) for f in find_flags(lines, RULES)]


def row(*values, id=0):
    return {**dict.fromkeys(COLUMNS, ""), **dict(zip(COLUMNS, values)), "id": id}


def bill(*rows):
    lines, problems = read_bill(rows, RULES, "Line {}".format)
    return lines, [(p.field, p.error.key) for p in problems]


class ReadAmount(unittest.TestCase):
    def test_reads_rupee_signs_commas_spaces_and_blanks(self):
        self.assertEqual([read_amount(t) for t in ("₹8,000", "Rs. 400", "rs 1 200.50", "", "  ")], [8000, 400, 1200.5, 0, 0])

    def test_rejects_what_is_not_an_amount_and_shows_it_as_typed(self):
        for text in ("abc", "-5", "nan", "inf", "1e30", "12..5"):
            with self.subTest(text), self.assertRaises(InputError) as raised:
                read_amount(text)
            self.assertEqual((raised.exception.key, raised.exception.values["text"]), ("err_amount", text))


class ReadCsv(unittest.TestCase):
    def read(self, text):
        return [tuple(r[c] for c in COLUMNS) for r in read_csv(text.encode("utf-8-sig"), RULES)]

    def rejected(self, data):
        with self.assertLogs("estimate", "WARNING") as logs, self.assertRaises(InputError) as raised:
            read_csv(data, RULES)
        self.assertEqual(len(logs.output), 1)
        return raised.exception, logs.output[0]

    def test_keeps_cells_as_typed_but_strips_them_and_lowers_the_material(self):
        self.assertEqual(self.read(HEADER + 'Bumper, Plastic ,"₹8,000",,Rs. 400,\nDoor,metal,1,2,300,120\n'),
                         [("Bumper", "plastic", "₹8,000", "", "Rs. 400", ""), ("Door", "metal", "1", "2", "300", "120")])

    def test_paint_material_column_is_optional(self):
        self.assertEqual(self.read("Part,Material,Part Cost,Labour,Paint\nHood,metal,5,0,0\n"), [("Hood", "metal", "5", "0", "0", "")])

    def test_skips_empty_rows(self):
        self.assertEqual(self.read(HEADER + ",,,,,\n"), [])

    def test_a_cost_with_no_material_is_left_for_the_form(self):
        self.assertEqual(self.read(HEADER + "Hood,,5,0,0,\n"), [("Hood", "", "5", "0", "0", "")])

    def test_file_problems(self):
        for data, key, cause in ((b"part,material\nx,metal\n", "err_csv_columns", "InputError"),
                                 (b"", "err_csv_columns", "InputError"),
                                 (b"\xff\xfe\x00\x01", "err_csv_unreadable", "UnicodeDecodeError"),
                                 ((HEADER + "x" * 200_000).encode(), "err_csv_unreadable", "Error")):
            with self.subTest(key=key, cause=cause):
                error, log = self.rejected(data)
                self.assertEqual(error.key, key)
                self.assertIn(cause, log)
        self.assertIn("part_cost", str(self.rejected(b"part,material\n")[0]))

    def test_row_problems_name_the_row_and_keep_the_file_out_of_the_log(self):
        for cells, inner, shown in (("Secret,metal,abc,0,0,", "err_amount", "abc"), ("Secret,metal,-5,0,0,", "err_amount", "-5"),
                                    ("Secret,metal,0,0,0,nan", "err_amount", "nan"), ("Secret,wood,5,0,0,", "err_material", "wood")):
            with self.subTest(cells):
                error, log = self.rejected((HEADER + cells + "\n").encode())
                self.assertEqual((error.key, error.values["row"], error.values["problem"].key), ("err_csv_row", 2, inner))
                self.assertIn(shown, str(error))
                self.assertNotIn("Secret", log)
                self.assertNotIn(shown, log)

    def test_stops_at_the_line_limit(self):
        full = HEADER + "Hood,metal,1,0,0,\n" * MAX_LINES
        self.assertEqual(len(self.read(full + ",,,,,\n")), MAX_LINES)
        error, _ = self.rejected((full + "Hood,metal,1,0,0,\nHood,metal,abc,0,0,\n").encode())
        self.assertEqual((error.key, error.values["limit"]), ("err_csv_long", MAX_LINES))


class ReadBill(unittest.TestCase):
    def test_good_rows_become_lines(self):
        self.assertEqual(bill(row("Bumper", "plastic", "₹8,000", "", "400"), row("Door", "metal", "1", "2", "300", "120", id=1)),
                         ([Line("Bumper", "plastic", 8000, 0, 400, None), Line("Door", "metal", 1, 2, 300, 120)], []))

    def test_empty_rows_are_skipped_but_counted(self):
        lines, problems = read_bill([row(), row("", "metal", "5", id=7), row("  ", "", "5", id=9)], RULES, "Line {}".format)
        self.assertEqual([line.part for line in lines], ["Line 2"])
        self.assertEqual([(p.field, p.error.values) for p in problems], [("material_9", {"part": "Line 3"})])

    def test_labour_only_needs_no_material(self):
        self.assertEqual(bill(row("Refit", "", "", "500"))[1], [])

    def test_finds_every_problem_of_a_row_in_column_order(self):
        self.assertEqual(bill(row("Door", "wood", "a", "b", "100", "101", id=3), row("Hood", "", "c", id=4)),
                         ([], [("material_3", "err_material"), ("part_cost_3", "err_amount"), ("labour_3", "err_amount"),
                               ("paint_material_3", "err_paint_split"), ("material_4", "err_no_material"), ("part_cost_4", "err_amount")]))

    def test_a_bad_paint_figure_is_reported_once(self):
        self.assertEqual(bill(row("Door", "metal", "1", "0", "x", "5"))[1], [("paint_0", "err_amount")])
        self.assertEqual(bill(row("Door", "metal", "1", "0", "5", "x"))[1], [("paint_material_0", "err_amount")])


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


class MatchPhoto(unittest.TestCase):
    def match(self, marked, *parts):
        return [(f.kind, f.parts) for f in match_photo(marked, [Line(part, "metal", 1, 0, 0) for part in parts])]

    def test_garage_names_match_the_parts_in_the_photo(self):
        self.assertEqual(self.match(["Bumper", "Light", "Boot", "Fender", "Door"],
                                    "Rear bumper", "Tail lamp RH", "Dickey", "Rear fender LH", "Front door LH", "Door LH rear"), [])

    def test_asks_about_differences_in_both_directions(self):
        self.assertEqual(self.match(["Bumper", "Door"], "Front bumper", "Windshield", "Headlamp LH"),
                         [("not_marked", ("Windshield", "Headlamp LH")), ("not_billed", ("Door",))])

    def test_says_nothing_about_items_the_model_cannot_see(self):
        self.assertEqual(self.match(["Bumper"], "Front bumper", "Engine oil", "Front tyre LH", "Side step"), [])

    def test_says_nothing_when_no_part_was_marked(self):
        self.assertEqual(self.match([], "Front bumper"), [])


if __name__ == "__main__":
    unittest.main()
