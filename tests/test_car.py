import re
import unittest

from calculator import Line, assess, load_rules
from car import draw, regions

RULES = load_rules()


def results(*lines):
    return assess(lines, 30, False, 0, RULES).lines


class Regions(unittest.TestCase):
    def test_garage_names_find_their_place_on_the_car(self):
        cases = {
            "Front bumper": {"front_bumper"}, "Bumper rear": {"rear_bumper"}, "Bonnet": {"bonnet"}, "Hood assembly": {"bonnet"},
            "Windshield": {"windshield"}, "Rear windscreen glass": {"rear_glass"}, "Headlamp LH": {"headlamp_lh"},
            "Head light right": {"headlamp_rh"}, "Tail lamp RH": {"taillamp_rh"}, "Front door LH": {"front_door_lh"},
            "Door LH rear": {"rear_door_lh"}, "Fender LH": {"fender_lh"}, "Quarter panel RH": {"quarter_rh"},
            "ORVM left": {"mirror_lh"}, "Front tyre LH": {"front_tyre_lh"}, "Roof": {"roof"}, "Dicky door": {"boot"},
            "Tailgate": {"boot"}, "Grille": {"grille"},
        }
        self.assertEqual({name: regions(name) for name in cases}, cases)

    def test_both_sides_when_the_bill_gives_none(self):
        self.assertEqual(regions("Side step"), {"step_lh", "step_rh"})

    def test_items_with_no_place_on_the_car(self):
        for name in ("Engine oil", "Labour", "", "Doormat"):
            self.assertEqual(regions(name), set())


class Draw(unittest.TestCase):
    def test_fills_a_part_by_who_pays(self):
        svg = draw(results(Line("Bonnet", "metal", 1000, 0, 0)))  # 15% cut
        self.assertIn('data-region="bonnet" data-insurer="85.0"', svg)

    def test_adds_up_lines_for_the_same_place(self):
        svg = draw(results(Line("Bonnet", "metal", 1000, 0, 0), Line("Bonnet", "", 0, 1000, 0)))
        self.assertIn('data-region="bonnet" data-insurer="92.5"', svg)

    def test_shapes_are_never_mirrored_or_turned_by_a_transform(self):
        rear = results(Line("Rear bumper", "plastic", 5000, 0, 0))
        self.assertFalse("transform" in draw([]) + draw(rear))  # browsers light such shapes black

    def test_undamaged_car_has_nothing_painted(self):
        self.assertNotIn("data-region", draw([]))

    def test_damaged_end_faces_into_the_page(self):
        front, rear = Line("Bonnet", "metal", 1000, 0, 0), Line("Rear bumper", "plastic", 5000, 0, 0)

        def left_edge(region, svg):
            return float(re.search(rf'id="c-{region}"><rect x="([\d.]+)"', svg)[1])
        self.assertLess(left_edge("bonnet", draw(results(front))), 320)
        self.assertLess(left_edge("rear_bumper", draw(results(front, rear))), 320)
        self.assertGreater(left_edge("bonnet", draw(results(front, rear))), 320)


if __name__ == "__main__":
    unittest.main()
