# SourceTrace

**How many different studies are behind a report’s citations?** SourceTrace maps links, paper identifiers and repeated passages so you can see where sources overlap. Review each cited sentence, open the papers and record what the evidence supports.

[Explore the live report](https://fawwazraza.github.io/SourceTrace/) · [Compare two passages in your browser](https://fawwazraza.github.io/SourceTrace/compare.html) · [Run locally](#quick-start)

[![Source map showing a group of three Transformer records and a pair of BERT records](examples/source-map.png)](https://fawwazraza.github.io/SourceTrace/)

## Map your own research report

[Open the citation map](https://fawwazraza.github.io/SourceTrace/map.html) | [Download the agent skill](https://fawwazraza.github.io/SourceTrace/sourcetrace-skill.zip) | [Download the browser extension](https://fawwazraza.github.io/SourceTrace/sourcetrace-extension.zip)

Open **Paste a report or import a graph** to replace the example. Use Markdown with links or numbered citations with their reference list. Choose a source to find all the passages citing it. Save JSON to reopen the full graph or Mermaid for a diagram.

To map a Word or PDF report, use **Import report** in the local app, then **Map citations offline**. This maps up to 500 sources without requesting any of them. **Review links** lets you select up to 20 for a deeper comparison. **Attach PDF sources** compares supporting papers against each other.

The [integration guide](INTEGRATIONS.md) covers browser answers from ChatGPT, Claude, Gemini and Grok, portable skills, IDE configuration, MCP and the report CLI.

## Try the example

The [sample report](examples/transformer.md) cites five pages across three sentences. One page appears twice, so there are six citation decisions to make.

1. Open the [interactive report](https://fawwazraza.github.io/SourceTrace/) and select **Sources 1 + 2 + 3**. [Google Research](https://research.google/pubs/attention-is-all-you-need/) and [Hugging Face](https://huggingface.co/papers/1706.03762) point back to the same [Transformer paper](https://arxiv.org/abs/1706.03762). Scroll to **Connections** to see the shared wording.
2. Select **Language understanding** under **Review by claim**. Read the [BERT preprint](https://arxiv.org/abs/1810.04805) and [conference publication](https://aclanthology.org/N19-1423/). Decide whether each supports the sentence about bidirectional context. You can mark a paper as an original publication even when it only partly supports a particular claim.
3. Choose **Save notes** to keep your decisions. Choose **Save HTML** for a standalone copy of the map. Reopen the HTML offline and use **Load notes** to restore the review.

The public demo uses a saved comparison. The [text tool](https://fawwazraza.github.io/SourceTrace/compare.html) runs on two passages in the current tab. Run the local app to fetch links or process PDFs and DOCX files. No account, model or API key is required.

## Quick start

Install Git and Python 3.13, then clone the project.

~~~sh
git clone https://github.com/FawwazRaza/SourceTrace.git
cd SourceTrace
~~~

**Windows PowerShell**

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
~~~

**macOS or Linux**

~~~sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
~~~

Open [127.0.0.1:5178](http://127.0.0.1:5178/). Choose **Try a real report**, **Review links**, then **Trace sources**. Keep the terminal open while working. Press Ctrl+C to stop the server.

For your own review, paste Markdown, URLs or DOIs, or import a text file. Put a link in the sentence it supports so the claim picker can connect them. Choose 2–20 sources, including up to three text PDFs of up to 10 MB and 100 pages each. Scanned pages require separate OCR.

## Edge and Chrome extension

1. Open `edge://extensions` or `chrome://extensions`.
2. Enable **Developer mode**, select **Load unpacked** and choose the [extension](extension) folder inside the clone. Keep that folder in place.
3. On a regular web page, highlight a passage containing citations or leave the selection empty to scan the page. Open SourceTrace from the extensions menu.
4. Click **Map report in browser** to draw the graph without running a server. For content comparison, start the local app. Pick 2–20 links and click **Open SourceTrace**. Confirm the addresses in the local app before tracing them.

The extension uses [activeTab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) and scripting when you invoke it. It passes selected URLs to the local app. The mapping option preserves visible text and hyperlinks. Expand collapsed citations before selecting. After updating the clone, reload the extension in the extensions manager.

## Reading a match

| Signal | What to check |
| --- | --- |
| Same reference | A shared URL, DOI or arXiv identifier can connect multiple versions of a paper. |
| Shared text | Inspect the excerpt. Abstracts, quotes and site templates can all repeat. |
| Direct link | An arrow points to the page being cited. Follow it to inspect the source. |
| Common citation | Two pages refer to another paper. Check whether they use the same result. |

The matcher counts distinct eight-word sequences, ignoring case and punctuation. A match needs at least 18 shared sequences covering 15% or more of the smaller set. It examines the first 12,000 words of web text or up to 12,000 distinct sequences per PDF. For arXiv it uses the abstract page. Optional Arabic and Urdu normalization ignores selected vowel marks and elongation.

Groups connect records through shared references or text. Two members may be connected through a third. Select a numbered node to inspect individual pairs. Dates come from page metadata. A missing match can reflect paraphrasing, blocked access or incomplete text. The map cannot establish first authorship, independence or factual accuracy on its own.

## Exports and privacy

| File | Contents | How to use it |
| --- | --- | --- |
| HTML report | Interactive map, cited sentences and excerpts, without attached PDF files | Open in a browser |
| Notes JSON | Roles and support decisions, cited sentences and source list | Load into the same report and selection |
| Report JSON | Source metadata and pair comparisons | Analyze in another tool |
| CLI snapshot | Extracted web text, links and comparison settings | Replay offline from the CLI or home page |

The local server processes the report on your machine. Selected sites and redirects receive requests when you trace URLs. Remove private or signed links first. Use trusted PDFs and keep snapshots, notes and sensitive exports private. Leave the server bound to localhost.

## Command line and MCP

Use the virtual environment’s Python for the commands below. On Windows, substitute `.\.venv\Scripts\python.exe` for `python`.

~~~sh
python cli.py --fetch https://arxiv.org/abs/1706.03762 https://huggingface.co/papers/1706.03762 --save paper.snapshot.json
python cli.py --replay paper.snapshot.json
~~~

Both commands print a JSON report. Use a new filename for each capture. The first command contacts the sites and the second works offline.

For an MCP client, configure a stdio server with the absolute path to the virtual environment’s Python as the command and the absolute path to `mcp_server.py` as its argument. The offline tool `map_report` accepts report text and returns a citation graph. The tool `compare_snapshot` accepts the snapshot object under `snapshot`. Add `--allow-web` to the startup arguments to expose `compare_urls`, which accepts a list of public URLs under `urls`.

## Development

~~~sh
python -m unittest
python benchmark.py > pairs.csv
~~~

The default tests run offline. Set `LIVE_TESTS=1` in your environment to include live checks. The benchmark contacts public pages and measures text overlap on abstracts, republications, separate studies and pages sharing a site template. Use `python publish_demo.py ../site` to rebuild the static demo from the five source pages. The build stops if the expected matches change.

Contributions are welcome. A useful match report includes two public URLs, the expected connection and the excerpt that led you to it. For matcher changes, add a regression test and check the reserved benchmark pairs separately.

The review workflow draws on research into citation quality and statement-level evidence auditing. See [ALCE](https://aclanthology.org/2023.emnlp-main.398/) and [DeepTRACE](https://arxiv.org/abs/2509.04499).

[MIT License](LICENSE)
