import re
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

from sources import fetch, paper_id


def passages(text):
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
    return {"a": a["number"], "b": b["number"], "kind": kind,
            "arrows": arrows, "details": details, "excerpt": excerpt}


def analyze(urls):
    with ThreadPoolExecutor(max_workers=5) as pool:
        pages = list(pool.map(fetch, urls))
    for number, page in enumerate(pages, 1):
        page["number"] = number
        page["references"] = {paper_id(link) for link in page["links"]} - {""}
        page["phrases"] = passages(page["text"]) if not page["error"] else {}
    pairs = []
    for a, b in combinations(pages, 2):
        result = compare(a, b)
        if result:
            pairs.append(result)
    for page in pages:
        for key in ("references", "phrases", "text", "links", "addresses"):
            del page[key]
        page["ids"] = sorted(page["ids"])
    return {"pages": pages, "pairs": pairs, "unread": sum(bool(p["error"]) for p in pages)}
