from urllib.parse import urlsplit
from urllib.request import (
    Request,
    build_opener,
    HTTPRedirectHandler,
)
from html.parser import HTMLParser


ALLOWED_HOSTS = {
    "www.txcourts.gov",
    "txcourts.gov",
}

MAX_RESPONSE_SIZE = 2 * 1024 * 1024


def validate_source_url(url):
    parsed = urlsplit(url)

    if parsed.scheme != "https":
        raise ValueError("Only HTTPS URLs are allowed.")

    if parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Source domain is not approved.")

    if parsed.username or parsed.password:
        raise ValueError("URL credentials are not allowed.")

    if parsed.port not in (None, 443):
        raise ValueError("Unsupported URL port.")

    return url


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):
        return None


class PageParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.title = []
        self.text = []
        self.in_title = False
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.skip += 1

        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.skip = max(0, self.skip - 1)

        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.skip:
            return

        data = data.strip()

        if not data:
            return

        if self.in_title:
            self.title.append(data)

        self.text.append(data)


def parse_html(html):
    parser = PageParser()
    parser.feed(html)

    return {
        "title": " ".join(parser.title),
        "text": "\n".join(parser.text),
    }


def fetch_page(url):
    url = validate_source_url(url)

    request = Request(
        url,
        headers={
            "User-Agent": "JDI-Metadata-Prototype/1.0"
        },
    )

    opener = build_opener(NoRedirect())

    with opener.open(request, timeout=15) as response:

        if response.headers.get_content_type() != "text/html":
            raise ValueError("Expected an HTML document.")

        content = response.read(MAX_RESPONSE_SIZE + 1)

        if len(content) > MAX_RESPONSE_SIZE:
            raise ValueError("Source document is too large.")

        encoding = (
            response.headers.get_content_charset()
            or "utf-8"
        )

        html = content.decode(
            encoding,
            errors="replace"
        )

    return parse_html(html)
