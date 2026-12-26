import re

from markdown_it import MarkdownIt

from sources import DOI, URL, clean_url


def read_claims(text):
    section = "Report"
    claims = []
    blocks = MarkdownIt().parse(text)
    for index, block in enumerate(blocks):
        if block.type != "inline":
            continue
        if index and blocks[index - 1].type == "heading_open":
            section = block.content[:200]
        targets = []

        def mark(url):
            try:
                targets.append(clean_url(url))
            except ValueError:
                return ""
            return f"\x01{len(targets)-1}\x02"

        def plain(match):
            url = match[0].rstrip(".,;!?]}")
            while url.endswith(")") and url.count(")") > url.count("("):
                url = url[:-1]
            suffix = match[0][len(url):]
            if DOI.fullmatch(url):
                url = "https://doi.org/" + url
            return mark(url) + suffix

        line = ""
        linked = False
        for token in block.children:
            if token.type == "link_open":
                line += mark(token.attrGet("href"))
                linked = True
            elif token.type == "link_close":
                linked = False
            elif token.type in ("hardbreak", "softbreak"):
                line += "\n"
            elif token.type in ("text", "code_inline"):
                value = token.content.replace("\x01", "").replace("\x02", "")
                if not linked and token.type == "text":
                    value = re.sub(URL.pattern + "|" + DOI.pattern, plain, value, flags=re.I)
                line += value

        for sentence in re.split(r"(?<=[.!?؟۔])\s+|\n+", line):
            refs = re.findall(r"\x01(\d+)\x02", sentence)
            if not refs:
                continue
            urls = list(dict.fromkeys(targets[int(i)] for i in refs))
            label = re.sub(r"\x01\d+\x02", "", sentence).strip()
            claims.append({"section": section, "text": label or urls[0], "urls": urls})
    return claims


def extract_links(text):
    counts = {}
    for claim in read_claims(text):
        for url in claim["urls"]:
            counts[url] = counts.get(url, 0) + 1
    return [{"url": url, "count": count} for url, count in counts.items()]


def selected_claims(text, urls):
    claims = []
    for claim in read_claims(text):
        numbers = [urls.index(url) + 1 for url in claim["urls"] if url in urls]
        if numbers:
            claims.append({"section": claim["section"], "text": claim["text"], "sources": numbers})
    return claims
