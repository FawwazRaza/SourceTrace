import re
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader

from sources import clean_url


def xml_part(archive, path):
    entry = archive.getinfo(path)
    if entry.file_size > 6_000_000:
        raise ValueError("Word document XML exceeds 6 MB.")
    data = archive.read(entry)
    if b"<!DOCTYPE" in data.replace(b"\x00", b""):
        raise ValueError("Unsupported document type declaration.")
    return ElementTree.fromstring(data)


def hyperlink(label, url):
    try:
        url = clean_url(url)
    except ValueError:
        return label
    label = label.replace("[", "").replace("]", "").strip()
    return f"[{label or 'Source'}](<{url}>)"


def word_text(data):
    lines = []
    with ZipFile(BytesIO(data)) as archive:
        for part in ("document", "footnotes", "endnotes"):
            name = f"word/{part}.xml"
            if part != "document" and name not in archive.namelist():
                continue
            rels = f"word/_rels/{part}.xml.rels"
            links = {}
            if rels in archive.namelist():
                for rel in xml_part(archive, rels):
                    if rel.get("Type", "").endswith("/hyperlink"):
                        links[rel.get("Id")] = rel.get("Target", "")
            root = xml_part(archive, name)
            blocks = [root] if part == "document" else list(root)
            for block in blocks:
                paragraphs = []
                for paragraph in block.findall(".//{*}p"):
                    chunks = []
                    stack = list(reversed(paragraph))
                    while stack:
                        node = stack.pop()
                        tag = node.tag.split("}")[-1]
                        if tag == "hyperlink":
                            label = "".join(t.text or "" for t in node.iterfind(".//{*}t"))
                            chunks.append(hyperlink(label, links.get(attribute(node, "id"), "")))
                        elif tag in ("footnoteReference", "endnoteReference"):
                            chunks.append(f"[^{attribute(node, 'id')}]")
                        elif tag == "t":
                            chunks.append(node.text or "")
                        elif tag in ("tab", "br", "cr"):
                            chunks.append(" ")
                        elif tag not in ("del", "p"):
                            stack.extend(reversed(node))
                    value = "".join(chunks).strip()
                    style = paragraph.find("./{*}pPr/{*}pStyle")
                    if style is not None and attribute(style, "val").lower().startswith("heading"):
                        value = "# " + value
                    if value:
                        paragraphs.append(value)
                if part == "document":
                    lines.extend(paragraphs)
                elif paragraphs:
                    lines.append(f"[^{attribute(block, 'id')}]: " + " ".join(paragraphs))
    return "\n\n".join(lines)


def attribute(node, key):
    return next((v for k, v in node.attrib.items() if k.split("}")[-1] == key), "")


def pdf_text(data):
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValueError("Unlock the PDF before importing it.")
        if len(reader.pages) > 100:
            raise ValueError("Choose a PDF with up to 100 pages.")
        lines = []
        blank = []
        bibliography = False
        for number, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").strip()
            if not text:
                blank.append(str(number))
            annotations = []
            for annotation in page.annotations or []:
                action = annotation.get_object().get("/A")
                if action:
                    url = action.get_object().get("/URI")
                    if isinstance(url, str) and url not in text and len(url) <= 2048:
                        for part in re.findall(r"https?://\S+", text):
                            if url.startswith(part) and url != part:
                                text = re.sub(re.escape(part) + r"\s+" + re.escape(url[len(part):]),
                                              lambda _: url, text)
                        link = hyperlink("PDF link", url)
                        if url not in text and link != "PDF link" and link not in annotations:
                            annotations.append(link)
            paragraphs = []
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                if re.fullmatch(r"(?i)(references|bibliography|sources):?", line):
                    bibliography = True
                    paragraphs.append(line)
                elif re.match(r"^\[\d+\]\s+|^\d+[.)]\s+", line) and bibliography:
                    paragraphs.append(line)
                elif not paragraphs or paragraphs[-1].endswith((".", "!", "?", ":")) or line.isdigit():
                    paragraphs.append(line)
                else:
                    paragraphs[-1] += " " + line
            lines.extend([f"## Page {number}", *paragraphs, *annotations])
        if len(blank) == len(reader.pages):
            raise ValueError("No selectable text. Run OCR on this PDF first.")
        warning = "No selectable text on pages " + ", ".join(blank) if blank else ""
        return "\n".join(lines), warning
    except ValueError:
        raise
    except Exception as error:
        raise ValueError("Cannot read this PDF. Try exporting it again.") from error


def read_report(name, data):
    if len(data) > 10_000_000:
        raise ValueError("Choose a report up to 10 MB.")
    suffix = Path(name).suffix.lower()
    warning = ""
    try:
        if suffix == ".docx":
            text = word_text(data)
        elif suffix == ".pdf":
            text, warning = pdf_text(data)
        elif suffix in (".txt", ".md", ".markdown"):
            text = data.decode("utf-8-sig")
        else:
            raise ValueError("Choose a Markdown, TXT, PDF or DOCX report.")
    except (KeyError, BadZipFile, ElementTree.ParseError, RuntimeError, OSError, UnicodeError) as error:
        raise ValueError("Unreadable report. Check the file format and encoding.") from error
    if not text.strip() or len(text) > 200_000:
        raise ValueError("Choose a report with 1 to 200,000 characters of selectable text.")
    return {"text": text, "warning": warning}
