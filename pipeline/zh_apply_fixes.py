from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from youdao_import import apply_fixes, load_fixes

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "content" / "letters" / "en"
ZH = ROOT / "content" / "letters" / "zh"
REPORT = ROOT / "pipeline" / "reports" / "zh_apply_fixes_report.md"


def snippet(text: str, width: int = 180) -> str:
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    return text[: width - 1] + "…"


def main() -> int:
    parser = argparse.ArgumentParser(description="Re-apply zh_fixes.json rules to existing Chinese translations.")
    parser.add_argument("--dry-run", action="store_true", default=True, help="report changes without writing files (default)")
    parser.add_argument("--write", action="store_true", help="write changed zh files")
    args = parser.parse_args()
    write = bool(args.write)

    fixes = load_fixes()
    report = ["# zh_fixes re-application report", ""]
    report.append(f"Mode: {'write' if write else 'dry-run'}")
    report.append(f"Rules loaded: {len(fixes)}")
    report.append("")

    changed_files = 0
    changed_paragraphs = 0
    total_replacements = 0
    entries: list[str] = []

    for zf in sorted(ZH.glob("bh-*.json")):
        ef = EN / zf.name
        if not ef.exists():
            continue
        try:
            zdata = json.loads(zf.read_text(encoding="utf-8"))
            edata = json.loads(ef.read_text(encoding="utf-8"))
        except Exception as exc:
            report.append(f"- ERROR reading {zf.name}: {exc}")
            continue
        enmap = {p.get("pid"): p for p in edata.get("paragraphs", []) if isinstance(p, dict)}
        file_changed = False
        for para in zdata.get("paragraphs", []):
            if not isinstance(para, dict):
                continue
            pid = para.get("pid")
            en = enmap.get(pid)
            if not en or en.get("type") == "table" or para.get("src") == "human":
                continue
            original = para.get("text")
            en_text = en.get("text", "")
            if not isinstance(original, str) or not isinstance(en_text, str):
                continue
            current = original
            rule_entries = []
            paragraph_replacements = 0
            for index, fix in enumerate(fixes, 1):
                before_rule = current
                current, count = apply_fixes(current, en_text, [fix])
                if count and current != before_rule:
                    paragraph_replacements += count
                    rule_entries.append((index, fix, count, before_rule, current))
            if current != original:
                para["text"] = current
                file_changed = True
                changed_paragraphs += 1
                total_replacements += paragraph_replacements
                entries.append(f"## {pid}")
                entries.append("")
                for index, fix, count, before_rule, after_rule in rule_entries:
                    entries.append(f"- rule {index}: `{fix.get('from')}` → `{fix.get('to')}`; replacements: {count}")
                    entries.append(f"  - before: {snippet(before_rule)}")
                    entries.append(f"  - after: {snippet(after_rule)}")
                entries.append("")
        if file_changed:
            changed_files += 1
            if write:
                zf.write_text(json.dumps(zdata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report.append(f"Changed files: {changed_files}")
    report.append(f"Changed paragraphs: {changed_paragraphs}")
    report.append(f"Total replacements: {total_replacements}")
    report.append("")
    report.extend(entries)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(report).rstrip() + "\n", encoding="utf-8")
    print(f"{'wrote' if write else 'dry-run'}: {changed_paragraphs} paragraphs, {total_replacements} replacements; report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
