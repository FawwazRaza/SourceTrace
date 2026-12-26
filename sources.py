import ipaddress
import re
import socket
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import urllib3
from bs4 import BeautifulSoup
from markdown_it import MarkdownIt

MAX_BYTES = 3_000_000
TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid", "msclkid"}
URL = re.compile(r"""https?://[^\s<>"'\x60]+""", re.I)
DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.I)
ARXIV = re.compile(r"\b(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v\d+)?(?:\.pdf)?$", re.I)


def clean_url(url):
    if len(url) > 2048 or "\\" in url or any(ord(c) < 33 for c in url):
        raise ValueError("Invalid URL")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise ValueError("Expected a public web address")
    if parts.port not in (None, 443 if parts.scheme == "https" else 80):
        raise ValueError("Only standard web ports are supported")
    host = parts.hostname.encode("idna").decode().lower().rstrip(".")
    if not host:
        raise ValueError("Missing hostname")
    if ":" in host:
        host = f"[{host}]"
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in TRACKING and not k.lower().startswith("utm_")]
    return urlunsplit((parts.scheme, host, parts.path or "/", urlencode(query), ""))


def paper_id(url):
    parts = urlsplit(url)
    host = parts.hostname
    if host in ("arxiv.org", "www.arxiv.org", "export.arxiv.org"):
        path = re.sub(r"^/(abs|pdf|html)/", "", parts.path)
        match = ARXIV.fullmatch(path)
        if match:
            return "arXiv:" + match[1].lower()
    if host in ("doi.org", "dx.doi.org"):
        match = DOI.fullmatch(parts.path.lstrip("/"))
        if match:
            value = match[0].lower()
            if value.startswith("10.48550/arxiv."):
                return "arXiv:" + value[15:]
            return "DOI:" + value
    return ""


def extract_links(text):
    links = {}

    def add(url):
        try:
            key = clean_url(url)
        except ValueError:
            return
        links.setdefault(key, {"url": key, "count": 0})
        links[key]["count"] += 1

    for block in MarkdownIt().parse(text):
        if block.type != "inline":
            continue
        in_link = False
        for token in block.children:
            if token.type == "link_open":
                add(token.attrGet("href"))
                in_link = True
            elif token.type == "link_close":
                in_link = False
            elif token.type == "text" and not in_link:
                for match in URL.findall(token.content):
                    url = match.rstrip(".,;!?]}")
                    while url.endswith(")") and url.count(")") > url.count("("):
                        url = url[:-1]
                    add(url)
                for match in DOI.findall(URL.sub("", token.content)):
                    add("https://doi.org/" + match.rstrip(".,;"))
    return list(links.values())


def public_address(host):
    addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    for entry in addresses:
        ip = ipaddress.ip_address(entry[4][0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise ValueError("Private or reserved address")
    return addresses[0][4][0]


def download(url):
    for _ in range(6):
        parts = urlsplit(url)
        host = parts.hostname
        address = public_address(host)
        pool = urllib3.HTTPConnectionPool
        options = {}
        if parts.scheme == "https":
            pool = urllib3.HTTPSConnectionPool
            options = {"server_hostname": host, "assert_hostname": host, "cert_reqs": "CERT_REQUIRED"}
        headers = {"Host": parts.netloc, "User-Agent": "SourceTrace/0.1", "Accept-Encoding": "identity"}
        path = urlunsplit(("", "", parts.path, parts.query, ""))
        with pool(address, **options) as client:
            response = client.request("GET", path, headers=headers, retries=False, redirect=False,
                                      preload_content=False, timeout=urllib3.Timeout(connect=4, read=7))
            try:
                location = response.get_redirect_location()
                if location:
                    url = clean_url(urljoin(url, location))
                    continue
                if response.status != 200:
                    raise ValueError(f"HTTP {response.status}")
                kind = response.headers.get("Content-Type", "").split(";")[0].lower()
                if kind not in ("text/html", "application/xhtml+xml", "text/plain"):
                    raise ValueError("Unsupported document format")
                data = response.read(MAX_BYTES + 1, decode_content=False)
                if len(data) > MAX_BYTES:
                    raise ValueError("Document exceeds 3 MB")
                return url, data, kind
            finally:
                response.close()
    raise ValueError("Too many redirects")


def parse_page(url, data):
    soup = BeautifulSoup(data, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    base = soup.find("link", rel="canonical", href=True)
    canonical = url
    if base and base["href"].strip():
        try:
            canonical = clean_url(urljoin(url, base["href"]))
        except ValueError:
            canonical = url
    ids = {paper_id(url), paper_id(canonical)}
    for meta in soup.select('meta[name="citation_doi"], meta[name="dc.identifier"]'):
        value = meta.get("content", "").strip()
        if DOI.fullmatch(value):
            ids.add(paper_id("https://doi.org/" + value))
    for item in soup.select("script, style, nav, footer, header, aside, form, noscript, template"):
        item.decompose()
    body = soup.find("article") or soup.find("main") or soup.body or soup
    links = set()
    for a in body.select("a[href]"):
        try:
            links.add(clean_url(urljoin(url, a["href"])))
        except ValueError:
            continue
    paragraphs = body.select("blockquote.abstract") or body.select("p")
    text = " ".join(p.get_text(" ", strip=True) for p in paragraphs)
    if len(text.split()) < 35:
        text = body.get_text(" ", strip=True)
    return title, canonical, ids - {""}, links, text


def fetch(url):
    paper = paper_id(url)
    page = {"url": url, "title": urlsplit(url).hostname, "ids": {paper} - {""},
            "links": set(), "addresses": {url}, "text": "", "error": ""}
    target = url
    if paper.startswith("arXiv:"):
        version = re.search(r"v\d+(?=(?:\.pdf)?$)", urlsplit(url).path)
        target = "https://arxiv.org/abs/" + paper[6:] + (version[0] if version else "")
    try:
        final, data, kind = download(target)
        page["addresses"].add(final)
        if kind == "text/plain":
            page["text"] = data.decode(errors="replace")
        else:
            title, canonical, ids, links, text = parse_page(final, data)
            page["title"] = title[:180] or page["title"]
            page["ids"].update(ids)
            page["addresses"].add(canonical)
            page["links"] = links
            page["text"] = text
        if len(page["text"].split()) < 35:
            page["error"] = "Too little readable text"
    except ValueError as exc:
        page["error"] = str(exc)[:100]
    except (urllib3.exceptions.HTTPError, OSError):
        page["error"] = "Connection or TLS error"
    return page
