import os
import unittest

from analysis import analyze, passages
from app import app
from sources import clean_url, paper_id, public_address
from benchmark import cases
from claims import extract_links, selected_claims

PAPER = "https://arxiv.org/abs/1706.03762"
PDF = "https://arxiv.org/pdf/1706.03762v7.pdf"
DOI = "https://doi.org/10.48550/arXiv.1706.03762"


class SourceTests(unittest.TestCase):
    def test_claim_sections(self):
        text = f"# Models\nSee [the paper]({PAPER}). More context.\n# References\n{PAPER}"
        claims = selected_claims(text, [PAPER])
        self.assertEqual([c["section"] for c in claims], ["Models", "References"])
        self.assertEqual(claims[0]["text"], "See the paper.")
        self.assertEqual(claims[1]["sources"], [1])

    def test_reserved_sources_are_separate(self):
        rows = list(cases())
        dev = {url for row in rows[:20] for url in row[-2:]}
        reserved = {url for row in rows[20:] for url in row[-2:]}
        self.assertEqual(len(rows), 30)
        self.assertTrue(dev.isdisjoint(reserved))

    def test_reference_formats(self):
        self.assertEqual(paper_id(PAPER), "arXiv:1706.03762")
        self.assertEqual(paper_id(PAPER), paper_id(PDF))
        self.assertEqual(paper_id(PAPER), paper_id(DOI))

    def test_markdown_and_plain_links(self):
        links = extract_links(f"[Attention Is All You Need]({PAPER})\n{PAPER}?utm_source=report#abstract")
        self.assertEqual(links, [{"url": PAPER, "count": 2}])

    def test_doi_text(self):
        links = extract_links("10.18653/v1/2023.acl-long.334.")
        self.assertEqual(links[0]["url"], "https://doi.org/10.18653/v1/2023.acl-long.334")

    def test_arabic_marks(self):
        title = "يولد جميع الناس أحرارا متساوين في الكرامة والحقوق"
        marked = title.replace("يولد", "يُولَد")
        self.assertTrue(passages(marked, True))
        self.assertEqual(passages(marked, True), passages(title, True))

    def test_urdu_marks(self):
        title = "تمام انسان آزاد اور عزت اور حقوق کے اعتبار سے برابر پیدا ہوئے ہیں"
        marked = title.replace("عزت", "عِزّت")
        self.assertTrue(passages(marked, True))
        self.assertEqual(passages(marked, True), passages(title, True))
        self.assertNotEqual(passages(marked, True), passages(marked.replace("حقوق", "قانون"), True))

    def test_case_and_punctuation(self):
        title = "RobuT: A Systematic Study of Table QA Robustness Against Human-Annotated Adversarial Perturbations"
        self.assertTrue(passages(title))
        self.assertEqual(passages(title), passages(title.lower().replace(":", "")))

    def test_private_addresses(self):
        for ip in ("127.0.0.1", "192.168.1.1", "::1", "169.254.169.254"):
            with self.assertRaises(ValueError):
                public_address(ip)

    def test_only_web_links(self):
        for url in ("file:///", "ftp://arxiv.org/", "https://arxiv.org:9999/"):
            with self.assertRaises(ValueError):
                clean_url(url)

    def test_origin_required(self):
        response = app.test_client().post("/review", data={"text": PAPER})
        self.assertEqual(response.status_code, 403)

    def test_review_keeps_distinct_links(self):
        response = app.test_client().post("/review", headers={"Origin": "http://localhost"},
                                          data={"text": PAPER + "\n" + PDF})
        self.assertEqual(len(response.json["links"]), 2)

    def test_different_papers(self):
        self.assertNotEqual(paper_id("https://doi.org/10.18653/v1/2023.acl-long.334"), paper_id(PAPER))

    @unittest.skipUnless(os.getenv("LIVE_TESTS") == "1", "Requires internet")
    def test_research_pages(self):
        result = analyze([
            "https://research.google/pubs/attention-is-all-you-need/",
            "https://huggingface.co/papers/1706.03762",
            "https://aclanthology.org/2023.acl-long.334/",
        ])
        self.assertEqual(result["unread"], 0)
        self.assertIn("published", result["pages"][2]["dates"])
        self.assertEqual(len(result["pairs"]), 1)
        match = result["pairs"][0]
        self.assertEqual((match["a"], match["b"]), (1, 2))
        self.assertTrue(match["excerpt"])
        self.assertIn("Both pages link to arXiv:1706.03762", match["details"])


if __name__ == "__main__":
    unittest.main()
