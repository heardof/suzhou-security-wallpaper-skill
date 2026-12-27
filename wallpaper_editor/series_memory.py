"""Persistent visual-series history and novelty guidance for wallpaper campaigns.

The history file is user-owned local JSON. This module never sends it to a network
service and never writes into the installed package directory automatically.
"""
import argparse
import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path


FIELDS = ("theme", "season", "landmark", "art_style", "visual_concept", "layout_family", "palette")


def load_history(path):
    source = Path(path)
    if not source.exists():
        return []
    payload = json.loads(source.read_text(encoding="utf-8-sig"))
    if isinstance(payload, dict):
        records = payload.get("records", [])
    else:
        records = payload
    if not isinstance(records, list):
        raise ValueError("系列记录必须是 JSON 数组或包含 records 数组的对象")
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError("系列记录第 {} 项必须是对象".format(index))
    return records


def normalized(value):
    return str(value or "").strip().casefold()


def novelty_report(proposal, history, lookback=12):
    """Return repeated dimensions and suggestions; never silently alter user choices."""
    recent = history[-max(1, int(lookback)):]
    repeated = {}
    suggestions = []
    for field in FIELDS:
        value = normalized(proposal.get(field))
        if not value:
            continue
        matches = [r for r in recent if normalized(r.get(field)) == value]
        if matches:
            repeated[field] = len(matches)
    if repeated:
        labels = {
            "theme": "宣传主题", "season": "季节", "landmark": "苏州地标",
            "art_style": "艺术风格", "visual_concept": "视觉概念",
            "layout_family": "版式结构", "palette": "主色体系"
        }
        for field, count in repeated.items():
            suggestions.append("{}“{}”在最近{}期中重复{}次；建议更换或说明系列延续理由。".format(
                labels[field], proposal.get(field), len(recent), count))
    if not repeated:
        suggestions.append("与最近{}期记录相比，所填维度未发现完全重复；仍需人工判断视觉相似度。".format(len(recent)))
    return {
        "lookback": len(recent),
        "repeated_dimensions": repeated,
        "suggestions": suggestions,
        "needs_human_visual_review": True
    }


def append_record(path, record):
    if not isinstance(record, dict):
        raise ValueError("新系列记录必须是对象")
    if not any(normalized(record.get(field)) for field in FIELDS):
        raise ValueError("至少填写一个系列识别字段")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    records = load_history(target)
    item = dict(record)
    item.setdefault("created_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    records.append(item)
    target.write_text(json.dumps({"schema_version": 1, "records": records},
                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return item


def build_parser():
    parser = argparse.ArgumentParser(description="Manage local wallpaper visual-series history.")
    sub = parser.add_subparsers(dest="command", required=True)
    report = sub.add_parser("report", help="Check a proposed direction against recent history.")
    report.add_argument("--history", required=True)
    report.add_argument("--proposal", required=True, help="JSON file describing the proposed campaign.")
    report.add_argument("--lookback", type=int, default=12)
    record = sub.add_parser("record", help="Append a completed campaign record.")
    record.add_argument("--history", required=True)
    record.add_argument("--record", required=True, help="JSON file describing the completed campaign.")
    return parser


def main():
    args = build_parser().parse_args()
    if args.command == "report":
        proposal = json.loads(Path(args.proposal).read_text(encoding="utf-8-sig"))
        result = novelty_report(proposal, load_history(args.history), args.lookback)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        record = json.loads(Path(args.record).read_text(encoding="utf-8-sig"))
        item = append_record(args.history, record)
        print(json.dumps(item, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
