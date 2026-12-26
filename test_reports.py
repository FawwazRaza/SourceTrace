import io
import json
import unittest
from pathlib import Path
from zipfile import ZipFile

from bs4 import BeautifulSoup
from pypdf import PdfWriter
from pypdf.annotations import Link
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app import app
from report_files import read_report
from report_map import graph_html, linked_claims, mermaid, report_graph

PAPER = "https://arxiv.org/abs/1706.03762"
BERT = "https://arxiv.org/abs/1810.04805"


class ReportTests(unittest.TestCase):
    def test_example(self):
        graph = report_graph(Path("examples/transformer.md").read_text(encoding="utf8"))
        self.assertEqual([row["sources"] for row in graph["claims"]], [[1], [2, 3, 1], [4, 5]])
        self.assertEqual(mermaid(graph).count(" --> "), 6)
        self.assertEqual(linked_claims(graph, [BERT])[0]["sources"], [1])

    def test_references(self):
        report = f"See both papers [1, 2]. More [3].\nSources\n1. {PAPER}\n[2] {BERT}"
        graph = report_graph(report)
        self.assertEqual(graph["claims"][0]["sources"], [1, 2])
        self.assertEqual(graph["unresolved"], ["3"])
        self.assertEqual([s["url"] for s in graph["sources"]], [PAPER, BERT])

    def test_adjacent_references(self):
        graph = report_graph(f"See both papers [1][2].\n[1] {PAPER}\n[2] {BERT}")
        self.assertEqual(graph["claims"][0]["sources"], [1, 2])

    def test_ambiguous(self):
        graph = report_graph(f"Review [1].\n[1] {PAPER}\n[1] {BERT}")
        self.assertFalse(graph["claims"])
        self.assertEqual(graph["unresolved"], ["1"])

    def test_footnote_and_arxiv(self):
        report = f"Attention.[^1]\nBERT [2].\n[^1]: {PAPER}\nReferences\n[2] arXiv:1810.04805"
        graph = report_graph(report)
        self.assertEqual([s["url"] for s in graph["sources"]], [PAPER, BERT])
        self.assertFalse(graph["unresolved"])

    def test_untrusted_text(self):
        graph = report_graph(f"Attention [paper]({PAPER})")
        graph["claims"][0]["text"] = "</script><img src=x>"
        html = BeautifulSoup(graph_html(graph), "html.parser")
        self.assertFalse(html.find("img"))
        self.assertEqual(json.loads(html.select_one("#data").string), graph)

    def test_word_links_in_table(self):
        content = io.BytesIO()
        with ZipFile(content, "w") as word:
            word.writestr("word/document.xml", """
                <w:document xmlns:w="urn:w" xmlns:r="urn:r"><w:body><w:tbl><w:tr><w:tc><w:p>
                <w:hyperlink r:id="rId3"><w:r><w:t>Attention Is All You Need</w:t></w:r></w:hyperlink>
                </w:p></w:tc></w:tr></w:tbl></w:body></w:document>""")
            word.writestr("word/_rels/document.xml.rels",
                          f'<Relationships><Relationship Type="rel/hyperlink" Id="rId3" Target="{PAPER}"/></Relationships>')
        content.seek(0)
        result = app.test_client().post("/import", headers={"Origin": "http://localhost"},
                                        data={"report": (content, "attention.docx")})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(report_graph(result.json["text"])["sources"][0]["url"], PAPER)

    def test_pdf_link_without_position(self):
        writer = PdfWriter()
        page = writer.add_blank_page(200, 200)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F1"): font})
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 10 150 Td (Attention Is All You Need) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
        writer.add_annotation(page, Link(rect=(10, 150, 160, 163), url=PAPER))
        data = io.BytesIO()
        writer.write(data)
        graph = report_graph(read_report("paper.pdf", data.getvalue())["text"])
        self.assertEqual(graph["sources"][0]["url"], PAPER)
        self.assertFalse(graph["claims"])

    def test_invalid_files(self):
        for name in ("report.docx", "report.exe", "report.pdf"):
            with self.assertRaises(ValueError):
                read_report(name, b"")
        with self.assertRaises(ValueError):
            read_report("long.md", b"x" * 200001)
