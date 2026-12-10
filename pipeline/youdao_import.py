from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parent.parent
PIPELINE = Path(__file__).resolve().parent
DEFAULT_EN_DIR = ROOT / "content" / "letters" / "en"
DEFAULT_ZH_DIR = ROOT / "content" / "letters" / "zh"
DEFAULT_IN_DIR = PIPELINE / "youdao_in"
DEFAULT_MANIFEST_DIR = PIPELINE / "youdao_out"
DEFAULT_REPORT = PIPELINE / "reports" / "youdao_import_report.md"
FIXES_FILE = PIPELINE / "zh_fixes.json"
MIN_LENGTH_RATIO = 1.2
MAX_LENGTH_RATIO = 6.0

MARKER_RE = re.compile(
    r"(?:[\[［【]\s*)?[#＃]\s*(\d{1,5})\s*(?:[\]］】])?|[\[［【]\s*(\d{1,5})\s*[\]］】]"
)
ID_RE = re.compile(r"bh-\d{4}")


def sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def compact_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_punctuation(text: str) -> str:
    initials: list[str] = []

    def protect_initials(match: re.Match) -> str:
        initials.append(match.group(0))
        return f"\x00INITIAL{len(initials) - 1}\x00"

    text = re.sub(r"\b(?:[A-Z]\.){2,}|\b(?:a\.m\.|p\.m\.|e\.g\.|i\.e\.)", protect_initials, text)
    text = re.sub(r"(?<!\d),(?!\d)", "，", text)
    text = re.sub(r"(?<=\d),(?!\d)", "，", text)
    text = re.sub(r"(?<!\d),(?=\d)", "，", text)
    text = re.sub(r"(?<!\d)\.(?!\d)", "。", text)
    text = re.sub(r"(?<=\d)\.(?!\d)", "。", text)
    text = re.sub(r"(?<!\d)\.(?=\d)", "。", text)
    text = text.replace(";", "；")
    text = re.sub(r"(?<!\d):|:(?!\d)", "：", text)
    text = text.replace("?", "？").replace("!", "！")
    text = text.replace("(", "（").replace(")", "）")
    chars = []
    quote_open = True
    for ch in text:
        if ch == '"':
            chars.append("“" if quote_open else "”")
            quote_open = not quote_open
        else:
            chars.append(ch)
    text = "".join(chars)
    text = re.sub(r"[ \t]+美元", "美元", text)
    text = re.sub(r"\s+", " ", text).strip()
    for index, initial in enumerate(initials):
        text = text.replace(f"\x00INITIAL{index}\x00", initial)
    return text


def clean_translation(text: str) -> str:
    text = MARKER_RE.sub("", text, count=1)
    return normalize_punctuation(text.strip())


def load_fixes() -> list[dict]:
    if not FIXES_FILE.exists():
        return []
    rows = json.loads(FIXES_FILE.read_text(encoding="utf-8"))
    return [x for x in rows if isinstance(x, dict) and x.get("from") and isinstance(x.get("to"), str)]


def apply_fixes(text: str, en_text: str, fixes: list[dict]) -> tuple[str, int]:
    count = 0
    for fix in fixes:
        when_en = fix.get("when_en")
        if when_en and not re.search(when_en, en_text):
            continue
        source = fix["from"]
        if fix.get("regex"):
            text, occurrences = re.subn(source, fix["to"], text)
        else:
            occurrences = text.count(source)
            if occurrences:
                text = text.replace(source, fix["to"])
        if occurrences:
            count += occurrences
    return text, count


def load_company_zh_names() -> list[str]:
    glossary_file = ROOT / "content" / "glossary.json"
    if not glossary_file.exists():
        return []
    data = json.loads(glossary_file.read_text(encoding="utf-8"))
    names = {x.get("zh", "") for x in data.get("terms", []) if x.get("category") == "company" and x.get("zh")}
    return sorted(names, key=len, reverse=True)


def dedupe_company_names(text: str) -> tuple[str, int]:
    count = 0
    for zh in COMPANY_ZH_NAMES:
        for suffix_len in (3, 2):
            if len(zh) < suffix_len:
                continue
            suffix = zh[-suffix_len:]
            for repeat_len in range(suffix_len, 1, -1):
                repeated = suffix[:repeat_len]
                pattern = zh + repeated
                occurrences = text.count(pattern)
                if occurrences:
                    text = text.replace(pattern, zh)
                    count += occurrences
    return text, count


