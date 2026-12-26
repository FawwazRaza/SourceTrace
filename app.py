from flask import Flask, abort, render_template, request

from analysis import analyze
from sources import clean_url
from claims import extract_links, selected_claims

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=1_000_000, MAX_FORM_MEMORY_SIZE=900_000, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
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
    return render_template("index.html")


@app.post("/review")
def review():
    text = request.form.get("text", "")
    if len(text) > 200000:
        return {"error": "Please use a report under 200,000 characters."}, 400
    links = extract_links(text)
    if not links:
        return {"error": "No web links found. Include an http or https URL, or a DOI."}, 400
    return {"links": links, "limit": LIMIT}


@app.post("/report")
def report():
    try:
        urls = list(dict.fromkeys(clean_url(url) for url in request.form.getlist("url")))
    except ValueError:
        abort(400)
    if not 2 <= len(urls) <= LIMIT:
        abort(400)
    claims = selected_claims(request.form.get("text", ""), urls)
    return render_template("report.html", claims=claims, **analyze(urls))


if __name__ == "__main__":
    app.run(port=5178)
