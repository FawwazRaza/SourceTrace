import json
from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel, Field, field_validator

from analysis import compare_pages
from sources import clean_url, fetch


class PageDate(BaseModel):
    date: str
    field: str


class WebPage(BaseModel):
    url: str
    title: str
    text: str = ""
    error: str = ""
    links: list[str] = Field(default_factory=list, max_length=20000)
    addresses: list[str] = Field(default_factory=list)
    ids: list[str] = Field(default_factory=list)
    dates: dict[str, PageDate] = Field(default_factory=dict)

    @field_validator("url")
    @classmethod
    def validate_url(cls, url):
        return clean_url(url)

    def record(self):
        page = self.model_dump()
        page["links"] = {clean_url(link) for link in self.links}
        page["addresses"] = {clean_url(url) for url in self.addresses} | {self.url}
        page["ids"] = set(self.ids)
        if not self.text.strip() and not self.error:
            page["error"] = "No readable text"
        return page


class Snapshot(BaseModel):
    pages: list[WebPage] = Field(min_length=2, max_length=20)
    normalize: bool = False

    def compare(self):
        records = [page.record() for page in self.pages]
        return compare_pages(records, self.normalize)


def capture(urls, normalize=False):
    cleaned = list(dict.fromkeys(clean_url(url) for url in urls))
    if not 2 <= len(cleaned) <= 20:
        raise ValueError("Select 2–20 distinct URLs.")
    with ThreadPoolExecutor(max_workers=5) as pool:
        pages = list(pool.map(fetch, cleaned))
    for page in pages:
        for key in ("addresses", "links", "ids"):
            page[key] = sorted(page[key])
    return Snapshot(pages=pages, normalize=normalize)


def load_snapshot(data):
    if len(data) > 30_000_000:
        raise ValueError("Snapshot exceeds 30 MB.")
    return Snapshot.model_validate(json.loads(data))
