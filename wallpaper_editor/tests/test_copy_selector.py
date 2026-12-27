import tempfile
import unittest
from pathlib import Path
from copy_selector import load_candidates, build_layout_config, candidate_layout, candidate_layers


class CopySelectorTests(unittest.TestCase):
    def sample(self):
        return {
            "background": "bg.png",
            "theme": "锁屏",
            "candidates": [
                {"id": "a", "direction": "极简", "text": "人走屏锁",
                 "layout": {"x": 0.2, "y": 0.3, "font_size": 72}},
                {"id": "b", "direction": "日常提醒", "text": "离开座位，记得锁屏"}
            ]
        }

    def test_load_resolves_relative_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bg.png").write_bytes(b"placeholder")
            source = root / "candidates.json"
            source.write_text(
                '{"background":"bg.png","candidates":[{"id":"a","direction":"test","text":"锁屏"}]}',
                encoding="utf-8"
            )
            data = load_candidates(source)
            self.assertEqual(data["background"], str((root / "bg.png").resolve()))

    def test_candidate_background_overrides_global_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "global.png").write_bytes(b"placeholder")
            (root / "art.png").write_bytes(b"placeholder")
            source = root / "candidates.json"
            source.write_text(
                '{"background":"global.png","candidates":['
                '{"id":"a","direction":"concept art","text":"锁屏","background":"art.png"},'
                '{"id":"b","direction":"minimal","text":"锁屏"}]}',
                encoding="utf-8"
            )
            data = load_candidates(source)
            self.assertEqual(data["candidates"][0]["background"], str((root / "art.png").resolve()))
            self.assertEqual(data["candidates"][1]["background"], str((root / "global.png").resolve()))
            config = build_layout_config(data, "a", "font.ttf")
            self.assertEqual(config["background"], str((root / "art.png").resolve()))

    def test_load_requires_background_for_each_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "candidates.json"
            source.write_text(
                '{"candidates":[{"id":"a","direction":"test","text":"锁屏"}]}',
                encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "没有指定 background"):
                load_candidates(source)

    def test_build_layout_requires_exactly_one_poster(self):
        data = self.sample()
        with self.assertRaises(ValueError):
            build_layout_config(data, "missing", "font.ttf")

    def test_build_layout_exports_complete_selected_poster(self):
        data = self.sample()
        config = build_layout_config(data, "a", "font.ttf")
        self.assertEqual(config["text_layers"][0]["text"], "人走屏锁")
        self.assertEqual(config["selected_poster_id"], "a")
        self.assertEqual(config["selected_copy_ids"], ["a"])
        self.assertEqual(config["text_layers"][0]["x"], 0.2)
        self.assertEqual(config["text_layers"][0]["y"], 0.3)

    def test_desktop_wallpaper_defaults_to_left_side_small_copy_and_fine_frame(self):
        data = self.sample()
        data["display_mode"] = "desktop_wallpaper"
        item = {"id": "desk", "direction": "桌面", "text": "一侧小标语",
                "layout": {"x": 0.5, "y": 0.12, "typography_role": "title"}}
        layer = candidate_layout(data, item, 0, "font.ttf")
        self.assertEqual(layer["x"], 0.06)
        self.assertEqual(layer["align"], "left")
        self.assertLessEqual(layer["max_width_ratio"], 0.30)
        self.assertEqual(layer["font_size"], 32)
        self.assertEqual(layer["frame"]["style"], "desktop_fine")

    def test_desktop_wallpaper_can_choose_right_side_from_background_space(self):
        data = self.sample()
        data["display_mode"] = "desktop_wallpaper"
        item = {"id": "desk", "direction": "桌面", "text": "靠右排版",
                "text_side": "right", "layout": {"x": 0.06, "typography_role": "title"}}
        layer = candidate_layout(data, item, 0, "font.ttf")
        self.assertEqual(layer["x"], 0.66)
        self.assertEqual(layer["align"], "left")
        self.assertEqual(layer["frame"]["style"], "desktop_fine")

    def test_desktop_wallpaper_global_right_preference_is_honored(self):
        data = self.sample()
        data["display_mode"] = "desktop_wallpaper"
        data["text_side"] = "right"
        item = {"id": "desk", "direction": "桌面", "text": "靠右排版",
                "layout": {"x": 0.06, "typography_role": "title"}}
        layer = candidate_layout(data, item, 0, "font.ttf")
        self.assertEqual(layer["x"], 0.66)

    def test_desktop_wallpaper_mode_is_kept_in_preview_and_export_config(self):
        data = self.sample()
        data["display_mode"] = "desktop_wallpaper"
        data["candidates"][0]["layout"]["x"] = 0.5
        config = build_layout_config(data, "a", "font.ttf")
        self.assertEqual(config["display_mode"], "desktop_wallpaper")
        self.assertEqual(config["text_layers"][0]["x"], 0.06)

    def test_layout_has_font_and_default_style(self):
        item = self.sample()["candidates"][1]
        layer = candidate_layout(self.sample(), item, 1, "font.ttf")
        self.assertEqual(layer["font"], "font.ttf")
        self.assertEqual(layer["text"], item["text"])
        self.assertIn("fill", layer)
        self.assertIn("max_width_ratio", layer)

    def test_multi_layer_candidate_uses_role_fonts_and_only_frames_title(self):
        data = {
            "font_catalog": {
                "title": "title.ttf",
                "subtitle": "subtitle.ttf",
                "body": "body.ttf",
                "signature": "signature.ttf"
            },
            "candidates": [{
                "id": "multi", "direction": "多层", "text": "标题",
                "text_layers": [
                    {"text": "标题", "typography_role": "title", "x": 0.1, "y": 0.1},
                    {"text": "副标题", "typography_role": "subtitle", "x": 0.1, "y": 0.2},
                    {"text": "正文", "typography_role": "body", "x": 0.1, "y": 0.3},
                    {"text": "落款", "typography_role": "signature", "x": 0.1, "y": 0.8}
                ]
            }]
        }
        layers = candidate_layers(data, data["candidates"][0], 0, "fallback.ttf")
        self.assertEqual([layer["typography_role"] for layer in layers],
                         ["title", "subtitle", "body", "signature"])
        self.assertEqual([layer["font"] for layer in layers],
                         ["title.ttf", "subtitle.ttf", "body.ttf", "signature.ttf"])
        self.assertIn("frame", layers[0])
        self.assertNotIn("frame", layers[1])
        self.assertNotIn("frame", layers[2])
        self.assertNotIn("frame", layers[3])

    def test_legacy_single_layer_defaults_to_title_role(self):
        data = self.sample()
        config = build_layout_config(data, "a", "fallback.ttf")
        self.assertEqual(config["text_layers"][0]["typography_role"], "title")
        self.assertEqual(config["text_layers"][0]["font"], "fallback.ttf")

    def test_model_layout_overrides_fallback_position(self):
        data = self.sample()
        layer = candidate_layout(data, data["candidates"][0], 0, "font.ttf")
        self.assertEqual(layer["x"], 0.2)
        self.assertEqual(layer["y"], 0.3)


if __name__ == "__main__":
    unittest.main()
