import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bs4 import BeautifulSoup
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import ValidationError

from app import app
from claims import selected_claims
from snapshots import Snapshot, capture

PAPER = "https://arxiv.org/abs/1706.03762"
COPY = "https://huggingface.co/papers/1706.03762"


class InterfaceTests(unittest.IsolatedAsyncioTestCase):
    def test_example_report(self):
        client = app.test_client()
        page = BeautifulSoup(client.get("/").data, "html.parser")
        text = json.loads(page.select_one("#example-text").string)
        response = client.post("/review", headers={"Origin": "http://localhost"}, data={"text": text})
        links = response.json["links"]
        self.assertEqual([link["count"] for link in links], [2, 1, 1, 1, 1])
        urls = [link["url"] for link in links]
        claims = selected_claims(text, urls)
        self.assertEqual([claim["sources"] for claim in claims], [[1], [2, 3, 1], [4, 5]])
        subset = selected_claims(text, urls[-2:])
        self.assertEqual(len(subset), 1)
        self.assertEqual(subset[0]["sources"], [1, 2])

    def test_link_limits(self):
        for urls in ([PAPER, PAPER + "#abstract"], [PAPER] * 2, []):
            with self.assertRaises(ValueError):
                capture(urls)

    def test_unavailable_sources(self):
        report = capture(["http://127.0.0.1/", "http://[::1]/"]).compare()
        self.assertEqual(report["unread"], 2)
        self.assertFalse(report["pairs"])

    def test_no_script_links_in_replay(self):
        with self.assertRaises(ValidationError):
            Snapshot(pages=[{"url": "javascript:void(0)", "title": ""}, {"url": PAPER, "title": ""}])

    def test_invalid_snapshot(self):
        response = app.test_client().post("/replay", headers={"Origin": "http://localhost"},
                                          data={"snapshot": (io.BytesIO(b"{}"), "review.json")})
        self.assertEqual(response.status_code, 400)

    async def test_offline_interfaces(self):
        snapshot = capture(["http://127.0.0.1/", "http://[::1]/"])
        await self.check_interfaces(snapshot)

    @unittest.skipUnless(os.getenv("LIVE_TESTS") == "1", "Requires internet")
    async def test_live_interfaces(self):
        snapshot = capture([PAPER, COPY, PAPER])
        self.assertTrue(snapshot.compare()["pairs"])
        await self.check_interfaces(snapshot)

    async def check_interfaces(self, snapshot):
        data = snapshot.model_dump_json().encode()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "review.snapshot.json")
            path.write_bytes(data)
            output = subprocess.check_output([sys.executable, "cli.py", "--replay", path])
        expected = json.loads(output)
        response = app.test_client().post("/replay", headers={"Origin": "http://localhost"},
                                          data={"snapshot": (io.BytesIO(data), "review.json")})
        self.assertEqual(response.status_code, 200)
        page = BeautifulSoup(response.data, "html.parser")
        self.assertEqual(json.loads(page.select_one("#result").string), expected)

        params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                tools = await session.list_tools()
                self.assertEqual({tool.name for tool in tools.tools}, {"compare_snapshot", "map_report"})
                report = Path("examples/transformer.md").read_text(encoding="utf8")
                mapped = await session.call_tool("map_report", {"report": report, "include_mermaid": True})
                self.assertFalse(mapped.isError)
                graph = json.loads(mapped.content[0].text)
                self.assertEqual(len(graph["sources"]), 5)
                self.assertEqual(graph["mermaid"].count(" --> "), 6)
                result = await session.call_tool("compare_snapshot", {"snapshot": json.loads(data)})
                self.assertFalse(result.isError)
                self.assertEqual(json.loads(result.content[0].text), expected)
