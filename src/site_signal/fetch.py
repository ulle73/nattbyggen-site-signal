from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx

from .extract import extract_page_snapshot
from .models import PageSnapshot

PRIORITY_HINTS = [
    "pricing",
    "plans",
    "demo",
    "book",
    "contact",
    "about",
    "services",
    "solutions",
    "products",
    "features",
    "customers",
    "case-studies",
    "case_studies",
    "shop",
    "store",
]


@dataclass
class FetchResult:
    url: str
    final_url: str
    status_code: int
    html: str


def fetch_html(url: str, timeout: float = 15.0) -> FetchResult:
    with httpx.Client(follow_redirects=True, timeout=timeout, headers={"User-Agent": "site-signal/0.1"}) as client:
        response = client.get(url)
    return FetchResult(url=url, final_url=str(response.url), status_code=response.status_code, html=response.text)


def _same_host(base_url: str, candidate_url: str) -> bool:
    base = urlparse(base_url)
    cand = urlparse(candidate_url)
    return cand.scheme in {base.scheme, "http", "https"} and cand.netloc == base.netloc


def discover_candidate_urls(base_url: str, html: str, max_pages: int = 4) -> list[str]:
    homepage = extract_page_snapshot(base_url, html, final_url=base_url, status_code=200)
    scored: list[tuple[int, str]] = []
    seen: set[str] = set()
    base_parsed = urlparse(base_url)
    base_origin = f"{base_parsed.scheme}://{base_parsed.netloc}"
    for link in homepage.links:
        absolute = urljoin(base_origin, link)
        if not _same_host(base_url, absolute):
            continue
        normalized = absolute.split("#")[0].rstrip("/")
        if normalized in seen:
            continue
        seen.add(normalized)
        path = urlparse(normalized).path.lower()
        score = 0
        for idx, hint in enumerate(PRIORITY_HINTS):
            if hint in path:
                score += 100 - idx * 4
        if path in {"", "/"}:
            score += 5
        scored.append((score, normalized))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [url for _, url in scored[:max_pages]]


def crawl_site(base_url: str, max_pages: int = 4) -> list[PageSnapshot]:
    pages: list[PageSnapshot] = []
    root = fetch_html(base_url)
    pages.append(extract_page_snapshot(base_url, root.html, final_url=root.final_url, status_code=root.status_code))

    candidate_urls = discover_candidate_urls(base_url, root.html, max_pages=max_pages - 1)
    for url in candidate_urls:
        try:
            result = fetch_html(url)
        except Exception:
            continue
        pages.append(extract_page_snapshot(url, result.html, final_url=result.final_url, status_code=result.status_code))
    return pages


def crawl_many(urls: list[str], max_pages: int = 4) -> list[list[PageSnapshot]]:
    return [crawl_site(url, max_pages=max_pages) for url in urls]
