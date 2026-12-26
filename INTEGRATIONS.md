# Use SourceTrace with an agent

| Where the report lives | Start here |
| --- | --- |
| ChatGPT, Claude, Gemini, Grok or another web app | Expand its citations, select the report and use the [browser extension](#browser-extension). You can also paste Markdown into the [web viewer](https://fawwazraza.github.io/SourceTrace/map.html). |
| Exported Word document or PDF | Use **Import report** in the [local app](README.md#quick-start), then **Map citations offline**. |
| Agent with skill support | Install the [skill ZIP](https://fawwazraza.github.io/SourceTrace/sourcetrace-skill.zip). |
| IDE or agent that supports MCP | [Generate the server settings](#mcp-server) with the Python interpreter that runs SourceTrace. |
| Shell, CI pipeline or custom integration | Use the [report CLI](#report-cli). |

The common input is a report with web links or resolvable citations. SourceTrace has no access to your chat account, private conversations or a provider's internal citation records. Exported formats and visible answer markup vary across products.

## Browser extension

1. Download and extract the [extension ZIP](https://fawwazraza.github.io/SourceTrace/sourcetrace-extension.zip). Keep the folder containing `manifest.json`.
2. In `edge://extensions` or `chrome://extensions`, turn on developer mode, click **Load unpacked** and select the folder.
3. Expand the references and highlight the answer plus its source list. Open SourceTrace and click **Map report in browser**. Without a selection it looks for a visible answer, article or main page. Check the captured text before relying on the map.
4. Click a passage to highlight its connections. Choose a source from the dropdown to find every passage that cites it. Export the full graph as JSON or Mermaid, including results outside the current filter.

If your browser restricts extensions or the response uses inaccessible widgets, copy the report with links into the [web viewer](https://fawwazraza.github.io/SourceTrace/map.html). With the local app running, the separate **Open SourceTrace** action sends your selected links to the review screen for content comparison.

## Agent skill

[Download the skill](https://fawwazraza.github.io/SourceTrace/sourcetrace-skill.zip). The ZIP includes a folder named `sourcetrace` with the skill instructions, a standalone HTML viewer and Python scripts. Review the files before installing.

- **Codex** users can extract that folder into the project's `.agents/skills/` directory. The result should be `.agents/skills/sourcetrace/SKILL.md`. Invoke `$sourcetrace`. [Skill locations](https://learn.chatgpt.com/docs/build-skills)
- **Claude Code** users can extract it into `.claude/skills/` in a project and invoke `/sourcetrace`. [Claude Code skills](https://code.claude.com/docs/en/skills)
- **ChatGPT** users with skill uploads enabled can open **Skills**, select **Add** and choose **Upload from your computer**. Availability and scanning depend on the workspace. [ChatGPT skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
- **Claude** users with custom skills enabled can upload the ZIP from the skills settings. [Claude skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

Try asking the agent to map a research report, export an interactive HTML graph and list unresolved references. The host needs a compatible Python runtime and the bundled dependencies for direct document parsing. When Python execution is unavailable, open the included `viewer.html` locally and paste the report text. Installing a skill does not automatically connect a separate MCP server.

## MCP server

Follow the [local setup](README.md#quick-start) first. In the clone, run one of these commands with the virtual environment’s Python. On Windows replace `python` with `.\.venv\Scripts\python.exe`.

~~~sh
python packages.py --config codex
python packages.py --config vscode
python packages.py --config json
~~~

These commands print settings with absolute local paths. Merge the relevant entry with your existing settings. Keep machine-specific paths private. The first prints a TOML server entry, the second prints a VS Code `servers` entry and the last prints JSON for clients that use `mcpServers`. For other stdio clients use the same executable and script argument. Use a client that runs on the same host as the paths it references.

| Tool | Input and behavior |
| --- | --- |
| `map_report` | Pass a string in `report`. Set `include_mermaid` to true for diagram text. No web requests or file access. |
| `compare_snapshot` | Pass a saved snapshot object under `snapshot`. Compares the supplied text offline. |
| `compare_urls` | Available only when launched with `--allow-web` over stdio. Requests 2–20 public URLs and follows redirects. |

For a local Streamable HTTP client run `python mcp_server.py --http` and connect to `http://127.0.0.1:8000/mcp`. Only offline tools are exposed. Keep this unauthenticated service on loopback. A hosted agent cannot reach your computer's loopback address directly. The [ChatGPT MCP setup guide](https://developers.openai.com/plugins/deploy/connect-chatgpt) describes private tunnels and HTTPS endpoints. The public SourceTrace website serves static files only.

## Report CLI

~~~sh
python cli.py --report examples/transformer.md --html citation-map.html --mermaid citation-map.mmd
~~~

Use the same command with a DOCX, PDF or text file. The command prints JSON to stdout and creates the requested files without overwriting existing exports. Every item in `claims` contains a section, text and a list of one-based indexes into `sources`. An empty source count means no passage could be assigned. Check `unresolved` for missing or ambiguous citation numbers.

For a report with numbered citations, include the reference list. For example

~~~text
The Transformer replaced recurrence with attention [1].
BERT uses context from both directions [2].

Sources
1. https://arxiv.org/abs/1706.03762
2. https://arxiv.org/abs/1810.04805
~~~

Use up to 200,000 characters, 500 source URLs and 2,000 cited passages per map. The viewer shows eight passages at a time. Report imports accept up to 10 MB and PDFs up to 100 pages. PDF line breaks, missing links and scanned pages may require cleanup. SourceTrace lists PDF link annotations separately when their position in the prose is unclear. The browser parser covers common formats. Use the Python CLI for document handling and more complete Markdown parsing.

## Rebuild the downloads

Run `python packages.py --build ../downloads` from the installed clone. Only the explicitly listed runtime files, skill and license enter the archives. Downloaded source text, local paths and review notes remain outside the packages.
