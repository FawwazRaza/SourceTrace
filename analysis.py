import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

from sources import fetch, paper_id


def passages(text, normalize=False):
    if normalize:
        text = unicodedata.normalize("NFKC", text)
        text = re.sub(r"[\u0640\u064b-\u0652\u0670]", "", text)
    words = re.findall(r"\w+", text.casefold())[:12000]
    return {" ".join(words[i:i+8]): i for i in range(len(words) - 7)}


def compare(a, b):
    ids = sorted(a["ids"] & b["ids"])
    common = sorted(a["addresses"] & b["addresses"])
    shared = sorted((a["references"] & b["references"]) - a["ids"] - b["ids"])
    details = []
    arrows = []
    if ids:
        details.append("Shared identifier: " + ", ".join(ids))
    if common:
        details.append("Shared URL: " + common[0])
    if not ids and not common:
        if shared:
            details.append("Both pages link to " + ", ".join(shared[:3]))
        for source, target in [(a, b), (b, a)]:
            linked = source["links"] & target["addresses"]
            papers = source["references"] & target["ids"]
            if linked or papers:
                arrows.append(source["number"])
                details.append(f"Source {source['number']} links to {target['number']} via "
                               + sorted(papers or linked)[0])
    matches = a["phrases"].keys() & b["phrases"].keys()
    size = min(len(a["phrases"]), len(b["phrases"]))
    excerpt = ""
    overlap = 0
    if len(matches) >= 18 and len(matches) / size >= 0.15:
        overlap = round(100 * len(matches) / size)
        details.append(f"{overlap}% of the shorter text’s distinct eight-word phrases match.")
        excerpt = min(matches, key=a["phrases"].get)
    if not details:
        return None
    if ids or common:
        kind = "Same reference"
    elif overlap:
        kind = "Shared text"
    elif shared:
        kind = "Common citation"
    else:
        kind = "Direct link"
    locations = []
    if excerpt:
        for page in (a, b):
            if page.get("pdf_pages"):
                locations.append({"file": page["file"], "source": page["number"], "page": page["phrases"][excerpt]})
    return {"locations": locations, "a": a["number"], "b": b["number"], "kind": kind,
            "arrows": arrows, "details": details, "excerpt": excerpt}


def analyze(urls, documents=(), normalize=False):
    with ThreadPoolExecutor(max_workers=5) as pool:
        pages = list(pool.map(fetch, urls))
    return compare_pages(pages + list(documents), normalize)


def compare_pages(records, normalize=False):
    pages = [record.copy() for record in records]
    for number, page in enumerate(pages, 1):
        page["number"] = number
        page["references"] = {paper_id(link) for link in page["links"]} - {""}
        page["phrases"] = {}
        if not page["error"] and page.get("pdf_pages"):
            for i, text in enumerate(page["pdf_pages"], 1):
                for phrase in passages(text, normalize):
                    page["phrases"].setdefault(phrase, i)
                    if len(page["phrases"]) >= 12000:
                        break
                if len(page["phrases"]) >= 12000:
                    break
        elif not page["error"]:
            page["phrases"] = passages(page["text"], normalize)
    pairs = []
    for a, b in combinations(pages, 2):
        result = compare(a, b)
        if result:
            pairs.append(result)
    for page in pages:
        for key in ("references", "phrases", "text", "links", "addresses"):
            del page[key]
        page.pop("pdf_pages", None)
        page["ids"] = sorted(page["ids"])
    return {"pages": pages, "pairs": pairs, "unread": sum(bool(p["error"]) for p in pages)}
