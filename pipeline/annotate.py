from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "content" / "letters" / "en"
OUT = ROOT / "content" / "entities"
GLOSSARY = ROOT / "content" / "glossary.json"
RULES = Path(__file__).with_name("annotate_rules.json")
SUMMARIES = OUT / "summaries.json"
CATS = {"concept": "concepts", "company": "companies", "person": "people"}


def pat(text: str, case_sensitive: bool) -> re.Pattern:
    flags = 0 if case_sensitive else re.I
    return re.compile(rf"(?<![A-Za-z0-9]){re.escape(text)}(?![A-Za-z0-9])", flags)


def main() -> None:
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    summaries = json.loads(SUMMARIES.read_text(encoding="utf-8")) if SUMMARIES.exists() else {}
    letters = []
    for f in sorted(EN.glob("bh-*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        letters.append(d)

    entities = []
    for t in glossary.get("terms", []):
        cat = t.get("category")
        if cat not in CATS:
            continue
        r = rules.get(t["id"], {})
        aliases = [x for x in [t.get("en"), *(t.get("aliases_en") or [])] if x and x not in r.get("disableAliases", [])]
        entities.append({
            "id": t["id"], "category": cat, "zh": t["zh"], "en": t["en"],
            "aliases_en": t.get("aliases_en") or [], "summary": summaries.get(t["id"], f"{t['zh']}是股东信中反复出现的重要{('概念' if cat == 'concept' else '公司' if cat == 'company' else '人物')}。下方按年份列出英文原文中的全部提及，便于追踪巴菲特表述和语境的变化。"),
            "rule": r, "probes": [(x, pat(x, bool(r.get("caseSensitive")))) for x in aliases],
            "exclude": [re.compile(x) for x in r.get("excludePatterns", [])],
            "mentions": [], "letters": set(), "byYear": defaultdict(int),
        })

    para_index: dict[str, list[str]] = {}
    for letter in letters:
        year = letter["year"]
        for p in letter["paragraphs"]:
            text = p["text"]
            for e in entities:
                r = e["rule"]
                if year < r.get("minYear", 0) or year > r.get("maxYear", 9999):
                    continue
                if any(x.search(text) for x in e["exclude"]):
                    continue
                if not any(rx.search(text) for _, rx in e["probes"]):
                    continue
                e["mentions"].append({"pid": p["pid"], "letterId": letter["id"], "year": year})
                e["letters"].add(letter["id"])
                e["byYear"][str(year)] += 1
                para_index.setdefault(p["pid"], []).append(e["id"])

    grouped = {v: [] for v in CATS.values()}
    for e in entities:
        years = sorted(int(y) for y in e["byYear"])
        out = {
            "id": e["id"], "category": e["category"], "zh": e["zh"], "en": e["en"],
            "aliases_en": e["aliases_en"], "summary": e["summary"],
            "letterCount": len(e["letters"]), "paragraphCount": len(e["mentions"]),
            "firstYear": years[0] if years else None, "lastYear": years[-1] if years else None,
            "byYear": dict(sorted(e["byYear"].items())), "mentions": e["mentions"],
        }
        grouped[CATS[e["category"]]].append(out)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in grouped.items():
        rows.sort(key=lambda x: (-x["letterCount"], x["en"]))
        (OUT / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "para_index.json").write_text(json.dumps(para_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, rows in grouped.items():
        print(name, len(rows), "top:", ", ".join(f"{x['id']}={x['letterCount']}" for x in rows[:15]))


if __name__ == "__main__":
    main()
