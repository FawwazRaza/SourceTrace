import argparse

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from snapshots import Snapshot, capture
from report_map import mermaid, report_graph

server = FastMCP("SourceTrace", stateless_http=True, json_response=True)


@server.tool(description="Build an offline citation graph from supplied Markdown or plain text. "
             "Source numbers are one-based. Include numbered references and their URLs. No sites or files are read.",
             annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def map_report(report: str, include_mermaid: bool = False) -> dict:
    result = report_graph(report)
    if include_mermaid:
        result["mermaid"] = mermaid(result)
    return result


@server.tool(description="Compare 2–20 supplied page records offline. Reads no files or URLs.",
             annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def compare_snapshot(snapshot: Snapshot) -> dict:
    return snapshot.compare()


def compare_urls(urls: list[str]) -> dict:
    return capture(urls).compare()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-web", action="store_true", help="Enable fetching public HTTP and HTTPS pages")
    parser.add_argument("--http", action="store_true", help="Serve offline tools on http://127.0.0.1:8000/mcp")
    args = parser.parse_args()
    if args.http and args.allow_web:
        parser.error("Web fetching is available over stdio only.")
    if args.allow_web:
        server.add_tool(compare_urls, description="Request and compare 2–20 public URLs.",
                        annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
    server.run(transport="streamable-http" if args.http else "stdio")
