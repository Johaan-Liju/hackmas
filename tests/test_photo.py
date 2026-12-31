import io
import unittest
from types import SimpleNamespace

from PIL import Image

from calculator import load_rules
from photo import shrink, suggest_parts

RULES = load_rules()


def picture(size=(3000, 1500), **save):
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, "JPEG", **save)
    return out.getvalue()


class FakeClient:
    """Stands in for the paid API and records what would be sent."""

    def __init__(self, stop_reason="end_turn", damage=()):
        self.reply, self.damage = stop_reason, damage
        self.messages = self

    def parse(self, **request):
        self.request = request
        output = request["output_format"](damage=[dict(part=p, material=m) for p, m in self.damage])
        return SimpleNamespace(stop_reason=self.reply, parsed_output=output)


class Shrink(unittest.TestCase):
    def test_makes_big_photos_smaller_and_drops_location(self):
        exif = Image.Exif()
        exif[0x010E] = "home address"
        small = Image.open(io.BytesIO(shrink(picture(exif=exif))))
        self.assertEqual((small.size, len(small.getexif())), ((1568, 784), 0))

    def test_rejects_files_that_are_not_photos(self):
        with self.assertRaisesRegex(ValueError, "photo"):
            shrink(b"not a photo")


class SuggestParts(unittest.TestCase):
    def test_returns_names_and_materials_only(self):
        client = FakeClient(damage=[("Front bumper", "plastic"), ("Bonnet", "metal")])
        self.assertEqual(suggest_parts(picture(), RULES, client), [("Front bumper", "plastic"), ("Bonnet", "metal")])
        fields = client.request["output_format"].model_json_schema()["$defs"]["Damage"]["properties"]
        self.assertEqual(set(fields), {"part", "material"})  # no field for a price

    def test_unfinished_answer_is_an_error(self):
        for reason in ("refusal", "max_tokens"):
            with self.subTest(reason), self.assertRaisesRegex(ValueError, "Add the parts yourself"):
                suggest_parts(picture(), RULES, FakeClient(reason))


if __name__ == "__main__":
    unittest.main()
