from pathlib import Path
import json
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://www.berkshirehathaway.com/letters/"
INDEX = urljoin(BASE, "letters.html")
RAW = Path(__file__).parent / "raw"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def get(session: requests.Session, url: str) -> requests.Response:
    r = session.get(url, timeout=45)
    r.raise_for_status()
    return r


def looks_like_pdf(data: bytes, response: requests.Response) -> bool:
    return data[:5] == b"%PDF-" or "pdf" in response.headers.get("content-type", "").lower()


def pdf_target_from_html(html: str, page_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    meta = soup.find("meta", attrs={"http-equiv": re.compile("refresh", re.I)})
    if meta and meta.get("content"):
        m = re.search(r"url\s*=\s*([^;]+)", meta["content"], re.I)
        if m and ".pdf" in m.group(1).lower():
            return urljoin(page_url, m.group(1).strip(" '\""))
    links = [a.get("href", "") for a in soup.find_all("a")]
    pdf_links = [h for h in links if ".pdf" in h.lower()]
    text = soup.get_text(" ", strip=True)
    if len(pdf_links) == 1 and len(text) < 1000:
        return urljoin(page_url, pdf_links[0])
    frames = [f.get("src", "") for f in soup.find_all(["frame", "iframe", "embed"])]
    pdf_frames = [s for s in frames if ".pdf" in s.lower()]
    if pdf_frames:
        return urljoin(page_url, pdf_frames[0])
    return None


def discover(session: requests.Session) -> dict[int, str]:
    r = get(session, INDEX)
    soup = BeautifulSoup(r.text, "html.parser")
    found: dict[int, str] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        name = href.rsplit("/", 1)[-1]
        m = re.fullmatch(r"(19\d\d|20\d\d)(?:ltr)?\.(?:html?|pdf)", name, re.I)
        if m:
            found[int(m.group(1))] = urljoin(INDEX, href)
    for year in range(1977, 2025):
        if year not in found:
            suffix = f"{year}.html" if year <= 2003 else f"{year}ltr.pdf"
            found[year] = urljoin(BASE, suffix)
    return dict(sorted(found.items()))


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Accept": "text/html,application/pdf,*/*"})
    letters = discover(session)
    metadata_path = RAW / "sources.json"
    metadata = {str(year): url for year, url in letters.items()}
    print(f"Discovered {len(letters)} letters: {min(letters)}-{max(letters)}")
    for year, url in letters.items():
        existing = sorted(p for p in RAW.glob(f"{year}.*") if p.name != "sources.json")
        if existing:
            if existing[0].suffix.lower() == ".pdf" and url.lower().endswith((".html", ".htm")):
                try:
                    r = get(session, url)
                    target = pdf_target_from_html(r.text, url)
                    if target:
                        metadata[str(year)] = target
                except Exception as exc:
                    print(f"metadata warning {year}: {exc}")
            print(f"skip {year}: {existing[0].name}")
            continue
        try:
            r = get(session, url)
            data = r.content
            ext = ".pdf" if looks_like_pdf(data, r) else ".html"
            if ext == ".html":
                html = data.decode(r.encoding or "utf-8", errors="replace")
                target = pdf_target_from_html(html, url)
                if target:
                    time.sleep(1)
                    pr = get(session, target)
                    if looks_like_pdf(pr.content, pr):
                        data = pr.content
                        ext = ".pdf"
                        url = target
            out = RAW / f"{year}{ext}"
            out.write_bytes(data)
            metadata[str(year)] = url
            print(f"downloaded {year}: {out.name} ({len(data):,} bytes) from {url}")
        except Exception as exc:
            print(f"ERROR {year}: {exc}")
        time.sleep(1)
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
