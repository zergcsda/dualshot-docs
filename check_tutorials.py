from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
SLUGS = ("how-to-record-front-and-back-camera-iphone", "iphone-vlog-film-yourself-and-the-view")
TUTORIALS = [f"{slug}{suffix}.html" for slug in SLUGS for suffix in ("", "_zh")]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.title = ""
        self.description = ""
        self.canonical = ""
        self.references = []
        self.main_text = []
        self.in_title = False
        self.in_main = False
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.in_main = True
        if tag == "meta" and attributes.get("name") == "description":
            self.description = attributes.get("content", "")
        if tag == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes.get("href", "")
        self.references.extend(attributes[key] for key in ("href", "src", "poster") if attributes.get(key))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_main:
            self.main_text.append(data)


pages = {path.name: Page(path) for path in sorted(ROOT.glob("*.html"))}
for field in ("title", "description", "canonical"):
    counts = Counter(getattr(page, field) for page in pages.values())
    for name in TUTORIALS:
        value = getattr(pages[name], field)
        assert value and counts[value] == 1, f"{name}: missing or duplicate {field}"
        if field == "canonical":
            assert value == f"https://dualshot.keepsub.com/{name}", f"{name}: incorrect canonical"
print("PASS: 4 tutorial pages have unique titles, descriptions and canonicals.")

checked = 0
for name, page in pages.items():
    for reference in page.references:
        url = urlsplit(reference)
        if url.netloc and url.hostname != "dualshot.keepsub.com":
            continue
        if url.scheme and url.scheme not in ("http", "https"):
            continue
        path = unquote(url.path)
        target = ROOT / path.lstrip("/") if path.startswith("/") or url.netloc else ROOT / name if not path else ROOT / path
        if target.is_dir():
            target /= "index.html"
        assert target.is_file(), f"{name}: unresolved internal reference {reference}"
        checked += 1
print(f"PASS: {checked} internal links/assets resolve across {len(pages)} HTML pages.")

word_counts = []
for slug in SLUGS:
    count = len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", " ".join(pages[slug + ".html"].main_text)))
    assert 700 <= count <= 1000, f"{slug}: {count} words, expected 700–1000"
    word_counts.append(count)
print(f"PASS: English word counts: recording={word_counts[0]}, vlog={word_counts[1]}.")
