from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "content" / "letters" / "en"
ZH = ROOT / "content" / "letters" / "zh"


def load_en(letter_id: str) -> dict:
    path = EN / f"{letter_id}.json"
    if not path.exists():
        raise SystemExit(f"missing English letter: {letter_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_zh_rows(letter_id: str) -> dict[str, dict]:
    zh_path = ZH / f"{letter_id}.json"
    if not zh_path.exists():
        return {}
    old = json.loads(zh_path.read_text(encoding="utf-8"))
    return {p["pid"]: p for p in old.get("paragraphs", []) if isinstance(p, dict) and p.get("pid")}


def is_translated(row: dict | None) -> bool:
    return bool(row and row.get("text", "").strip() and "[待译]" not in row.get("text", ""))


def export_chunk(letter_id: str, start: int, count: int, missing_only: bool = False) -> None:
    doc = load_en(letter_id)
    existing = load_zh_rows(letter_id)
    for p in doc["paragraphs"][start - 1:start - 1 + count]:
        if missing_only and is_translated(existing.get(p["pid"])):
            continue
        text = p["text"].replace("\\", "\\\\").replace("\n", "\\n")
        print(f"{p['pid']}|{p['type']}|{text}")


def import_chunk(letter_id: str, chunk_file: str) -> None:
    doc = load_en(letter_id)
    chunk_path = Path(chunk_file)
    chunk = json.loads(chunk_path.read_text(encoding="utf-8"))
    if not isinstance(chunk, dict):
        raise SystemExit("chunk must be a JSON object mapping pid to Chinese text")
    en_pids = {p["pid"] for p in doc["paragraphs"]}
    unknown = sorted(pid for pid in chunk if pid not in en_pids)
    if unknown:
        raise SystemExit(f"unknown pids: {', '.join(unknown)}")

    existing_rows = load_zh_rows(letter_id)
    for pid, text in chunk.items():
        if not isinstance(text, str) or not text.strip():
            raise SystemExit(f"empty or non-string translation for {pid}")
        existing_rows[pid] = {"pid": pid, "text": text, "src": "model"}

    paragraphs = [
        existing_rows[p["pid"]]
        for p in doc["paragraphs"]
        if p["pid"] in existing_rows
    ]
    out = {
        "id": letter_id,
        "title": f"{doc['year']}年致伯克希尔股东信",
        "paragraphs": paragraphs,
    }
    ZH.mkdir(parents=True, exist_ok=True)
    zh_path = ZH / f"{letter_id}.json"
    zh_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{letter_id}: {len(paragraphs)}/{len(doc['paragraphs'])} translated")


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit("usage: zh_chunk.py export {id} {start} {count} [--missing] | import {id} {file}")
    command, letter_id = sys.argv[1], sys.argv[2]
    if command == "export" and len(sys.argv) in (5, 6):
        missing_only = len(sys.argv) == 6 and sys.argv[5] == "--missing"
        if len(sys.argv) == 6 and not missing_only:
            raise SystemExit("unknown export option; use --missing")
        export_chunk(letter_id, int(sys.argv[3]), int(sys.argv[4]), missing_only)
    elif command == "import" and len(sys.argv) == 4:
        import_chunk(letter_id, sys.argv[3])
    else:
        raise SystemExit("usage: zh_chunk.py export {id} {start} {count} [--missing] | import {id} {file}")


if __name__ == "__main__":
    main()
