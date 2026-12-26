import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from claims import read_claims
from sources import paper_id

REFERENCE = re.compile(r"^\s*(?:\[(\^?\d+)\]:?|【(\d+)】|(\d+)[.)])\s*(.+)$")
MARKER = re.compile(r"\[(\^?\d+(?:\s*,\s*\d+)*)\](?!\()|【(\d+)】")
BIBLIOGRAPHY = re.compile(r"^(?:sources|references|bibliography|works cited|citations)\s*:?$", re.I)


def parse_report(text):
    if len(text) > 200_000:
        raise ValueError("Split this report into sections of at most 200,000 characters.")
    references = {}
    body = []
    listed = []
    in_list = False
    for line in text.splitlines():
        heading = line.strip("# *\t")
        if BIBLIOGRAPHY.fullmatch(heading):
            in_list = True
            continue
        if line.startswith("#") and not line.startswith("## Page "):
            in_list = False
        match = REFERENCE.match(line)
        if match and (in_list or not match[3]) and not match[4].startswith("("):
            entry = match[4]
            if in_list:
                entry = re.sub(r"(?i)(?:\barxiv\s*:\s*|(?<![/\w])abs/)(\d{4}\.\d{4,5}(?:v\d+)?)",
                               r"https://arxiv.org/abs/\1", entry)
            entries = read_claims(entry)
            targets = list(dict.fromkeys(url for entry in entries for url in entry["urls"]))
            if targets:
                key = match[1] or match[2] or match[3]
                references.setdefault(key, set()).update(targets)
                listed.extend(targets)
                continue
        if in_list and not line.startswith("#"):
            for entry in read_claims(line):
                if entry["text"] == "PDF link":
                    alias = {paper_id(url) for url in listed}
                    listed.extend(url for url in entry["urls"] if not paper_id(url) or paper_id(url) not in alias)
                else:
                    listed.extend(entry["urls"])
        else:
            body.append(line)
    unresolved = set()
    expanded = 0

    def substitute(match):
        nonlocal expanded
        tags = []
        for key in (match[1] or match[2]).split(","):
            key = key.strip()
            urls = references.get(key, set())
            if len(urls) == 1:
                url = next(iter(urls))
                tags.append(f"[ref {key}](<{url}>)")
                expanded += len(url)
                if expanded > 1_000_000:
                    raise ValueError("Too many repeated citations. Split the report into sections.")
            else:
                unresolved.add(key)
                tags.append(f"[{key}]")
        return " ".join(tags)

    prose = re.sub(r"\[([^\[\]\n]{1,250})\]\[(\d+)\]", lambda m: m[0] if m[1].isdigit() else m[1] + " [" + m[2] + "]", "\n".join(body))
    prose = re.sub(r"([.!?]) +((?:\[\^?\d+(?:, *\d+)*\] *)+)(?=$|\n)", r" \2\1", prose)
    resolved = MARKER.sub(substitute, prose)
    claims = read_claims(resolved)
    listings = []
    sentences = []
    for claim in claims:
        if claim["text"] == "PDF link":
            listings.extend(claim["urls"])
        else:
            sentences.append(claim)
    return sentences, listed + listings, sorted(unresolved, key=lambda key: (len(key), key))


def report_graph(text):
    claims, listed, unresolved = parse_report(text)
    numbers = {}
    sources = []
    rows = []

    def number(url):
        if url not in numbers:
            numbers[url] = len(sources) + 1
            sources.append({"url": url, "count": 0, "paper": paper_id(url)})
        return numbers[url]

    for claim in claims:
        ids = [number(url) for url in claim["urls"]]
        for index in ids:
            sources[index - 1]["count"] += 1
        rows.append({"section": claim["section"], "text": claim["text"], "sources": ids})
    for url in listed:
        number(url)
    if len(sources) > 500 or len(rows) > 2000:
        raise ValueError("Split the report into sections with up to 500 sources and 2,000 cited sentences.")
    return {"sources": sources, "claims": rows, "unresolved": unresolved}


def graph_html(graph=None):
    folder = Path(__file__).parent / "extension"
    html = (folder / "map.html").read_text(encoding="utf8")
    css = (folder / "map.css").read_text(encoding="utf8")
    html = html.replace('<link rel="stylesheet" href="map.css">', f"<style>{css}</style>")
    for script in ("parse.js", "map.js"):
        code = (folder / script).read_text(encoding="utf8")
        html = html.replace(f'<script src="{script}"></script>', f"<script>{code}</script>")
    html = html.replace('<script src="capture.js"></script>', "")
    data = json.dumps(graph, ensure_ascii=False).replace("<", "\\u003c")
    return html.replace('id="data">null', 'id="data">' + data)


def mermaid(graph):
    lines = ["flowchart LR"]
    for i, source in enumerate(graph["sources"], 1):
        host = urlsplit(source["url"]).hostname
        host = re.sub("[^A-Za-z0-9.-]", "", host)
        lines.append(f'  S{i}["{i} · {host}"]')
    for i, claim in enumerate(graph["claims"], 1):
        lines.append(f'  C{i}["Claim {i}"]')
        lines.extend(f"  C{i} --> S{source}" for source in claim["sources"])
    return "\n".join(lines)


def linked_claims(graph, urls):
    positions = {url: i for i, url in enumerate(urls, 1)}
    rows = []
    for claim in graph["claims"]:
        ids = [positions[url] for index in claim["sources"]
               if (url := graph["sources"][index - 1]["url"]) in positions]
        if ids:
            rows.append({**claim, "sources": ids})
    return rows