COMPANY_ZH_NAMES = load_company_zh_names()


def parse_translated_docx(path: Path, number_to_pid: dict[int, str]) -> tuple[dict[str, str], int, list[str], set[int]]:
    doc = Document(path)
    translations: dict[str, str] = {}
    current_pid: str | None = None
    unmarked = 0
    warnings: list[str] = []
    unknown_numbers: set[int] = set()
    for index, para in enumerate(doc.paragraphs, 1):
        raw = para.text.strip()
        if not raw:
            continue
        match = MARKER_RE.search(raw)
        if match:
            number = int(next(g for g in match.groups() if g))
            pid = number_to_pid.get(number)
            if not pid:
                warnings.append(f"第 {index} 段的标记 {number} 不在导出清单中")
                unknown_numbers.add(number)
                current_pid = None
                continue
            text = clean_translation(raw)
            if pid in translations and text:
                translations[pid] += "\n" + text
                warnings.append(f"{pid} 出现重复标记，已合并")
            elif text:
                translations[pid] = text
            else:
                warnings.append(f"{pid} 标记后没有译文，按缺失处理")
            current_pid = pid
        else:
            unmarked += 1
            if current_pid:
                translations[current_pid] = (translations.get(current_pid, "") + "\n" + normalize_punctuation(raw)).strip()
                warnings.append(f"第 {index} 段没有标记，已并入 {current_pid}")
            else:
                warnings.append(f"第 {index} 段没有标记且前面没有可归属段落，已忽略")
    return translations, unmarked, warnings, unknown_numbers


def parse_positional_docx(path: Path, manifest_pids: list[str]) -> tuple[dict[str, str], dict[str, int], list[str]]:
    doc = Document(path)
    paragraphs = [p for p in doc.paragraphs if p.text.strip()]
    expected_numbers = []
    for pid in manifest_pids:
        m = re.search(r"p(\d+)$", pid)
        expected_numbers.append(int(m.group(1)) if m else -1)
    translations: dict[str, str] = {}
    warnings: list[str] = []
    stats = {"marker_matches": 0, "marker_missing": 0, "marker_mismatches": 0}
    for index, para in enumerate(paragraphs):
        pid = manifest_pids[index]
        raw = para.text.strip()
        match = MARKER_RE.search(raw)
        if match:
            number = int(next(g for g in match.groups() if g))
            if number == expected_numbers[index]:
                stats["marker_matches"] += 1
            else:
                stats["marker_mismatches"] += 1
                warnings.append(f"第 {index + 1} 段位置应为 {expected_numbers[index]:03d}，实际标记为 {number:03d}")
            text = clean_translation(raw)
        else:
            stats["marker_missing"] += 1
            text = normalize_punctuation(raw)
        if text:
            translations[pid] = text
        else:
            warnings.append(f"{pid} 没有译文，按缺失处理")
    return translations, stats, warnings


