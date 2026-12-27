import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from renderer import _draw_ornament, _font_for_layer


class TypographyOrnamentTests(unittest.TestCase):
    def test_all_ornaments_draw_pixels(self):
        for style in ("cloud_corners", "key_fret", "lotus_corners", "seal_mark"):
            image = Image.new("RGBA", (240, 140), (0, 0, 0, 0))
            _draw_ornament(ImageDraw.Draw(image), (40, 30, 200, 110),
                           style, "#D8C18A", 1.0)
            self.assertGreater(sum(1 for pixel in image.getdata() if pixel[3] > 0), 0, style)

    def test_none_ornament_is_noop(self):
        image = Image.new("RGBA", (100, 60), (0, 0, 0, 0))
        _draw_ornament(ImageDraw.Draw(image), (20, 20, 80, 40), "none", "#FFFFFF", 1.0)
        self.assertEqual(sum(1 for pixel in image.getdata() if pixel[3] > 0), 0)

    def test_font_catalog_resolves_each_typography_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("title.ttf", "subtitle.ttf", "body.ttf", "signature.ttf"):
                (root / name).write_bytes(b"font-placeholder")
            catalog = {role: role + ".ttf" for role in ("title", "subtitle", "body", "signature")}
            for role, name in catalog.items():
                path = _font_for_layer(root, {"font_catalog": catalog},
                                       {"typography_role": role}, 0)
                self.assertEqual(path.resolve(), (root / name).resolve())

    def test_explicit_layer_font_overrides_role_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "custom.ttf").write_bytes(b"font-placeholder")
            path = _font_for_layer(root,
                                   {"font_catalog": {"title": "catalog.ttf"}},
                                   {"typography_role": "title", "font": "custom.ttf"}, 0)
            self.assertEqual(path.resolve(), (root / "custom.ttf").resolve())

    def test_unknown_role_fails_clearly(self):
        with self.assertRaisesRegex(ValueError, "unknown typography_role"):
            _font_for_layer(Path("."), {}, {"typography_role": "display"}, 0)


if __name__ == "__main__":
    unittest.main()
