from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIPELINE = Path(__file__).resolve().parent
EN = ROOT / "content" / "letters" / "en"
ZH = ROOT / "content" / "letters" / "zh"
GLOSSARY = ROOT / "content" / "glossary.json"
REPORTS = PIPELINE / "reports"
TYPES = {"h", "p", "li", "table"}
MIN_LENGTH_RATIO = 1.2
MAX_LENGTH_RATIO = 6.0
LENGTH_CHECK_MIN_EN_CHARS = 200
GLOSSARY_CATEGORIES = {"concept", "company", "person", "term"}
GLOSSARY_IGNORE = {
    "charlie",
    "greg",
    "ted",
    "todd",
    "debt",
    "directors",
    "ceo",
    "managers",
    "berkshire",
}

errors: list[str] = []
glossary_warnings: list[str] = []
length_warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def compact_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def word_pattern(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", re.I)


def load_glossary_terms() -> list[dict]:
    if not GLOSSARY.exists():
        return []
    try:
        data = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    except Exception:
        return []
    raw_terms = []
    for index, term in enumerate(data.get("terms", [])):
        if term.get("category") not in GLOSSARY_CATEGORIES:
            continue
        probes = [term.get("en", ""), *term.get("aliases_en", [])]
        probes = [x for x in probes if x and x.lower() not in GLOSSARY_IGNORE]
        if probes and term.get("zh"):
            zh_forms = [term["zh"], *[x for x in term.get("zh_alt", []) if isinstance(x, str) and x]]
            raw_terms.append({"index": index, "zh": term["zh"], "zh_forms": zh_forms, "category": term["category"], "probes": probes})

    priority = {"term": 4, "company": 3, "person": 2, "concept": 1}
    owners: dict[str, tuple[int, int]] = {}
    for term in raw_terms:
        for probe in term["probes"]:
            key = probe.lower()
            rank = (priority.get(term["category"], 0), -term["index"])
            if key not in owners or rank > owners[key]:
                owners[key] = rank

    terms = []
    for term in raw_terms:
        rank = (priority.get(term["category"], 0), -term["index"])
        probes = [x for x in term["probes"] if owners[x.lower()] == rank]
        if probes:
            terms.append({"zh": term["zh"], "zh_forms": term["zh_forms"], "probes": [(x, word_pattern(x)) for x in probes]})
    return terms


def load_company_zh_names() -> list[str]:
    if not GLOSSARY.exists():
        return []
    try:
        data = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    except Exception:
        return []
    names = {x.get("zh", "") for x in data.get("terms", []) if x.get("category") == "company" and x.get("zh")}
    return sorted(names, key=len, reverse=True)


def company_duplication_warnings(text: str, company_names: list[str]) -> list[str]:
    warnings = []
    for zh in company_names:
        for suffix_len in (3, 2):
            if len(zh) < suffix_len:
                continue
            suffix = zh[-suffix_len:]
            for repeat_len in range(suffix_len, 1, -1):
                repeated = suffix[:repeat_len]
                if zh + repeated in text:
                    warnings.append(f"{zh}{repeated}")
    return warnings


def load_glossary_accept() -> dict[str, set[str]]:
    path = PIPELINE / "glossary_accept.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(pid): {str(probe).lower() for probe in probes if isinstance(probe, str)}
        for pid, probes in data.items()
        if isinstance(probes, list)
    }


