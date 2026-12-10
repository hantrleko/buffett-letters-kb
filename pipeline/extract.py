from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pdfplumber
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
PIPELINE = Path(__file__).resolve().parent
RAW = PIPELINE / "raw"
OUT = ROOT / "content" / "letters" / "en"
REPORTS = PIPELINE / "reports"
BASE_URL = "https://www.berkshirehathaway.com/letters/"

QUOTE_MAP = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"',
    "\u2032": "'", "\u2033": '"', "\u00a0": " ",
})

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE_RE = re.compile(rf"\b({MONTHS})\s+(\d{{1,2}}),\s+((?:19|20)\d\d)\b")


@dataclass
class Para:
    type: str
    text: str


def normalize_unicode(s: str) -> str:
    s = unicodedata.normalize("NFC", s).translate(QUOTE_MAP)
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    return s


def clean_inline(s: str) -> str:
    s = normalize_unicode(s)
    s = re.sub(r"[\t\f\v]+", " ", s)
    return re.sub(r" {2,}", " ", s).strip()


def merge_lines(lines: list[str]) -> str:
    out = ""
    for raw in lines:
        part = clean_inline(raw)
        if not part:
            continue
        if not out:
            out = part
        elif out.endswith("-") and re.search(r"[A-Za-z]-$", out) and re.match(r"^[a-z]", part):
            out = out[:-1] + part
        else:
            out += " " + part
    return re.sub(r"\s+", " ", out).strip()


def numeric_tokens(x: str) -> int:
    return len(re.findall(r"(?:\(?\$?\d[\d,.]*\)?%?)", x))


def has_column_gap(x: str) -> bool:
    # Fixed-width tables separate columns by large gaps or dot leaders.  Two
    # spaces after sentence punctuation are common in typewritten prose and do not count.
    leader = bool(re.search(r"(?:\.\s*){5,}|_{4,}|={4,}", x))
    if leader:
        return True
    for match in re.finditer(r"\S( +)\S", x):
        gap = len(match.group(1))
        if gap >= 3 or (gap == 2 and match.group(0)[0] not in ".!?,:;"):
            return True
    return False


def is_core_table_line(x: str) -> bool:
    c = normalize_unicode(x).rstrip()
    dotted = bool(re.search(r"(?:\.\s*){5,}|_{4,}|={4,}|-{4,}", c))
    return has_column_gap(c) and (numeric_tokens(c) >= 3 or (dotted and numeric_tokens(c) >= 1))


def tableish_neighbor(x: str) -> bool:
    c = normalize_unicode(x).rstrip()
    return has_column_gap(c) or bool(re.fullmatch(r"[\s\-=_]+", c)) or numeric_tokens(c) >= 3


def split_embedded_tables(lines: list[str]) -> list[tuple[str, list[str]]]:
    """Split fixed-width numeric table runs out of a larger preformatted block."""
    core = [i for i, line in enumerate(lines) if is_core_table_line(line)]
    if not core:
        return [("block", lines)]
    runs: list[list[int]] = []
    for i in core:
        if runs and i <= runs[-1][-1] + 2:
            runs[-1].append(i)
        else:
            runs.append([i])
    pieces: list[tuple[str, list[str]]] = []
    cursor = 0
    for run in runs:
        start, end = run[0], run[-1]
        while start > 0 and start > cursor and tableish_neighbor(lines[start - 1]) and len(clean_inline(lines[start - 1])) < 120:
            start -= 1
        while end + 1 < len(lines) and tableish_neighbor(lines[end + 1]) and len(clean_inline(lines[end + 1])) < 120:
            end += 1
        if end - start + 1 < 3:
            continue
        if start > cursor:
            pieces.append(("block", lines[cursor:start]))
        pieces.append(("table", lines[start:end + 1]))
        cursor = end + 1
    if cursor < len(lines):
        pieces.append(("block", lines[cursor:]))
    return pieces or [("block", lines)]


