import unittest
from PIL import Image, ImageDraw
from poster_layout import LAYOUT_PRESETS, component_bbox, draw_components, preset_for_style


class PosterLayoutTests(unittest.TestCase):
    def test_style_presets_are_distinct_and_copied(self):
        self.assertGreaterEqual(len(LAYOUT_PRESETS), 5)
        self.assertNotEqual(preset_for_style("garden"), preset_for_style("cinematic"))
        preset = preset_for_style("garden")
        preset["title"]["x"] = 0.99
        self.assertNotEqual(preset["title"]["x"], LAYOUT_PRESETS["garden"]["title"]["x"])

    def test_component_bounds_are_normalized(self):
        self.assertEqual(component_bbox({"x": .1, "y": .2, "width": .3, "height": .4}, 1000, 500),
                         (100, 100, 400, 300))
        with self.assertRaises(ValueError):
            component_bbox({"x": .9, "y": .2, "width": .3, "height": .4}, 1000, 500)

    def test_draw_supported_components(self):
        image = Image.new("RGBA", (400, 240), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        components = [
            {"kind": "plaque", "x": .05, "y": .05, "width": .4, "height": .3, "fill": "#112233"},
            {"kind": "info_card", "x": .55, "y": .05, "width": .35, "height": .3},
            {"kind": "divider", "x": .1, "y": .5, "width": .8, "height": .04},
            {"kind": "corner_flower", "x": .8, "y": .75, "width": .1, "height": .15}
        ]
        draw_components(draw, components, 400, 240)
        self.assertNotEqual(image.getbbox(), None)

    def test_invalid_component_kind_and_divider_orientation_fail(self):
        draw = ImageDraw.Draw(Image.new("RGB", (100, 100)))
        with self.assertRaises(ValueError):
            draw_components(draw, [{"kind": "unknown", "x": 0, "y": 0, "width": .2, "height": .2}], 100, 100)
        with self.assertRaises(ValueError):
            draw_components(draw, [{"kind": "divider", "orientation": "diagonal",
                                    "x": 0, "y": 0, "width": .2, "height": .2}], 100, 100)


if __name__ == "__main__":
    unittest.main()
