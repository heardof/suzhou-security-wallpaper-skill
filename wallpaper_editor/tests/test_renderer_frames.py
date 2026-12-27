import unittest
from PIL import Image, ImageDraw
from renderer import _draw_frame


class FrameDesignTests(unittest.TestCase):
    def test_all_presets_render_visible_pixels(self):
        for style in ("garden_plaque", "oriental_plaque", "rice_paper", "glass",
                      "tech", "cinematic", "double_line", "desktop_fine"):
            image = Image.new("RGBA", (240, 140), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            _draw_frame(draw, (70, 45, 170, 90), {"style": style}, 1.0)
            self.assertGreater(sum(1 for pixel in image.getdata() if pixel[3] > 0), 0, style)

    def test_none_style_is_noop(self):
        image = Image.new("RGBA", (100, 60), (0, 0, 0, 0))
        _draw_frame(ImageDraw.Draw(image), (20, 20, 80, 40), {"style": "none"}, 1.0)
        self.assertEqual(sum(1 for pixel in image.getdata() if pixel[3] > 0), 0)

    def test_unknown_style_fails_clearly(self):
        image = Image.new("RGBA", (100, 60), (0, 0, 0, 0))
        with self.assertRaisesRegex(ValueError, "Unknown frame style"):
            _draw_frame(ImageDraw.Draw(image), (20, 20, 80, 40), {"style": "unknown"}, 1.0)


if __name__ == "__main__":
    unittest.main()
