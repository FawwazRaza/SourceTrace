import argparse
from pathlib import Path

from flask import render_template

from app import app
from claims import extract_links, selected_claims
from snapshots import capture
from report_map import graph_html, report_graph
from packages import build_packages


def build(folder):
    text = Path(app.root_path, "examples/transformer.md").read_text(encoding="utf8")
    urls = [item["url"] for item in extract_links(text)]
    report = capture(urls).compare()
    pairs = {(p["a"], p["b"]) for p in report["pairs"] if p["kind"] == "Shared text"}
    if report["unread"] or pairs != {(1, 2), (1, 3), (2, 3), (4, 5)}:
        raise ValueError("The example sources changed. Review the matches before publishing.")
    folder.mkdir(exist_ok=True)
    with app.test_request_context():
        example = render_template("report.html", hosted=True, claims=selected_claims(text, urls),
                                  result=report, **report)
        compare = render_template("compare.html", hosted=True)
    (folder / "index.html").write_text(example, encoding="utf8")
    (folder / "compare.html").write_text(compare, encoding="utf8")
    (folder / "map.html").write_text(graph_html(report_graph(text)), encoding="utf8")
    build_packages(folder)
    (folder / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the public demo from the five example URLs.")
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
