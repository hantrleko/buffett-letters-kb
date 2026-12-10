from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EN_DIR = ROOT / "content" / "letters" / "en"
DEFAULT_ZH_DIR = ROOT / "content" / "letters" / "zh"
DEFAULT_OUT_DIR = ROOT / "pipeline" / "youdao_out"
EXPORT_TYPES = {"h", "p", "li"}


def sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def pid_number(pid: str) -> int:
    m = re.search(r"p(\d+)$", pid)
    if not m:
        raise ValueError(f"invalid pid: {pid}")
    return int(m.group(1))


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def translated_pids(zh_file: Path) -> set[str]:
    if not zh_file.exists():
        return set()
    try:
        data = load_json(zh_file)
    except Exception:
        return set()
    return {
        p.get("pid")
        for p in data.get("paragraphs", [])
        if isinstance(p, dict) and p.get("pid") and p.get("text", "").strip() and "[待译]" not in p.get("text", "")
    }


def export_letter(letter_id: str, en_dir: Path, zh_dir: Path, out_dir: Path, skip_complete: bool) -> tuple[int, int, bool]:
    en_file = en_dir / f"{letter_id}.json"
    if not en_file.exists():
        raise FileNotFoundError(f"missing English letter: {en_file}")
    letter = load_json(en_file)
    candidates = [p for p in letter.get("paragraphs", []) if p.get("type") in EXPORT_TYPES]
    done = translated_pids(zh_dir / f"{letter_id}.json")
    rows = [p for p in candidates if p.get("pid") not in done]
    if skip_complete and candidates and not rows:
        return 0, 0, True

    out_dir.mkdir(parents=True, exist_ok=True)
    doc = Document()
    chars = 0
    manifest_rows = []
    for p in rows:
        pid = p["pid"]
        text = p.get("text", "")
        marker = f"[#{pid_number(pid):03d}]"
        if p.get("type") == "h":
            doc.add_paragraph(f"{marker} {text}", style="Heading 1")
        else:
            doc.add_paragraph(f"{marker} {text}")
        chars += len(text)
        manifest_rows.append({"pid": pid, "sha1": sha1_text(text)})

    doc.save(out_dir / f"{letter_id}.docx")
    manifest = {"id": letter_id, "paragraphs": manifest_rows}
    (out_dir / f"{letter_id}.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(rows), chars, False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export untranslated letter paragraphs to Word files for Youdao document translation.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ids", help="comma-separated letter ids, for example bh-1987,bh-2008")
    group.add_argument("--all", action="store_true", help="export all bh-*.json letters")
    parser.add_argument("--skip-complete", dest="skip_complete", action="store_true", default=True, help="skip fully translated letters (default)")
    parser.add_argument("--no-skip-complete", dest="skip_complete", action="store_false", help="export even fully translated letters")
    parser.add_argument("--in", dest="en_dir", type=Path, default=DEFAULT_EN_DIR, help="English letter JSON directory")
    parser.add_argument("--out", dest="out_dir", type=Path, default=DEFAULT_OUT_DIR, help="docx/manifest output directory")
    parser.add_argument("--zh-dir", dest="zh_dir", type=Path, default=DEFAULT_ZH_DIR, help="Chinese translation JSON directory")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.all:
        ids = sorted(p.stem for p in args.en_dir.glob("bh-*.json"))
    else:
        ids = [x.strip() for x in args.ids.split(",") if x.strip()]
    if not ids:
        print("no letters selected", file=sys.stderr)
        return 1

    total_count = 0
    total_chars = 0
    exported_files = 0
    try:
        for letter_id in ids:
            count, chars, skipped = export_letter(letter_id, args.en_dir, args.zh_dir, args.out_dir, args.skip_complete)
            if skipped:
                print(f"{letter_id}: skipped complete")
                continue
            exported_files += 1
            total_count += count
            total_chars += chars
            print(f"{letter_id}: {count} paragraphs, {chars} chars")
    except Exception as e:
        print(f"export failed: {e}", file=sys.stderr)
        return 1
    print(f"TOTAL: {exported_files} files, {total_count} paragraphs, {total_chars} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
