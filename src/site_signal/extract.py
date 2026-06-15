from __future__ import annotations

from html.parser import HTMLParser
import re
from urllib.parse import urljoin

from .models import PageSnapshot

CTA_HINTS = {
    "book a demo",
    "book demo",
    "request demo",
    "get a demo",
    "request a quote",
    "get a quote",
    "start free trial",
    "free trial",
    "contact us",
    "talk to sales",
    "get started",
    "read more",
    "learn more",
    "shop now",
    "buy now",
}

PAGE_TYPE_HINTS = {
    "pricing": ["pricing", "plans", "pricing and plans"],
    "contact": ["contact", "get in touch", "book a call"],
    "case_study": ["case study", "customer story", "success story"],
    "product": ["product", "solutions", "platform", "features"],
    "ecommerce": ["shop", "cart", "checkout", "collection", "product"],
}


class _SignalParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title_parts: list[str] = []
        self.meta_description = ""
        self.h1: list[str] = []
        self.h2: list[str] = []
        self.links: list[str] = []
        self.ctas: list[str] = []
        self.text_parts: list[str] = []
        self.form_count = 0
        self._capture: str | None = None
        self._current_href = ""
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "title":
            self._capture = "title"
        elif tag in {"h1", "h2"}:
            self._capture = tag
        elif tag == "a":
            self._capture = "a"
            self._current_href = attrs.get("href", "")
        elif tag == "button":
            self._capture = "button"
        elif tag == "form":
            self.form_count += 1
        elif tag == "meta":
            name = (attrs.get("name") or attrs.get("property") or "").lower()
            if name in {"description", "og:description", "twitter:description"}:
                self.meta_description = attrs.get("content", "").strip()
        elif tag in {"input", "textarea", "select"}:
            if attrs.get("type", "").lower() in {"submit", "button", "email", "text"}:
                value = attrs.get("value") or attrs.get("placeholder") or ""
                if value:
                    self.ctas.append(value.strip())

    def handle_endtag(self, tag: str):
        if tag in {"script", "style"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if tag == "title" and self._capture == "title":
            self._capture = None
        elif tag in {"h1", "h2", "a", "button"}:
            self._capture = None
            self._current_href = ""

    def handle_data(self, data: str):
        if self._skip_depth:
            return
        text = " ".join(data.split())
        if not text:
            return
        self.text_parts.append(text)
        if self._capture == "title":
            self.title_parts.append(text)
        elif self._capture == "h1":
            self.h1.append(text)
        elif self._capture == "h2":
            self.h2.append(text)
        elif self._capture == "a":
            self.links.append(self._current_href)
            self.ctas.append(text)
        elif self._capture == "button":
            self.ctas.append(text)


def _normalize_space(text: str) -> str:
    return " ".join(text.split()).strip()


def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.lower().strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(item.strip())
    return out


def _page_type(title: str, meta_description: str, h1: list[str], ctas: list[str]) -> str:
    haystack = " ".join([title, meta_description, *h1, *ctas]).lower()
    for page_type, hints in PAGE_TYPE_HINTS.items():
        if any(hint in haystack for hint in hints):
            return page_type
    return "home"


def extract_page_snapshot(url: str, html: str, final_url: str | None = None, status_code: int | None = None) -> PageSnapshot:
    parser = _SignalParser()
    parser.feed(html)
    parser.close()

    title = _normalize_space(" ".join(parser.title_parts))
    h1 = _dedupe_keep_order([_normalize_space(x) for x in parser.h1 if x.strip()])
    h2 = _dedupe_keep_order([_normalize_space(x) for x in parser.h2 if x.strip()])
    ctas = _dedupe_keep_order([_normalize_space(x) for x in parser.ctas if x.strip()])

    links = []
    for href in parser.links:
        href = href.strip()
        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        links.append(urljoin(final_url or url, href))
    links = _dedupe_keep_order(links)

    text = _normalize_space(" ".join(parser.text_parts))
    word_count = len(re.findall(r"\b\w+\b", text))

    return PageSnapshot(
        url=url,
        final_url=final_url or url,
        status_code=status_code,
        title=title,
        meta_description=_normalize_space(parser.meta_description),
        h1=h1,
        h2=h2,
        links=links,
        ctas=ctas,
        form_count=parser.form_count,
        word_count=word_count,
        page_type=_page_type(title, parser.meta_description, h1, ctas),
    )
