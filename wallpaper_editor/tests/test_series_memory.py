import tempfile
import unittest
from pathlib import Path
from series_memory import append_record, load_history, novelty_report


class SeriesMemoryTests(unittest.TestCase):
    def test_missing_history_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_history(Path(tmp) / "history.json"), [])

    def test_append_persists_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"
            record = {"theme": "密码安全", "season": "冬季", "art_style": "电影概念艺术"}
            saved = append_record(path, record)
            loaded = load_history(path)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0]["theme"], "密码安全")
            self.assertIn("created_at", saved)

    def test_novelty_report_flags_repeated_dimensions(self):
        history = [
            {"theme": "密码安全", "season": "冬季", "landmark": "拙政园",
             "art_style": "电影概念艺术", "layout_family": "左上题签"},
            {"theme": "钓鱼邮件", "season": "冬季", "landmark": "平江路",
             "art_style": "新国风插画", "layout_family": "左上题签"}
        ]
        report = novelty_report(
            {"theme": "密码安全", "season": "冬季", "art_style": "超现实主义",
             "layout_family": "左上题签"}, history, lookback=2)
        self.assertEqual(report["repeated_dimensions"]["theme"], 1)
        self.assertEqual(report["repeated_dimensions"]["season"], 2)
        self.assertEqual(report["repeated_dimensions"]["layout_family"], 2)
        self.assertNotIn("art_style", report["repeated_dimensions"])
        self.assertTrue(report["needs_human_visual_review"])

    def test_empty_proposal_cannot_be_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                append_record(Path(tmp) / "history.json", {"notes": "nothing"})


if __name__ == "__main__":
    unittest.main()
