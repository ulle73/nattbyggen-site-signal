from __future__ import annotations

from collections import Counter
from urllib.parse import urlparse

from .models import PageSnapshot, SiteBrief

INDUSTRY_KEYWORDS = {
    "E-commerce": ["shop", "checkout", "cart", "product", "collection", "shipping", "returns", "buy now"],
    "B2B SaaS": ["demo", "pricing", "platform", "workflow", "automation", "integration", "api", "dashboard"],
    "Agency / Consulting": ["services", "clients", "case study", "strategy", "retainer", "workshop", "audit"],
    "Industrial / Manufacturing": ["factory", "manufacturing", "production", "warehouse", "supplier", "industrial"],
    "Local Service Business": ["contact us", "book a call", "service", "quote", "near you", "local"],
    "Golf / Sports": ["golf", "club", "launch monitor", "fitting", "shaft", "putting", "training"],
}

PAIN_KEYWORDS = {
    "Conversion leaks": ["conversion", "abandon", "bounce", "checkout", "pricing", "lead"],
    "Manual work": ["manual", "spreadsheet", "copy", "email", "admin", "workflow"],
    "Growth pressure": ["scale", "grow", "faster", "more leads", "more sales", "pipeline"],
    "Trust gap": ["case study", "testimonial", "reviews", "clients", "customer stories"],
    "Operational friction": ["inventory", "logistics", "shipping", "returns", "integration", "support"],
}

CTA_PATTERNS = [
    "book a demo",
    "book demo",
    "request demo",
    "start free trial",
    "contact us",
    "get a quote",
    "get started",
    "talk to sales",
]

POSITIVE_SIGNAL_PATTERNS = ["pricing", "case study", "testimonial", "contact", "book", "demo", "free trial"]


def _flatten(page: PageSnapshot) -> str:
    return " ".join([page.title, page.meta_description, *page.h1, *page.h2, *page.ctas]).lower()


def _count_matches(text: str, keywords: list[str]) -> int:
    return sum(1 for keyword in keywords if keyword in text)


def _best_industry(pages: list[PageSnapshot]) -> tuple[str, int]:
    text = " ".join(_flatten(page) for page in pages)
    scores: Counter[str] = Counter()
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        scores[industry] = _count_matches(text, keywords)
    best, score = scores.most_common(1)[0] if scores else ("Unknown", 0)
    return (best if score else "Unknown", score)


def _infer_site_name(root_url: str, pages: list[PageSnapshot]) -> str:
    for page in pages:
        if page.title:
            title = page.title
            for separator in [" | ", " - ", " — "]:
                if separator in title:
                    return title.split(separator)[0].strip()
            return title.strip()
    host = urlparse(root_url).netloc
    return host.removeprefix("www.")


def _audience(industry: str, text: str) -> str:
    if industry == "E-commerce":
        return "E-commerce teams and store owners"
    if industry == "B2B SaaS":
        return "B2B buyers, sales teams and operators"
    if industry == "Agency / Consulting":
        return "Decision makers who buy services"
    if industry == "Industrial / Manufacturing":
        return "Operations, procurement and production managers"
    if industry == "Golf / Sports":
        return "Golfers, coaches and retail customers"
    if "quote" in text or "contact" in text:
        return "Prospects comparing vendors"
    return "Website visitors and potential buyers"


def _pains(text: str) -> list[str]:
    pains = []
    for label, keywords in PAIN_KEYWORDS.items():
        if _count_matches(text, keywords):
            pains.append(label)
    if "pricing" in text and "contact" not in text:
        pains.append("Pricing friction")
    if "demo" in text:
        pains.append("High-consideration buying journey")
    return pains[:4]