def is_table_block(lines: list[str]) -> bool:
    useful = [normalize_unicode(x).rstrip() for x in lines if clean_inline(x)]
    if len(useful) < 3:
        return False
    wide_gap = sum(1 for x in useful if has_column_gap(x))
    numeric_cols = sum(1 for x in useful if numeric_tokens(x) >= 3)
    year_header = sum(1 for x in useful if len(re.findall(r"\b(?:19|20)\d\d\b", x)) >= 2)
    mostly_short = sum(1 for x in useful if len(x) < 150) / len(useful)
    return len(useful) >= 4 and (wide_gap >= max(2, len(useful) // 3)) and (numeric_cols >= 2 or year_header >= 1) and mostly_short > 0.7


def is_heading(text: str) -> bool:
    if len(text) > 95 or len(text.split()) > 13 or re.search(r"(?:\.\s*){5,}|-{4,}|_{4,}|={4,}", text):
        return False
    if re.search(r"[.!?;]$", text):
        return False
    if re.search(r"\b(?:19|20)\d\d\b", text) and len(text) > 35:
        return False
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    upper_ratio = sum(c.isupper() for c in letters) / len(letters)
    words = re.findall(r"[A-Za-z][A-Za-z'&-]*", text)
    significant = [w for w in words if w.lower() not in {"a", "an", "and", "as", "at", "by", "for", "in", "of", "on", "or", "the", "to", "vs", "with"}]
    titleish = bool(words) and bool(significant) and sum(w[:1].isupper() for w in significant) / len(significant) >= 0.65
    return upper_ratio > 0.65 or titleish or text.strip().endswith(":")


LEGACY_BULLET_RE = re.compile(r"^(?:o|•|·)\s+(?=[A-Z0-9\"'])")


def strip_legacy_bullet(text: str) -> tuple[bool, str]:
    if LEGACY_BULLET_RE.match(text):
        return True, LEGACY_BULLET_RE.sub("", text, count=1).strip()
    return False, text


def is_list_item(text: str) -> bool:
    return bool(re.match(r"^(?:\(\d{1,2}\)|\d{1,2}[.)]|[a-z][.)]|•)\s*", text))


def merge_marker_blocks(blocks: list[list[str]]) -> list[list[str]]:
    merged: list[list[str]] = []
    i = 0
    while i < len(blocks):
        block = blocks[i]
        marker = clean_inline(block[0]) if len(block) == 1 and block else ""
        if len(block) == 1 and re.fullmatch(r"(?:•|\(\d{1,2}\)|\d{1,2}[.)]|[a-z][.)])", marker) and i + 1 < len(blocks):
            merged.append(block + blocks[i + 1])
            i += 2
        else:
            merged.append(block)
            i += 1
    return merged


def classify_blocks(blocks: list[list[str]]) -> list[Para]:
    paras: list[Para] = []
    for original in merge_marker_blocks(blocks):
        lines = [normalize_unicode(x).rstrip() for x in original]
        lines = [x for x in lines if clean_inline(x)]
        if not lines:
            continue
        for kind, piece in split_embedded_tables(lines):
            if not piece:
                continue
            if kind == "table" or is_table_block(piece):
                text = "\n".join(re.sub(r"[\t\f\v]+", " ", x).rstrip() for x in piece).strip("\n")
                paras.append(Para("table", text))
                continue
            text = merge_lines(piece)
            if not text:
                continue
            typ = "h" if is_heading(text) else ("li" if is_list_item(text) else "p")
            paras.append(Para(typ, text))
    return paras


def split_blank_lines(text: str) -> list[list[str]]:
    blocks: list[list[str]] = []
    cur: list[str] = []
    for line in normalize_unicode(text).split("\n"):
        if clean_inline(line):
            cur.append(line)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    return blocks


def html_table_text(table) -> str:
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells = [re.sub(r"\s+", " ", cell.get_text(" ", strip=True)) for cell in tr.find_all(["th", "td"], recursive=False)]
        if cells:
            rows.append(cells)
    if not rows:
        return ""
    cols = max(len(row) for row in rows)
    widths = [0] * cols
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    lines = []
    for row in rows:
        padded = [cell.ljust(widths[i]) for i, cell in enumerate(row + [""] * (cols - len(row)))]
        lines.append("   ".join(padded).rstrip())
    return "\n".join(lines)


def extract_html(path: Path) -> tuple[list[Para], str]:
    raw = path.read_bytes()
    html = ""
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            html = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav"]):
        tag.decompose()
    body = soup.body or soup
    pres = body.find_all("pre")
    pre_text_len = sum(len(p.get_text()) for p in pres)
    body_text_len = len(body.get_text())
    if pres and pre_text_len / max(1, body_text_len) > 0.75:
        # Early letters are one large typewritten PRE document.
        text = "\n\n".join(p.get_text() for p in pres)
    else:
        # A few 1990s letters mix HTML prose with PRE financial tables.  Keep
        # document order and make every block-level element a paragraph boundary.
        for table in body.find_all("table"):
            rendered = html_table_text(table)
            table.replace_with("\n" + rendered + "\n\n" if rendered else "")
        for br in body.find_all("br"):
            br.replace_with("\n")
        for tag in body.find_all(["p", "div", "tr", "table", "h1", "h2", "h3", "h4", "li", "blockquote", "pre"]):
            tag.insert_after("\n\n")
        text = body.get_text("")
    lines = []
    for line in normalize_unicode(text).split("\n"):
        c = clean_inline(line)
        if c.lower() in {"back", "home", "berkshire hathaway home page", "letters to shareholders"}:
            continue
        lines.append(line)
    return classify_blocks(split_blank_lines("\n".join(lines))), "\n".join(lines)


def repeated_edge_lines(pages: list[list[str]]) -> set[str]:
    candidates: dict[str, int] = {}
    for lines in pages:
        edges = [clean_inline(x) for x in (lines[:2] + lines[-2:]) if clean_inline(x)]
        for x in set(edges):
            candidates[x] = candidates.get(x, 0) + 1
    threshold = max(2, int(len(pages) * 0.35))
    return {x for x, n in candidates.items() if n >= threshold and len(x) < 100}


def leading_spaces(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def merge_fragment_blocks(blocks: list[list[str]]) -> list[list[str]]:
    merged: list[list[str]] = []
    for block in blocks:
        if merged:
            prev = clean_inline(merged[-1][-1])
            nxt = clean_inline(block[0]) if block else ""
            open_clause = bool(re.search(r"[,;–—-]$|\b(?:and|or|the|a|an|to|of|in|that)$", prev, re.I))
            lowercase_continuation = bool(re.match(r"^[a-z]", nxt))
            no_sentence_end = not re.search(r"[.!?][\"')\]]*$", prev)
            if (open_clause or (no_sentence_end and lowercase_continuation)) and not is_heading(nxt):
                merged[-1].extend(block)
                continue
        merged.append(block)
    return merged


def split_pdf_blocks(stream: list[str]) -> list[list[str]]:
    nonempty = [x for x in stream if clean_inline(x)]
    counts = Counter(leading_spaces(x) for x in nonempty)
    frequent = [indent for indent, n in counts.items() if n >= max(3, int(len(nonempty) * 0.025))]
    baseline = min(frequent) if frequent else 0
    rough: list[list[str]] = []
    cur: list[str] = []
    for index, line in enumerate(stream):
        if not clean_inline(line):
            next_line = ""
            for candidate in stream[index + 1:]:
                if clean_inline(candidate):
                    next_line = candidate
                    break
            inside_table = bool(cur and next_line and is_core_table_line(cur[-1]) and is_core_table_line(next_line))
            if cur and not inside_table:
                rough.append(cur)
                cur = []
            continue
        indent = leading_spaces(line)
        if clean_inline(line).upper() == "BERKSHIRE HATHAWAY INC.":
            if cur:
                rough.append(cur)
            cur = [line]
            rough.append(cur)
            cur = []
            continue
        if cur:
            prev = cur[-1]
            centered = indent >= baseline + 10
            prev_centered = leading_spaces(prev) >= baseline + 10
            table_continuation = tableish_neighbor(line) and tableish_neighbor(prev)
            paragraph_indent = indent >= baseline + 3
            if paragraph_indent and not table_continuation and not (centered and prev_centered) and not is_core_table_line(line):
                rough.append(cur)
                cur = []
        cur.append(line)
    if cur:
        rough.append(cur)
    return merge_fragment_blocks(rough)


def extract_pdf(path: Path) -> tuple[list[Para], str]:
    pages: list[list[str]] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text(layout=True, x_tolerance=1, y_tolerance=3) or ""
            pages.append(normalize_unicode(text).split("\n"))
    repeated = repeated_edge_lines(pages)
    stream: list[str] = []
    for lines in pages:
        while lines and not clean_inline(lines[0]):
            lines.pop(0)
        while lines and not clean_inline(lines[-1]):
            lines.pop()
        for line in lines:
            c = clean_inline(line)
            if not c:
                stream.append("")
                continue
            if c in repeated:
                continue
            if re.fullmatch(r"(?:page\s+)?\d{1,3}", c, re.I):
                continue
            if re.fullmatch(r"[-–—\s]*\d{1,3}[-–—\s]*", c):
                continue
            stream.append(line)
    return classify_blocks(split_pdf_blocks(stream)), "\n".join(stream)


TABLE_NOTE_RE = re.compile(
    r"^(?:\(?in \$? millions\)?|\(dollars in millions\)|\(000s omitted\)|earnings \(in millions\)|owned \(in millions\)|\(in \$ millions\).*)$",
    re.I,
)
TABLE_HEADER_FRAGMENT_RE = re.compile(
    r"(?:\(in \$?\s*millions\)|\(dollars in millions\)|\(000s omitted\)|-{4,}|^no\. of shares\b|^source:\s)",
    re.I,
)


def merge_para_text(a: str, b: str, table: bool = False) -> str:
    return (a.rstrip() + ("\n" if table else " ") + b.lstrip()).strip()


def postprocess_paras(paras: list[Para]) -> list[Para]:
    """Repair recurring table captions, source lines, and cross-page fragments."""
    out: list[Para] = []
    i = 0
    while i < len(paras):
        p = paras[i]
        text = p.text.strip()
        # Repeated PDF letterhead, rather than part of the letter text.
        if p.type == "p" and text == "BERKSHIRE HATHAWAY INC.":
            i += 1
            continue
        # Short unit/caption fragments belong to the adjacent fixed-width table.
        if p.type != "table" and len(text) < 240 and TABLE_HEADER_FRAGMENT_RE.search(text):
            if i + 1 < len(paras) and paras[i + 1].type == "table":
                nxt = paras[i + 1]
                paras[i + 1] = Para("table", merge_para_text(text, nxt.text, table=True))
                i += 1
                continue
            if out and out[-1].type == "table":
                out[-1].text = merge_para_text(out[-1].text, text, table=True)
                i += 1
                continue
        # A short continuation after an unfinished sentence is normally a page-break fragment.
        if p.type == "p" and (len(text) < 40 or re.match(r"^[a-z\"']", text)) and out and out[-1].type == "p":
            prev = out[-1].text.rstrip()
            if prev and not re.search(r"[.!?][\"')\]]*$", prev):
                out[-1].text = merge_para_text(prev, text)
                i += 1
                continue
        out.append(p)
        i += 1

    # PDF performance tables are sometimes continued on the next page with the
    # same column header and repeated page captions.  Rejoin the rows and drop
    # only the repeated captions between the two table fragments.
    skip: set[int] = set()
    for i, p in enumerate(out):
        if i in skip or p.type != "table":
            continue
        first = p.text.split("\n", 1)[0].strip()
        if "year" not in first.lower():
            continue
        for j in range(i + 1, min(i + 6, len(out))):
            if out[j].type == "table":
                other_first = out[j].text.split("\n", 1)[0].strip()
                between = out[i + 1:j]
                if other_first == first and all(x.type in {"h", "p"} for x in between):
                    continuation = out[j].text.split("\n")[1:]
                    if continuation:
                        p.text = p.text.rstrip() + "\n" + "\n".join(continuation)
                    skip.add(j)
                    skip.update(k for k in range(i + 1, j) if out[k].type == "h")
                break

    deduped: list[Para] = []
    for i, p in enumerate(out):
        if i in skip:
            continue
        if p.type == "table" and deduped and deduped[-1].type == "table":
            previous_lines = {x.strip() for x in deduped[-1].text.split("\n") if x.strip()}
            current_lines = [x.strip() for x in p.text.split("\n") if x.strip()]
            if current_lines and all(x in previous_lines for x in current_lines):
                continue
        deduped.append(p)
    return deduped


def apply_overrides(items: list[dict], lid: str) -> list[dict]:
    path = PIPELINE / "overrides" / f"{lid}.json"
    if not path.exists():
        return items
    spec = json.loads(path.read_text(encoding="utf-8"))
    by_pid = {x["pid"]: x for x in items}
    for pid, text in spec.get("replace", {}).items():
        if pid in by_pid:
            by_pid[pid]["text"] = text
    for pid, pattern_spec in spec.get("regex_replace", {}).items():
        if pid in by_pid:
            by_pid[pid]["text"] = re.sub(pattern_spec["pattern"], pattern_spec["repl"], by_pid[pid]["text"], flags=re.S)
    for pid, typ in spec.get("set_type", {}).items():
        if pid in by_pid:
            by_pid[pid]["type"] = typ
    drop: set[str] = set(spec.get("delete", []))
    for op in spec.get("merge", []):
        target = by_pid.get(op["into"])
        if not target:
            continue
        for pid in op.get("pids", []):
            source = by_pid.get(pid)
            if not source:
                continue
            source_text = source["text"]
            if op.get("drop_source_header"):
                source_text = "\n".join(source_text.split("\n")[1:])
            sep = "\n" if target.get("type") == "table" else " "
            target["text"] = (target["text"].rstrip() + sep + source_text.lstrip()).strip()
            drop.add(pid)
    items = [x for x in items if x["pid"] not in drop]
    width = padding_width(len(items))
    for i, x in enumerate(items, 1):
        x["pid"] = f"{lid}-p{str(i).zfill(width)}"
    return items


def find_date(text: str) -> str | None:
    for m in DATE_RE.finditer(text[:5000]):
        try:
            return datetime.strptime(" ".join(m.groups()), "%B %d %Y").date().isoformat()
        except ValueError:
            pass
    return None


def padding_width(count: int) -> int:
    return 3 if count <= 999 else 4


def suspicious(p: Para) -> str | None:
    t = p.text.strip()
    if p.type == "p" and len(t) < 18:
        return "very short paragraph"
    if re.fullmatch(r"(?:page\s+)?\d{1,3}", t, re.I):
        return "possible page number"
    if re.search(r"www\.berkshirehathaway|home page|back to", t, re.I) and len(t) < 100:
        return "possible navigation residue"
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="rewrite letters even when an existing Chinese translation would no longer align")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    files = sorted((p for p in RAW.iterdir() if re.fullmatch(r"(?:19|20)\d\d\..*", p.name)), key=lambda p: int(p.stem))
    sources_path = RAW / "sources.json"
    sources = json.loads(sources_path.read_text(encoding="utf-8")) if sources_path.exists() else {}
    rows = []
    details: list[str] = []
    for path in files:
        if not re.fullmatch(r"(?:19|20)\d\d", path.stem):
            continue
        year = int(path.stem)
        if path.suffix.lower() == ".pdf":
            paras, fulltext = extract_pdf(path)
            suffix = f"{year}ltr.pdf"
        else:
            paras, fulltext = extract_html(path)
            suffix = f"{year}.html"
        paras = postprocess_paras(paras)
        normalized_paras: list[Para] = []
        for p in paras:
            legacy_bullet, text = strip_legacy_bullet(p.text)
            normalized_paras.append(Para("li" if legacy_bullet else p.type, text))
        paras = normalized_paras
        width = padding_width(len(paras))
        lid = f"bh-{year}"
        paragraph_items = [
            {"pid": f"{lid}-p{str(i).zfill(width)}", "type": p.type, "text": p.text}
            for i, p in enumerate(paras, 1)
        ]
        paragraph_items = apply_overrides(paragraph_items, lid)
        zh_path = ROOT / "content" / "letters" / "zh" / f"{lid}.json"
        if zh_path.exists() and not args.force:
            try:
                zh = json.loads(zh_path.read_text(encoding="utf-8"))
                zh_pids = {x.get("pid") for x in zh.get("paragraphs", []) if isinstance(x, dict)}
                en_pids = {x["pid"] for x in paragraph_items}
                if zh_pids != en_pids:
                    print(f"WARNING: skipping {lid}; existing Chinese translation pid set would no longer align (use --force before retranslating)")
                    continue
            except Exception as exc:
                print(f"WARNING: skipping {lid}; could not inspect existing Chinese translation: {exc}")
                continue
        doc = {
            "id": lid,
            "author": "buffett",
            "series": "berkshire",
            "year": year,
            "title": f"{year} Letter to Berkshire Shareholders",
            "sourceUrl": sources.get(str(year), BASE_URL + suffix),
            "paragraphs": paragraph_items,
        }
        date = find_date(fulltext)
        if date:
            doc["date"] = date
        (OUT / f"{lid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        final_paras = [Para(x["type"], x["text"]) for x in paragraph_items]
        counts = {t: sum(1 for p in final_paras if p.type == t) for t in ("h", "p", "li", "table")}
        bad = [(i + 1, p, suspicious(p)) for i, p in enumerate(final_paras)]
        bad = [x for x in bad if x[2]]
        rows.append((year, len(final_paras), counts["h"], counts["p"], counts["li"], counts["table"], len(bad)))
        details.append(f"\n## {year}\n")
        details.append(f"- paragraphs: {len(final_paras)}; h {counts['h']}, p {counts['p']}, li {counts['li']}, table {counts['table']}\n")
        if bad:
            details.append("- suspicious paragraphs:\n")
            for i, p, why in bad[:20]:
                snippet = p.text.replace("\n", " / ")[:120]
                details.append(f"  - p{i:03d}: {why}: `{snippet}`\n")
            if len(bad) > 20:
                details.append(f"  - ... {len(bad)-20} more\n")
    lines = ["# Extraction report", "", "| year | paragraphs | headings | prose | list | tables | suspicious |", "|---:|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        lines.append("| " + " | ".join(str(x) for x in row) + " |")
    lines.extend(details)
    (REPORTS / "extract_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Extracted {len(rows)} letters; report: {REPORTS / 'extract_report.md'}")


if __name__ == "__main__":
    main()