def validate_zh(f: Path, ps: list[dict], glossary_terms: list[dict], company_names: list[str], accepted: dict[str, set[str]]) -> None:
    zf = ZH / f.name
    lid = f.stem
    if not zf.exists():
        return
    try:
        z = json.loads(zf.read_text(encoding="utf-8"))
    except Exception as e:
        err(f"zh/{zf.name}: invalid JSON: {e}")
        return
    if z.get("id") != lid:
        err(f"zh/{zf.name}: id mismatch")
    zps = z.get("paragraphs")
    if not isinstance(zps, list):
        err(f"zh/{zf.name}: paragraphs missing")
        return
    zpids = [x.get("pid") if isinstance(x, dict) else None for x in zps]
    en_pids = [x["pid"] for x in ps]
    extra_pids = sorted(set(zpids) - set(en_pids))
    if extra_pids:
        err(f"zh/{zf.name}: contains pids missing from English: {', '.join(extra_pids[:5])}")
    if len(zpids) != len(set(zpids)):
        err(f"zh/{zf.name}: duplicate pids")
    zmap = {x.get("pid"): x.get("text") for x in zps if isinstance(x, dict)}
    enmap = {x["pid"]: x for x in ps}
    for x in zps:
        if not isinstance(x, dict) or not isinstance(x.get("text"), str):
            err(f"zh/{zf.name}: malformed paragraph")
            continue
        pid = x.get("pid")
        text = x["text"]
        src = x.get("src")
        if src is not None and src not in {"model", "youdao", "human"}:
            err(f"zh/{zf.name}: {pid} invalid src {src}")
        if "[待译]" in text:
            err(f"zh/{zf.name}: {pid} contains untranslated placeholder")
        en = enmap.get(pid)
        if not en:
            continue
        if en.get("type") != "table" and not text.strip():
            err(f"zh/{zf.name}: {pid} empty non-table translation")
        en_len = compact_len(en.get("text", ""))
        zh_len = compact_len(text)
        if en.get("type") != "table" and en_len >= LENGTH_CHECK_MIN_EN_CHARS and zh_len:
            ratio = en_len / zh_len
            if not MIN_LENGTH_RATIO <= ratio <= MAX_LENGTH_RATIO:
                msg = f"zh/{zf.name}: {pid} suspicious length ratio {ratio:.2f} (en/zh)"
                if x.get("src") == "youdao":
                    length_warnings.append(msg)
                else:
                    err(msg)
        if en.get("type") == "table":
            continue
        for duplicated in company_duplication_warnings(text, company_names):
            glossary_warnings.append(f"{lid} {pid}: duplicated company suffix `{duplicated}`")
        for term in glossary_terms:
            hit = None
            for probe, pattern in term["probes"]:
                if pattern.search(en.get("text", "")):
                    hit = probe
                    break
            if hit and not any(form in text for form in term["zh_forms"]):
                if hit.lower() in accepted.get(pid, set()):
                    continue
                glossary_warnings.append(f"{lid} {pid}: English has `{hit}` but Chinese lacks `{term['zh']}`")


