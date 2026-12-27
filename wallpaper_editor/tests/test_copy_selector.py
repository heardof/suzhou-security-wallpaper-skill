import tempfile
import unittest
from pathlib import Path
from copy_selector import load_candidates, build_layout_config, candidate_layout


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

    def test_layout_has_font_and_default_style(self):
        item = self.sample()["candidates"][1]
        layer = candidate_layout(self.sample(), item, 1, "font.ttf")
        self.assertEqual(layer["font"], "font.ttf")
        self.assertEqual(layer["text"], item["text"])
        self.assertIn("fill", layer)
        self.assertIn("max_width_ratio", layer)

    def test_model_layout_overrides_fallback_position(self):
        data = self.sample()
        layer = candidate_layout(data, data["candidates"][0], 0, "font.ttf")
        self.assertEqual(layer["x"], 0.2)
        self.assertEqual(layer["y"], 0.3)


if __name__ == "__main__":
    unittest.main()
