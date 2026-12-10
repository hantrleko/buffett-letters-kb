from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENT = ROOT / "content" / "entities"
OUT = ROOT / "content" / "data" / "graph.json"


def main() -> None:
    entities = []
    for kind in ["concepts", "companies", "people"]:
        for e in json.loads((ENT / f"{kind}.json").read_text(encoding="utf-8")):
            entities.append({**e, "kind": kind})
    by_id = {e["id"]: e for e in entities}
    para_index = json.loads((ENT / "para_index.json").read_text(encoding="utf-8"))
    letters = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "content" / "letters" / "en").glob("bh-*.json")}
    pid_year = {p["pid"]: d["year"] for d in letters.values() for p in d["paragraphs"]}

    edge_years: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for pid, ids in para_index.items():
        ids = sorted(set(ids))
        year = str(pid_year[pid])
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                edge_years[(a, b)][year] += 1

    candidates = []
    for (a, b), years in edge_years.items():
        weight = sum(years.values())
        if weight >= 3:
            candidates.append({"source": a, "target": b, "weight": weight, "byYear": dict(sorted(years.items()))})
    candidates.sort(key=lambda x: -x["weight"])
    degree = defaultdict(int)
    edges = []
    for edge in candidates:
        if degree[edge["source"]] >= 15 or degree[edge["target"]] >= 15:
            continue
        edges.append(edge)
        degree[edge["source"]] += 1
        degree[edge["target"]] += 1

    nodes = []
    for i, e in enumerate(sorted(entities, key=lambda x: x["id"])):
        angle = i * 2.399963
        radius = 30 + i % 17
        nodes.append({
            "id": e["id"], "kind": e["kind"], "zh": e["zh"], "en": e["en"], "summary": e["summary"],
            "letterCount": e["letterCount"], "byYear": e["byYear"],
            "x": round(math.cos(angle) * radius, 3), "y": round(math.sin(angle) * radius, 3),
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {OUT}: {len(nodes)} nodes, {len(edges)} edges")


if __name__ == "__main__":
    main()
