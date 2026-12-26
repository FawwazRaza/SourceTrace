import argparse

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from snapshots import Snapshot, capture

server = FastMCP("SourceTrace")


@server.tool(description="Compare 2–20 supplied page records offline. Reads no files or URLs.",
             annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def compare_snapshot(snapshot: Snapshot) -> dict:
    return snapshot.compare()


def compare_urls(urls: list[str]) -> dict:
    return capture(urls).compare()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-web", action="store_true", help="Enable fetching public HTTP and HTTPS pages")
    if parser.parse_args().allow_web:
        server.add_tool(compare_urls, description="Request and compare 2–20 public URLs.",
                        annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
    server.run(transport="stdio")
