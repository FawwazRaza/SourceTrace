from pathlib import Path

from documents import read_pdf
from snapshots import load_snapshot
from flask import Flask, abort, render_template, request

from analysis import analyze
from sources import clean_url
from report_files import read_report
from report_map import graph_html, linked_claims, report_graph

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=32_000_000, MAX_FORM_MEMORY_SIZE=900_000, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
LIMIT = 20


@app.before_request
def local_only():
    if request.method == "POST" and request.headers.get("Origin") != request.host_url.rstrip("/"):
        abort(403)


@app.after_request
def privacy(response):
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def index():
    return render_template("index.html", example=Path(app.root_path, "examples/transformer.md").read_text(encoding="utf8"))


@app.post("/import")
def import_report():
    file = request.files.get("report")
    if not file:
        return {"error": "Select a report."}, 400
    try:
        return read_report(file.filename, file.read(10_000_001))
    except ValueError as error:
        return {"error": str(error)}, 400


@app.post("/map")
def map_report():
    try:
        graph = report_graph(request.form.get("text", ""))
    except ValueError as error:
        return {"error": str(error)}, 400
    if not graph["sources"]:
        return {"error": "No links found. Include the reference list with URLs or DOIs."}, 400
    return graph_html(graph)


@app.post("/review")
def review():
    text = request.form.get("text", "")
    if len(text) > 200000:
        return {"error": "Please use a report under 200,000 characters."}, 400
    try:
        links = report_graph(text)["sources"]
    except ValueError as error:
        return {"error": str(error)}, 400
    if not links and request.form.get("local") != "yes":
        return {"error": "No web links found. Include an http or https URL, or a DOI."}, 400
    return {"links": [{"url": item["url"], "count": item["count"]} for item in links], "limit": LIMIT}


@app.post("/report")
def report():
    try:
        urls = list(dict.fromkeys(clean_url(url) for url in request.form.getlist("url")))
    except ValueError:
        abort(400)
    files = [file for file in request.files.getlist("pdf") if file.filename]
    if not 2 <= len(urls) + len(files) <= LIMIT or len(files) > 3:
        abort(400)
    documents = [read_pdf(file.filename, file.read()) for file in files]
    for index, document in enumerate(documents):
        document["file"] = index
    normalize = "normalize" in request.form
    try:
        claims = linked_claims(report_graph(request.form.get("text", "")), urls)
    except ValueError:
        abort(400)
    result = analyze(urls, documents, normalize)
    return render_template("report.html", claims=claims, normalize=normalize, result=result, **result)


@app.post("/replay")
def replay():
    try:
        snapshot = load_snapshot(request.files["snapshot"].read())
        result = snapshot.compare()
    except (ValueError, RecursionError):
        return "Invalid SourceTrace snapshot. Select a JSON file saved with --save.", 400
    return render_template("report.html", claims=[], normalize=snapshot.normalize, result=result, **result)


if __name__ == "__main__":
    app.run(port=5178)
