import argparse
import json
from pathlib import Path

from snapshots import capture, load_snapshot
from report_files import read_report
from report_map import graph_html, mermaid, report_graph


def main():
    parser = argparse.ArgumentParser(description="Compare web citations and print a JSON report.")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--fetch", nargs="+", metavar="URL", help="Download and compare 2–20 public URLs")
    inputs.add_argument("--replay", type=Path, help="Compare a local snapshot offline")
    inputs.add_argument("--report", type=Path, help="Map citations in a TXT, Markdown, DOCX or PDF report offline")
    parser.add_argument("--html", type=Path, help="Save an interactive map for --report")
    parser.add_argument("--mermaid", type=Path, help="Save a Mermaid diagram for --report")
    parser.add_argument("--save", type=Path, help="Save fetched pages, including text, for local replay")
    parser.add_argument("--normalize", action="store_true", help="Ignore Arabic vowel marks and elongation")
    args = parser.parse_args()
    try:
        if args.report:
            if args.save or args.normalize:
                parser.error("--save and --normalize require --fetch.")
            with args.report.open("rb") as file:
                report = read_report(args.report.name, file.read(10_000_001))
            result = report_graph(report["text"])
            if report["warning"]:
                result["warning"] = report["warning"]
            for target, render in ((args.html, graph_html), (args.mermaid, mermaid)):
                if target:
                    with target.open("x", encoding="utf8") as output:
                        output.write(render(result))
            print(json.dumps(result, indent=2))
            return
        if args.html or args.mermaid:
            parser.error("--html and --mermaid require --report.")
        if args.replay:
            if args.save or args.normalize:
                parser.error("Replay uses the saved settings. Use --save or --normalize with --fetch.")
            snapshot = load_snapshot(args.replay.read_bytes())
        else:
            snapshot = capture(args.fetch, args.normalize)
        result = snapshot.compare()
        if args.save:
            data = snapshot.model_dump_json(indent=2)
            if len(data.encode()) > 30_000_000:
                parser.error("Snapshot exceeds 30 MB. Select fewer sources.")
            with args.save.open("x", encoding="utf-8", newline="\n") as file:
                file.write(data)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
