import argparse
import json
from pathlib import Path

from snapshots import capture, load_snapshot


def main():
    parser = argparse.ArgumentParser(description="Compare web citations and print a JSON report.")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--fetch", nargs="+", metavar="URL", help="Download and compare 2–20 public URLs")
    inputs.add_argument("--replay", type=Path, help="Compare a local snapshot offline")
    parser.add_argument("--save", type=Path, help="Save fetched pages, including text, for local replay")
    parser.add_argument("--normalize", action="store_true", help="Ignore Arabic vowel marks and elongation")
    args = parser.parse_args()
    try:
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