def _opportunities(pages: list[PageSnapshot], industry: str, pains: list[str]) -> list[str]:
    opportunities: list[str] = []
    page_types = {page.page_type for page in pages}
    if "pricing" in page_types:
        opportunities.append("Pricing page present — strong buying intent to mirror in outreach")
    if "case_study" in page_types:
        opportunities.append("Case studies present — social proof and specificity matter")
    if any(page.form_count for page in pages):
        opportunities.append("Forms exist — capture lead-gen and conversion friction")
    if any(page.ctas for page in pages):
        opportunities.append("Clear CTA copy available for messaging analysis")
    if industry == "B2B SaaS":
        opportunities.append("Likely automation and workflow pain to position against")
    if industry == "E-commerce":
        opportunities.append("Merchandising and conversion optimization angle")
    if "Manual work" in pains:
        opportunities.append("Manual process reduction angle")
    return opportunities[:5]


def _outreach_angle(site_name: str, industry: str, pains: list[str], opportunities: list[str], focus: str = "") -> str:
    pain = pains[0] if pains else "growth"
    opp = opportunities[0] if opportunities else "clearer conversion messaging"
    if focus == "demo":
        opp = "demo-led qualification"
    elif focus == "manual":
        pain = "manual work"
    return f"{site_name} looks like a {industry.lower()} opportunity; lead with {pain.lower()} and {opp.lower()}."


def _summary(site_name: str, industry: str, pages: list[PageSnapshot], score: int) -> str:
    page_count = len(pages)
    return f"{site_name} classified as {industry} from {page_count} analyzed page(s). Priority score {score}/100."


def _recommended_steps(pages: list[PageSnapshot]) -> list[str]:
    steps = ["Write a 1-paragraph outreach brief", "Extract 3 proof points from the site"]
    if any(page.page_type == "pricing" for page in pages):
        steps.append("Use pricing page language in the first email")
    if any(page.page_type == "case_study" for page in pages):
        steps.append("Reference one case study or customer story")
    if any(page.form_count for page in pages):
        steps.append("Audit the form friction and CTA placement")
    return steps[:4]


def score_site(pages: list[PageSnapshot], industry_score: int, pains: list[str], opportunities: list[str]) -> int:
    score = 0
    score += min(20, sum(1 for page in pages if page.title) * 6)
    score += min(12, sum(1 for page in pages if page.meta_description) * 4)
    score += min(16, sum(page.form_count for page in pages) * 8)
    score += min(18, sum(len(page.ctas) for page in pages) * 2)
    score += min(20, industry_score * 4)
    score += min(20, len(pains) * 5)
    score += min(15, len(opportunities) * 3)
    score += min(8, sum(1 for page in pages if page.word_count > 40) * 4)
    return min(100, score)


def confidence_score(pages: list[PageSnapshot], industry_score: int) -> float:
    base = 0.25 + min(0.4, industry_score * 0.08)
    page_bonus = min(0.25, len(pages) * 0.05)
    signal_bonus = min(0.1, sum(1 for page in pages if page.ctas or page.form_count) * 0.05)
    return round(min(1.0, base + page_bonus + signal_bonus), 2)


def analyze_site(root_url: str, pages: list[PageSnapshot]) -> SiteBrief:
    if not pages:
        return SiteBrief(root_url=root_url, summary="No pages analyzed.")

    site_name = _infer_site_name(root_url, pages)
    text = " ".join(_flatten(page) for page in pages).lower()
    industry, industry_score = _best_industry(pages)
    audience = _audience(industry, text)
    pains = _pains(text)
    opportunities = _opportunities(pages, industry, pains)
    score = score_site(pages, industry_score, pains, opportunities)
    confidence = confidence_score(pages, industry_score)
    focus = "demo" if any("demo" in cta.lower() for page in pages for cta in page.ctas) else ("manual" if any("manual" in pain.lower() for pain in pains) else "")
    outreach_angle = _outreach_angle(site_name, industry, pains, opportunities, focus=focus)
    summary = _summary(site_name, industry, pages, score)
    recommended_next_steps = _recommended_steps(pages)
    return SiteBrief(
        root_url=root_url,
        site_name=site_name,
        company_type=industry,
        audience=audience,
        pains=pains,
        opportunities=opportunities,
        outreach_angle=outreach_angle,
        priority_score=score,
        confidence=confidence,
        summary=summary,
        recommended_next_steps=recommended_next_steps,
        pages=pages,
    )
