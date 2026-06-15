from pathlib import Path

from site_signal.analyze import analyze_site
from site_signal.extract import extract_page_snapshot
from site_signal.fetch import discover_candidate_urls

FIXTURES = Path(__file__).parent / "fixtures"


def test_extract_page_snapshot_parses_signals():
    html = (FIXTURES / "b2b_saas.html").read_text(encoding="utf-8")
    page = extract_page_snapshot("https://example.com", html)

    assert page.title == "FlowPilot | B2B workflow automation"
    assert page.h1 == ["Automate repetitive work without rebuilding your stack"]
    assert page.form_count == 1
    assert any("pricing" in link for link in page.links)
    assert "Book a demo" in page.ctas
    assert page.page_type == "pricing"


def test_analyze_site_classifies_b2b_saas():
    html = (FIXTURES / "b2b_saas.html").read_text(encoding="utf-8")
    page = extract_page_snapshot("https://flowpilot.example", html)
    brief = analyze_site("https://flowpilot.example", [page])

    assert brief.company_type == "B2B SaaS"
    assert brief.priority_score >= 60
    assert brief.pains
    assert brief.opportunities
    assert "demo" in brief.outreach_angle.lower() or "manual" in brief.outreach_angle.lower()


def test_analyze_site_classifies_ecommerce():
    html = (FIXTURES / "ecommerce.html").read_text(encoding="utf-8")
    page = extract_page_snapshot("https://nordiccart.example", html)
    brief = analyze_site("https://nordiccart.example", [page])

    assert brief.company_type == "E-commerce"
    assert brief.priority_score >= 50
    assert any("conversion" in pain.lower() or "operational" in pain.lower() for pain in brief.pains + brief.opportunities)


def test_discover_candidate_urls_prefers_high_intent_pages():
    html = """
    <html><body>
      <a href="/about">About</a>
      <a href="/pricing">Pricing</a>
      <a href="/blog">Blog</a>
      <a href="/contact">Contact</a>
    </body></html>
    """
    urls = discover_candidate_urls("https://example.com", html, max_pages=3)
    assert urls[0].endswith("/pricing")
    assert any(url.endswith("/contact") for url in urls)