def import_letter(
    letter_id: str,
    docx_file: Path,
    en_dir: Path,
    zh_dir: Path,
    manifest_dir: Path,
    overwrite_source: str | None,
    fixes: list[dict],
) -> dict:
    result = {
        "id": letter_id,
        "file": docx_file.name,
        "imported": 0,
        "missing": [],
        "unmarked": 0,
        "marker_missing": 0,
        "marker_matches": 0,
        "alignment": "marker-merge",
        "fixes": 0,
        "dedupes": 0,
        "length_warnings": [],
        "warnings": [],
        "errors": [],
        "rejected": False,
    }
    manifest_file = manifest_dir / f"{letter_id}.manifest.json"
    en_file = en_dir / f"{letter_id}.json"
    if not manifest_file.exists():
        result["errors"].append(f"缺少 manifest：{manifest_file}")
        result["rejected"] = True
        return result
    if not en_file.exists():
        result["errors"].append(f"缺少英文信件：{en_file}")
        result["rejected"] = True
        return result

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    letter = json.loads(en_file.read_text(encoding="utf-8"))
    en_by_pid = {p.get("pid"): p.get("text", "") for p in letter.get("paragraphs", []) if isinstance(p, dict)}
    order = [p.get("pid") for p in letter.get("paragraphs", []) if isinstance(p, dict)]
    manifest_rows = manifest.get("paragraphs", [])
    manifest_pids = [x.get("pid") for x in manifest_rows]

    mismatches = []
    for row in manifest_rows:
        pid = row.get("pid")
        if pid not in en_by_pid or sha1_text(en_by_pid[pid]) != row.get("sha1"):
            mismatches.append(pid)
    if mismatches:
        result["errors"].append("英文原文哈希已变化，拒绝导入：" + ", ".join(mismatches[:10]))
        result["rejected"] = True
        return result

    number_to_pid = {}
    for pid in manifest_pids:
        m = re.search(r"p(\d+)$", pid or "")
        if m:
            number_to_pid[int(m.group(1))] = pid

    docx_paragraph_count = len([p for p in Document(docx_file).paragraphs if p.text.strip()])
    translations = None
    if docx_paragraph_count == len(manifest_pids):
        positional, positional_stats, positional_warnings = parse_positional_docx(docx_file, manifest_pids)
        if positional_stats["marker_mismatches"] == 0:
            translations = positional
            result["alignment"] = "positional"
            result["marker_missing"] = positional_stats["marker_missing"]
            result["marker_matches"] = positional_stats["marker_matches"]
            result["warnings"].extend(positional_warnings)

    if translations is None:
        translations, unmarked, parse_warnings, unknown_numbers = parse_translated_docx(docx_file, number_to_pid)
        result["unmarked"] = unmarked
        result["warnings"].extend(parse_warnings)
        unknown = sorted(set(translations) - set(manifest_pids))
        if unknown or unknown_numbers:
            details = [str(x) for x in sorted(unknown_numbers)] + unknown[:10]
            result["errors"].append("导回 pid 不是导出集合的子集：" + ", ".join(details))
            result["rejected"] = True
            return result
    result["missing"] = sorted(set(manifest_pids) - set(translations), key=lambda x: order.index(x) if x in order else 99999)

    zh_file = zh_dir / f"{letter_id}.json"
    zh_data = load_json(zh_file, {"id": letter_id, "title": f"{letter.get('year')}年致伯克希尔股东信", "paragraphs": []})
    existing_rows = [x for x in zh_data.get("paragraphs", []) if isinstance(x, dict) and x.get("pid")]
    existing = {x["pid"]: x for x in existing_rows}
    changed = False
    cleaned: dict[str, str] = {}

    for pid, raw_text in translations.items():
        text = normalize_punctuation(raw_text)
        text, fix_count = apply_fixes(text, en_by_pid.get(pid, ""), fixes)
        text, dupe_count = dedupe_company_names(text)
        result["fixes"] += fix_count
        result["dedupes"] += dupe_count
        cleaned[pid] = text
        en_len = compact_len(en_by_pid.get(pid, ""))
        zh_len = compact_len(text)
        if en_len and zh_len:
            ratio = en_len / zh_len
            if not MIN_LENGTH_RATIO <= ratio <= MAX_LENGTH_RATIO:
                result["length_warnings"].append(f"{pid}: {ratio:.2f}")

        old = existing.get(pid)
        old_text = old.get("text", "") if old else ""
        old_src = old.get("src") if old else None
        is_missing = not old or not old_text.strip() or "[待译]" in old_text
        can_overwrite = overwrite_source == "youdao" and old_src == "youdao"
        if is_missing or can_overwrite:
            existing[pid] = {"pid": pid, "text": text, "src": "youdao"}
            result["imported"] += 1
            changed = True

    if changed:
        zh_dir.mkdir(parents=True, exist_ok=True)
        ordered = []
        emitted = set()
        for pid in order:
            if pid in existing:
                ordered.append(existing[pid])
                emitted.add(pid)
        for row in existing_rows:
            pid = row["pid"]
            if pid not in emitted and pid in existing:
                ordered.append(existing[pid])
        zh_data["paragraphs"] = ordered
        zh_file.write_text(json.dumps(zh_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import Youdao-translated Word files back into Chinese letter JSON files.")
    parser.add_argument("--in", dest="in_dir", type=Path, default=DEFAULT_IN_DIR, help="directory containing translated .docx files")
    parser.add_argument("--out", dest="manifest_dir", type=Path, default=DEFAULT_MANIFEST_DIR, help="directory containing export manifests")
    parser.add_argument("--zh-dir", dest="zh_dir", type=Path, default=DEFAULT_ZH_DIR, help="Chinese translation JSON directory")
    parser.add_argument("--en-dir", dest="en_dir", type=Path, default=DEFAULT_EN_DIR, help="English letter JSON directory")
    parser.add_argument("--overwrite-source", choices=["youdao"], help="overwrite only paragraphs whose existing src is youdao")
    parser.add_argument("--report", dest="report", type=Path, default=DEFAULT_REPORT, help="Markdown report output path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.in_dir.exists():
        print(f"input directory not found: {args.in_dir}", file=sys.stderr)
        return 1
    files = sorted(p for p in args.in_dir.glob("*.docx") if not p.name.startswith("~$"))
    if not files:
        print(f"no .docx files found in {args.in_dir}", file=sys.stderr)
        return 1

    fixes = load_fixes()
    results = []
    seen_ids = set()
    for path in files:
        match = ID_RE.search(path.name)
        if not match:
            results.append({"id": "<unknown>", "file": path.name, "errors": ["文件名中找不到 bh-YYYY 编号"], "warnings": [], "missing": [], "length_warnings": [], "imported": 0, "unmarked": 0, "fixes": 0, "rejected": True})
            continue
        letter_id = match.group(0)
        if letter_id in seen_ids:
            results.append({"id": letter_id, "file": path.name, "errors": ["同一封信存在多个 docx，此文件已忽略"], "warnings": [], "missing": [], "length_warnings": [], "imported": 0, "unmarked": 0, "fixes": 0, "rejected": True})
            continue
        seen_ids.add(letter_id)
        try:
            results.append(import_letter(letter_id, path, args.en_dir, args.zh_dir, args.manifest_dir, args.overwrite_source, fixes))
        except Exception as e:
            results.append({"id": letter_id, "file": path.name, "errors": [str(e)], "warnings": [], "missing": [], "length_warnings": [], "imported": 0, "unmarked": 0, "fixes": 0, "rejected": True})

    lines = ["# Youdao import report", ""]
    total_imported = 0
    total_missing = 0
    total_unmarked = 0
    total_fixes = 0
    total_dedupes = 0
    has_errors = False
    for r in results:
        total_imported += r.get("imported", 0)
        total_missing += len(r.get("missing", []))
        total_unmarked += r.get("unmarked", 0)
        total_fixes += r.get("fixes", 0)
        total_dedupes += r.get("dedupes", 0)
        has_errors = has_errors or bool(r.get("errors"))
        lines.append(f"## {r.get('id')} — {r.get('file')}")
        lines.append("")
        if r.get("rejected"):
            lines.append("- 状态：拒绝导入")
        else:
            lines.append("- 状态：完成")
        lines.append(f"- 对齐方式：{r.get('alignment', 'marker-merge')}")
        lines.append(f"- 导入段落：{r.get('imported', 0)}")
        lines.append(f"- 缺失 pid：{len(r.get('missing', []))}")
        if r.get("missing"):
            lines.append("  - " + ", ".join(r["missing"]))
        lines.append(f"- 无标记合并段：{r.get('unmarked', 0)}")
        if r.get("alignment") == "positional":
            lines.append(f"- 标记校验：{r.get('marker_matches', 0)} 个匹配；{r.get('marker_missing', 0)} 个被有道省略")
        lines.append(f"- 术语修正：{r.get('fixes', 0)} 处")
        lines.append(f"- 公司名去重：{r.get('dedupes', 0)} 处")
        if r.get("length_warnings"):
            lines.append("- 长度比异常：")
            lines.extend(f"  - {x}" for x in r["length_warnings"])
        if r.get("warnings"):
            lines.append("- 警告：")
            lines.extend(f"  - {x}" for x in r["warnings"])
        if r.get("errors"):
            lines.append("- 错误：")
            lines.extend(f"  - {x}" for x in r["errors"])
        lines.append("")
    lines.insert(2, f"汇总：导入 {total_imported} 段；缺失 {total_missing} 个 pid；无标记合并 {total_unmarked} 段；术语修正 {total_fixes} 处；公司名去重 {total_dedupes} 处。")
    lines.insert(3, "")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"imported {total_imported} paragraphs; missing {total_missing}; unmarked {total_unmarked}; fixes {total_fixes}; dedupes {total_dedupes}")
    print(f"report: {args.report}")
    for r in results:
        if r.get("errors"):
            print(f"{r.get('id')}: {'; '.join(r['errors'])}", file=sys.stderr)
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
