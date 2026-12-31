import io
import unittest
import warnings
from unittest import mock

import numpy as np
from PIL import Image

from calculator import load_rules
from car import regions
from errors import InputError
from estimate import materials
from photo import MAX_PIXELS, PARTS, find_damage, shrink


def picture(size=(3000, 1500), **save):
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, "JPEG", **save)
    return out.getvalue()


class FakeModel:
    """Answers with the boxes it is given: (part, score, centre x, centre y, width, height) on the 320-pixel square."""

    def __init__(self, *boxes):
        self.rows = np.zeros((len(boxes), 4 + len(PARTS)), np.float32)
        for row, (part, score, *box) in zip(self.rows, boxes):
            row[:4], row[4 + list(PARTS).index(part)] = box, score

    def run(self, _, inputs):
        self.seen = inputs["images"]
        return [self.rows.T[None]]


class Shrink(unittest.TestCase):
    def test_makes_big_photos_smaller_and_drops_location(self):
        exif = Image.Exif()
        exif[0x010E] = "home address"
        small = Image.open(io.BytesIO(shrink(picture(exif=exif))))
        self.assertEqual((small.size, len(small.getexif())), ((1200, 600), 0))

    def rejected(self, data):
        with self.assertLogs("photo", "WARNING") as logs, self.assertRaises(InputError) as raised:
            shrink(data)
        self.assertEqual(len(logs.output), 1)
        return raised.exception, logs.output[0]

    def test_rejects_files_that_are_not_photos(self):
        for data, cause in ((b"not a secret photo", "UnidentifiedImageError"), (picture()[:2000], "OSError")):
            with self.subTest(cause):
                error, log = self.rejected(data)
                self.assertEqual(error.key, "err_photo")
                self.assertIn(cause, log)
                self.assertNotIn("secret", log)

    def test_rejects_a_huge_photo_before_decoding_it(self):
        out = io.BytesIO()
        Image.new("1", (MAX_PIXELS // 5000 + 1, 5000)).save(out, "PNG")
        with mock.patch("PIL.ImageFile.ImageFile.load", side_effect=AssertionError("decoded")):
            error, _ = self.rejected(out.getvalue())
        self.assertEqual((error.key, error.values["limit"]), ("err_photo_size", 50))

    def test_pillow_s_own_size_guard_gives_the_same_message(self):
        for limit in (10, 3000 * 1500 - 1):  # far over it raises an error, a little over it only warns
            with self.subTest(limit), mock.patch.object(Image, "MAX_IMAGE_PIXELS", limit), warnings.catch_warnings():
                warnings.simplefilter("error")
                self.assertEqual(self.rejected(picture())[0].key, "err_photo_size")


class FindDamage(unittest.TestCase):
    def test_places_each_box_on_the_photo_itself(self):
        # a 2:1 photo fills the square's width and leaves 80 empty pixels above and below
        model = FakeModel(("Bumper", .9, 160, 200, 80, 40))
        self.assertEqual(find_damage(picture(), model), {"Bumper": (.375, .625, .25, .25)})
        self.assertEqual(model.seen.shape, (1, 3, 320, 320))
        self.assertAlmostEqual(float(model.seen[0, 0, 0, 0]), 114 / 255, places=3)
        self.assertGreater(float(model.seen[0, 0, 160, 160]), .95)

    def test_keeps_the_surest_box_for_a_part_and_drops_weak_guesses(self):
        model = FakeModel(("Door", .4, 40, 160, 80, 160), ("Door", .8, 280, 160, 80, 160), ("Light", .29, 160, 160, 9, 9))
        self.assertEqual(find_damage(picture(), model), {"Door": (.75, 0, .25, 1)})

    def test_boxes_never_leave_the_photo(self):
        self.assertEqual(find_damage(picture(), FakeModel(("Bonnet", .5, 160, 160, 400, 400))), {"Bonnet": (0, 0, 1, 1)})

    def test_the_real_model_finds_nothing_in_a_plain_picture(self):
        self.assertEqual(find_damage(picture()), {})

    def test_every_part_has_a_known_material_and_a_place_on_the_drawing(self):
        self.assertLessEqual(set(PARTS.values()), set(materials(load_rules())))
        self.assertEqual([part for part in PARTS if not regions(part)], [])


if __name__ == "__main__":
    unittest.main()
