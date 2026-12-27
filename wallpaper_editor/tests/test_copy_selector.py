import tempfile
import unittest
from pathlib import Path
from copy_selector import load_candidates, build_layout_config


class CopySelectorTests(unittest.TestCase):
    def test_load_resolves_relative_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bg.png").write_bytes(b"placeholder")
            source = root / "candidates.json"
            source.write_text('{"background":"bg.png","candidates":[{"id":"a","direction":"test","text":"锁屏"}]}', encoding="utf-8")
            data = load_candidates(source)
            self.assertEqual(data["background"], str((root / "bg.png").resolve()))

    def test_build_layout_requires_selection(self):
        data = {"background":"bg.png","candidates":[{"id":"a","text":"锁屏"}]}
        with self.assertRaises(ValueError):
            build_layout_config(data, [])

    def test_build_layout_limits_selected_copies(self):
        data = {"background":"bg.png","candidates":[{"id":str(i),"text":"文案"} for i in range(4)]}
        with self.assertRaises(ValueError):
            build_layout_config(data, ["0","1","2","3"])

    def test_build_layout_exports_selected_text(self):
        data = {"background":"bg.png","theme":"锁屏","candidates":[{"id":"a","text":"人走屏锁"}]}
        config = build_layout_config(data, ["a"])
        self.assertEqual(config["text_layers"][0]["text"], "人走屏锁")
        self.assertEqual(config["selected_copy_ids"], ["a"])


if __name__ == "__main__":
    unittest.main()
