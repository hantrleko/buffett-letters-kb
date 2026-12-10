"""Apply structured B2 glossary actions to Chinese letter JSON files.

Actions live in .artifacts/b2_actions.json, keyed as "pid|probe".
FIX actions contain scoped literal/regex edits. ACCEPT actions are written to
pipeline/glossary_accept.json. USER actions are only recorded.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / ".artifacts"
ZH = ROOT / "content" / "letters" / "zh"
ACTIONS_PATH = ART / "b2_actions.json"
LOG_PATH = ART / "b2_fix_log.json"
ACCEPT_PATH = ROOT / "pipeline" / "glossary_accept.json"


def load_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def key(pid, probe):
    return f"{pid}|{probe}"


def main():
    rows = load_json(ART / "b2_worklist.json", [])
    valid_keys = {key(r["pid"], r["probe"]) for r in rows}
    actions = load_json(ACTIONS_PATH, {})
    unknown = sorted(set(actions) - valid_keys)
    if unknown:
        raise SystemExit(f"unknown action keys: {unknown[:5]}")

    by_pid = {}
    for k, a in actions.items():
        if a.get("action") == "FIX":
            pid = k.split("|", 1)[0]
            by_pid.setdefault(pid, []).append((k, a))

    log = load_json(LOG_PATH, {})
    errors = []
    changed_files = {}

    # Group rows by letter file, then apply all pid-scoped edits once.
    rowinfo = {r["pid"]: r for r in rows}
    for pid, items in sorted(by_pid.items()):
        info = rowinfo.get(pid)
        if not info:
            errors.append((pid, "pid not in worklist"))
            continue
        lid = info["lid"]
        zpath = ZH / f"{lid}.json"
        data = changed_files.get(str(zpath))
        if data is None:
            data = json.loads(zpath.read_text(encoding="utf-8"))
            changed_files[str(zpath)] = data
        para = next((p for p in data["paragraphs"] if p.get("pid") == pid), None)
        if not para:
            errors.append((pid, "paragraph missing"))
            continue
        if para.get("src") == "human" or info.get("type") == "table" or para.get("type") == "table":
            errors.append((pid, "FIX requested for protected human/table paragraph"))
            continue
        for k, a in items:
            prior = log.get(k, {})
            if prior.get("edits") and any(x.get("count", 0) > 0 for x in prior.get("edits", [])):
                continue
            entry = log.setdefault(k, {"action": "FIX", "edits": [], "reason": a.get("reason", "")})
            action_replacements = 0
            for e in a.get("edits", []):
                oldtext = para["text"]
                if e.get("regex"):
                    newtext, n = re.subn(e["from"], e["to"], oldtext)
                else:
                    n = oldtext.count(e["from"])
                    newtext = oldtext.replace(e["from"], e["to"])
                if n == 0:
                    continue
                action_replacements += n
                para["text"] = newtext
                pos = max(0, newtext.find(e["to"]) - 45)
                snippet = newtext[pos:pos + 130]
                oldpos = max(0, oldtext.find(e["from"]) - 45) if not e.get("regex") else pos
                oldsnip = oldtext[oldpos:oldpos + 130]
                entry["edits"].append({"from": e["from"], "to": e["to"], "regex": bool(e.get("regex")), "count": n, "before": oldsnip, "after": snippet})
            if action_replacements == 0 and not a.get("shared_with"):
                errors.append((pid, f"no edit matched in {k}"))

    if errors:
        for err in errors[:30]:
            print("ERROR", err[0], err[1])
        raise SystemExit(f"{len(errors)} action errors; no files written")

    for pathstr, data in changed_files.items():
        Path(pathstr).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    accept = {}
    reasons = {}
    for k, a in sorted(actions.items()):
        pid, probe = k.split("|", 1)
        if a.get("action") == "ACCEPT":
            accept.setdefault(pid, [])
            if probe not in accept[pid]:
                accept[pid].append(probe)
            reasons[k] = a.get("reason", "")
    ACCEPT_PATH.write_text(json.dumps(accept, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Record action metadata for report generation.
    for k, a in actions.items():
        entry = log.setdefault(k, {"action": a.get("action"), "edits": [], "reason": a.get("reason", "")})
        entry["action"] = a.get("action")
        entry["reason"] = a.get("reason", "")
        if a.get("action") == "USER":
            entry["user_reason"] = a.get("user_reason", a.get("reason", ""))
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    counts = {}
    for a in actions.values():
        counts[a.get("action", "?")] = counts.get(a.get("action", "?"), 0) + 1
    print(f"actions {len(actions)} {counts}; accept entries {sum(len(v) for v in accept.values())}; zh files written {len(changed_files)}")


if __name__ == "__main__":
    main()
