import csv
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from analysis import passages
from sources import fetch


def cases():
    papers = ["1706.03762", "1810.04805", "2005.11401", "2103.00020", "2203.02155",
              "2302.13971", "2307.09288", "2407.21783", "1910.10683", "2305.18290",
              "2112.10752", "2005.14165", "2201.11903", "2106.09685", "2010.11929"]
    arxiv = ["https://arxiv.org/abs/" + p for p in papers]
    copies = ["https://huggingface.co/papers/" + p for p in papers]
    docs = ["https://docs.python.org/3/library/" + name + ".html"
            for name in ("pathlib", "os", "csv", "json", "time", "datetime", "random", "statistics")]
    for start, end, numbers, paths in [(0, 10, [9110, 9111], [0, 2, 4]), (10, 15, [9112], [6])]:
        split = "development" if start == 0 else "reserved"
        for i in range(start, end - 1):
            yield split, "abstract", True, arxiv[i], copies[i]
        for n in numbers:
            yield split, "republication", True, f"https://www.rfc-editor.org/rfc/rfc{n}.txt", f"https://datatracker.ietf.org/doc/html/rfc{n}"
        for i in paths:
            yield split, "boilerplate", False, docs[i], docs[i + 1]
        for i in range(start, end - 1, 2):
            yield split, "separate studies", False, arxiv[i], arxiv[i + 1]
        yield split, "unrelated", False, docs[paths[0]], arxiv[end - 1]
        if start == 10:
            yield split, "unrelated", False, docs[7], copies[10]


def measure(url):
    page = fetch(url)
    return passages(page["text"]), page["title"], page["error"]


def run():
    rows = list(cases())
    urls = list(dict.fromkeys(url for row in rows for url in row[-2:]))
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = dict(zip(urls, pool.map(measure, urls)))
    counts = Counter()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["date", "split", "category", "expected", "left", "right", "title_a", "title_b",
                     "shared", "smaller", "baseline", "strict", "error"])
    for split, category, expected, a, b in rows:
        left, title_a, error_a = records[a]
        right, title_b, error_b = records[b]
        error = error_a or error_b
        shared = len(left.keys() & right.keys())
        size = min(len(left), len(right))
        results = []
        for name, minimum, ratio in [("baseline", 18, .15), ("strict", 30, .30)]:
            found = shared >= minimum and shared >= size * ratio
            result = "hit" if found == expected else ("false positive" if found else "miss")
            results.append("unavailable" if error else result)
            counts[split, name, results[-1]] += 1
        writer.writerow([date.today(), split, category, expected, a, b, title_a, title_b,
                         shared, size, *results, error])
    print(dict(counts), file=sys.stderr)


if __name__ == "__main__":
    run()