def main() -> int:
    glossary_terms = load_glossary_terms()
    accepted = load_glossary_accept()
    company_names = load_company_zh_names()
    en_files = sorted(EN.glob("bh-*.json"))
    if not en_files:
        err("no English letter files found")
    for f in en_files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            err(f"{f.name}: invalid JSON: {e}")
            continue
        lid = f.stem
        m = re.fullmatch(r"bh-((?:19|20)\d\d)", lid)
        if not m:
            err(f"{f.name}: invalid id in filename")
            continue
        year = int(m.group(1))
        if d.get("id") != lid:
            err(f"{f.name}: id mismatch")
        if d.get("author") != "buffett" or d.get("series") != "berkshire":
            err(f"{f.name}: author/series mismatch")
        if d.get("year") != year:
            err(f"{f.name}: year mismatch")
        if not isinstance(d.get("title"), str) or not d["title"]:
            err(f"{f.name}: missing title")
        if not isinstance(d.get("sourceUrl"), str) or not d["sourceUrl"].startswith("http"):
            err(f"{f.name}: missing/invalid sourceUrl")
        if "date" in d and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d["date"])):
            err(f"{f.name}: invalid date")
        ps = d.get("paragraphs")
        if not isinstance(ps, list) or not ps:
            err(f"{f.name}: paragraphs missing/empty")
            continue
        seen = set()
        width = 3 if len(ps) <= 999 else 4
        for i, p in enumerate(ps, 1):
            if not isinstance(p, dict):
                err(f"{f.name}: paragraph {i} is not object")
                continue
            want = f"{lid}-p{str(i).zfill(width)}"
            if p.get("pid") != want:
                err(f"{f.name}: paragraph {i} pid {p.get('pid')} expected {want}")
            if p.get("pid") in seen:
                err(f"{f.name}: duplicate pid {p.get('pid')}")
            seen.add(p.get("pid"))
            if p.get("type") not in TYPES:
                err(f"{f.name}: {p.get('pid')} invalid type")
            if not isinstance(p.get("text"), str) or not p.get("text", "").strip():
                err(f"{f.name}: {p.get('pid')} empty text")
        validate_zh(f, ps, glossary_terms, company_names, accepted)

    perf_file = ROOT / "content" / "data" / "performance.json"
    if perf_file.exists():
        try:
            perf = json.loads(perf_file.read_text(encoding="utf-8"))
            rows = perf.get("rows", [])
            if len(rows) != 60:
                err(f"performance.json: expected 60 rows, got {len(rows)}")
            if [x.get("year") for x in rows] != list(range(1965, 2025)):
                err("performance.json: years are not continuous 1965-2024")
            for x in rows:
                if not isinstance(x.get("berkshire"), (int, float)) or not isinstance(x.get("sp500"), (int, float)):
                    err(f"performance.json: non-numeric row for {x.get('year')}")
            for section in ["cagr", "overall"]:
                if not all(isinstance(perf.get(section, {}).get(k), (int, float)) for k in ["berkshire", "sp500"]):
                    err(f"performance.json: missing numeric {section} values")
        except Exception as e:
            err(f"performance.json: invalid JSON: {e}")

    en_pid_sets = {}
    for f in en_files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            en_pid_sets[f.stem] = {p.get("pid") for p in d.get("paragraphs", []) if isinstance(p, dict)}
        except Exception:
            pass
    paths_file = ROOT / "content" / "paths.json"
    if paths_file.exists():
        try:
            paths = json.loads(paths_file.read_text(encoding="utf-8"))
            for path in paths:
                if not 3 <= len(path.get("steps", [])) <= 10:
                    err(f"paths.json: {path.get('id')} must have 3-10 steps")
                for step in path.get("steps", []):
                    pid = step.get("pid")
                    lid = step.get("letterId")
                    if pid:
                        lid = "-".join(pid.split("-")[:2])
                        if lid not in en_pid_sets or pid not in en_pid_sets.get(lid, set()):
                            err(f"paths.json: {path.get('id')} references missing pid {pid}")
                    elif lid not in en_pid_sets:
                        err(f"paths.json: {path.get('id')} references missing letter {lid}")
        except Exception as e:
            err(f"paths.json: invalid JSON: {e}")

    entities_dir = ROOT / "content" / "entities"
    for ef in sorted(entities_dir.glob("*.json")) if entities_dir.exists() else []:
        if ef.name in {"summaries.json", "para_index.json"}:
            continue
        try:
            rows = json.loads(ef.read_text(encoding="utf-8"))
        except Exception as e:
            err(f"entities/{ef.name}: invalid JSON: {e}")
            continue
        for row in rows:
            eid = row.get("id", "<unknown>") if isinstance(row, dict) else "<malformed>"
            for m in row.get("mentions", []) if isinstance(row, dict) else []:
                lid = m.get("letterId")
                pid = m.get("pid")
                if lid not in en_pid_sets:
                    err(f"entities/{ef.name}: {eid} mention {pid} references missing letter {lid}")
                elif pid not in en_pid_sets[lid]:
                    err(f"entities/{ef.name}: {eid} mention {pid} missing from en/{lid}.json")
    para_index = entities_dir / "para_index.json"
    if para_index.exists():
        try:
            pi = json.loads(para_index.read_text(encoding="utf-8"))
            all_pids = set().union(*en_pid_sets.values()) if en_pid_sets else set()
            for pid in pi:
                if pid not in all_pids:
                    err(f"entities/para_index.json: key {pid} missing from English letters")
        except Exception as e:
            err(f"entities/para_index.json: invalid JSON: {e}")

    REPORTS.mkdir(parents=True, exist_ok=True)
    accepted_count = sum(len(x) for x in accepted.values())
    report_lines = ["# Glossary consistency report", "", f"Accepted glossary exceptions: {accepted_count}", ""]
    if glossary_warnings:
        counts = defaultdict(int)
        for warning in glossary_warnings:
            counts[warning.split(":", 1)[0].split()[0]] += 1
        report_lines.append(f"Total warnings: {len(glossary_warnings)}")
        report_lines.append("")
        report_lines.append("## Counts by letter")
        report_lines.append("")
        for lid, count in sorted(counts.items()):
            report_lines.append(f"- {lid}: {count}")
        report_lines.append("")
        report_lines.append("## Warnings")
        report_lines.append("")
        report_lines.extend(f"- {x}" for x in glossary_warnings)
    else:
        report_lines.append("No glossary warnings.")
    if length_warnings:
        report_lines.append("")
        report_lines.append("## Youdao length-ratio warnings")
        report_lines.append("")
        report_lines.extend(f"- {x}" for x in length_warnings)
    (REPORTS / "glossary_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    if errors:
        print("VALIDATION FAILED")
        for x in errors:
            print("-", x)
        return 1
    warning_total = len(glossary_warnings) + len(length_warnings)
    print(f"VALIDATION PASSED: {len(en_files)} English letters checked; {warning_total} warnings ({len(glossary_warnings)} glossary, {len(length_warnings)} length)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
