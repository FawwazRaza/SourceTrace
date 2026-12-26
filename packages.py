import argparse
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
VIEWER = ["map.html", "map.css", "map.js", "parse.js"]
EXTENSION = VIEWER + ["capture.js", "manifest.json", "popup.html", "popup.js"]
SCRIPTS = ["cli.py", "report_files.py", "report_map.py", "sources.py", "claims.py",
           "analysis.py", "snapshots.py", "requirements.txt"]


def build_packages(folder):
    from report_map import graph_html

    folder.mkdir(exist_ok=True, parents=True)
    with ZipFile(folder / "sourcetrace-extension.zip", "w", ZIP_DEFLATED) as archive:
        for name in EXTENSION:
            archive.write(ROOT / "extension" / name, name)
        archive.write(ROOT / "LICENSE", "LICENSE")
    with ZipFile(folder / "sourcetrace-skill.zip", "w", ZIP_DEFLATED) as archive:
        archive.write(ROOT / "skills/sourcetrace/SKILL.md", "sourcetrace/SKILL.md")
        archive.write(ROOT / "LICENSE", "sourcetrace/LICENSE")
        archive.writestr("sourcetrace/viewer.html", graph_html())
        for name in SCRIPTS:
            archive.write(ROOT / name, "sourcetrace/scripts/" + name)
        for name in VIEWER:
            archive.write(ROOT / "extension" / name, "sourcetrace/scripts/extension/" + name)


def config(client):
    command = sys.executable
    args = [str(ROOT / "mcp_server.py")]
    if client == "codex":
        return f"[mcp_servers.sourcetrace]\ncommand = {json.dumps(command)}\nargs = {json.dumps(args)}"
    server = {"command": command, "args": args}
    if client == "vscode":
        server["type"] = "stdio"
    key = "servers" if client == "vscode" else "mcpServers"
    return json.dumps({key: {"sourcetrace": server}}, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--config", choices=["codex", "vscode", "json"])
    actions.add_argument("--build", type=Path)
    args = parser.parse_args()
    if args.config:
        print(config(args.config))
    else:
        build_packages(args.build)
