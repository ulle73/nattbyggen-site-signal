from __future__ import annotations

from pathlib import Path
import csv
import json
from typing import Any

from pydantic import BaseModel, Field


class PageSnapshot(BaseModel):
    url: str
    final_url: str = ""
    status_code: int | None = None
    title: str = ""
    meta_description: str = ""
    h1: list[str] = Field(default_factory=list)
    h2: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    ctas: list[str] = Field(default_factory=list)
    form_count: int = 0
    word_count: int = 0
    page_type: str = "unknown"
    page_score: int = 0
    page_notes: list[str] = Field(default_factory=list)


class SiteBrief(BaseModel):
    root_url: str
    site_name: str = ""
    company_type: str = "Unknown"
    audience: str = "Unknown"
    pains: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    outreach_angle: str = ""
    priority_score: int = 0
    confidence: float = 0.0
    summary: str = ""
    recommended_next_steps: list[str] = Field(default_factory=list)
    pages: list[PageSnapshot] = Field(default_factory=list)

    @property
    def grade(self) -> str:
        if self.priority_score >= 85:
            return "A"
        if self.priority_score >= 70:
            return "B"
        if self.priority_score >= 50:
            return "C"
        return "D"

    def to_row(self) -> dict[str, Any]:
        return {
            "root_url": self.root_url,
            "site_name": self.site_name,
            "company_type": self.company_type,
            "audience": self.audience,
            "priority_score": self.priority_score,
            "grade": self.grade,
            "confidence": round(self.confidence, 2),
            "pains": "; ".join(self.pains),
            "opportunities": "; ".join(self.opportunities),
            "outreach_angle": self.outreach_angle,
            "summary": self.summary,
            "recommended_next_steps": " | ".join(self.recommended_next_steps),
            "pages_analyzed": len(self.pages),
        }


def save_site_briefs_json(briefs: list[SiteBrief], path: str | Path) -> None:
    path = Path(path)
    path.write_text(
        json.dumps([b.model_dump() for b in briefs], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def save_site_briefs_csv(briefs: list[SiteBrief], path: str | Path) -> None:
    path = Path(path)
    rows = [brief.to_row() for brief in briefs]
    if not rows:
        path.write_text("", encoding="utf-8")
        return

    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
