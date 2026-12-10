from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "content" / "letters" / "en" / "bh-2024.json"
OUT = ROOT / "content" / "data" / "performance.json"


def num(text: str) -> float:
    text = text.strip().replace(",", "")
    neg = text.startswith("(") and text.endswith(")")
    text = text.strip("()%")
    try:
        value = float(text)
    except ValueError as exc:
        raise ValueError(f"cannot parse number {text!r}") from exc
    return -value if neg else value


def main() -> int:
    letter = json.loads(SRC.read_text(encoding="utf-8"))
    tables = [p["text"] for p in letter["paragraphs"] if p["type"] == "table" and "Compounded Annual Gain" in p["text"]]
    if len(tables) != 1:
        print(f"expected exactly one performance table, got {len(tables)}", file=sys.stderr)
        return 1
    text = tables[0]
    rows = []
    for line in text.splitlines():
        m = re.match(r"\s*(19\d\d|20\d\d)\s+", line)
        if not m:
            continue
        year = int(m.group(1))
        tail = line[m.end():]
        nums = re.findall(r"\(-?\d[\d,]*(?:\.\d+)?\)%?|-?\d[\d,]*(?:\.\d+)?%?", tail)
        if len(nums) < 2:
            raise ValueError(f"year {year}: expected two numeric values, got {nums}")
        rows.append({"year": year, "berkshire": num(nums[-2]), "sp500": num(nums[-1])})
    expected = list(range(1965, 2025))
    actual = [r["year"] for r in rows]
    if actual != expected:
        raise ValueError(f"expected continuous years 1965-2024, got {actual}")
    if len(rows) != 60:
        raise ValueError(f"expected 60 rows, got {len(rows)}")

    def summary(label: str) -> tuple[float, float]:
        line = next((x for x in text.splitlines() if label in x), None)
        if line is None:
            raise ValueError(f"missing {label}")
        nums = re.findall(r"-?\d[\d,]*(?:\.\d+)?%", line)
        if len(nums) < 2:
            raise ValueError(f"{label}: expected two percentages")
        return num(nums[-2]), num(nums[-1])

    cagr_b, cagr_s = summary("Compounded Annual Gain")
    overall_b, overall_s = summary("Overall Gain")
    out = {
        "source": "bh-2024",
        "rows": rows,
        "cagr": {"berkshire": cagr_b, "sp500": cagr_s},
        "overall": {"berkshire": overall_b, "sp500": overall_s},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"performance extraction failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
