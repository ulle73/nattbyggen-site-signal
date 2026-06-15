from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .analyze import analyze_site
from .extract import extract_page_snapshot
from .fetch import crawl_site, fetch_html
from .models import SiteBrief, save_site_briefs_csv, save_site_briefs_json

app = typer.Typer(
    name="site-signal",
    help="Website intelligence briefs for B2B outreach and conversion research",
    no_args_is_help=True,
)
console = Console()


def _render_table(briefs: list[SiteBrief]) -> None:
    table = Table(title="Site Signal — Briefs")
    table.add_column("#", width=4)
    table.add_column("Site", style="bold")
    table.add_column("Type")
    table.add_column("Score", justify="right")
    table.add_column("Grade")
    table.add_column("Confidence", justify="right")
    table.add_column("Angle")

    for index, brief in enumerate(briefs, start=1):
        table.add_row(
            str(index),
            brief.site_name or brief.root_url,
            brief.company_type,
            str(brief.priority_score),
            brief.grade,
            f"{brief.confidence:.2f}",
            brief.outreach_angle,
        )
    console.print(table)


def _print_brief(brief: SiteBrief) -> None:
    console.print(f"[bold green]✓[/bold green] {brief.summary}")
    if brief.pains:
        console.print(f"[bold]Pain points:[/bold] {', '.join(brief.pains)}")
    if brief.opportunities:
        console.print(f"[bold]Opportunities:[/bold] {', '.join(brief.opportunities)}")
    console.print(f"[bold]Outreach angle:[/bold] {brief.outreach_angle}")
    console.print(f"[bold]Next steps:[/bold] {', '.join(brief.recommended_next_steps)}")
    console.print()
    for page in brief.pages:
        console.print(
            f"[cyan]{page.page_type}[/cyan] {page.final_url or page.url} | "
            f"title={page.title or '—'} | ctas={len(page.ctas)} | forms={page.form_count} | words={page.word_count}"
        )


@app.command()
def analyze(
    urls: list[str] = typer.Argument(..., help="One or more site URLs to analyze"),
    output: str = typer.Option("", "--output", "-o", help="Write CSV or JSON output"),
    format: str = typer.Option("table", "--format", "-f", help="table, json or csv"),
    max_pages: int = typer.Option(4, "--max-pages", help="Max pages to crawl per site"),
    no_crawl: bool = typer.Option(False, "--no-crawl", help="Only inspect the provided URL"),
) -> None:
    briefs: list[SiteBrief] = []
    for url in urls:
        pages = crawl_site(url, max_pages=1 if no_crawl else max_pages)
        briefs.append(analyze_site(url, pages))

    if output:
        if output.endswith(".json") or format == "json":
            save_site_briefs_json(briefs, output or "site-signal.json")
        else:
            save_site_briefs_csv(briefs, output or "site-signal.csv")
        console.print(f"[green]Saved output to {output or ('site-signal.json' if format == 'json' else 'site-signal.csv')}[/green]")

    if format == "json":
        console.print_json(data=[brief.model_dump() for brief in briefs])
    elif format == "csv":
        for brief in briefs:
            console.print(brief.to_row())
    else:
        _render_table(briefs)
        for brief in briefs:
            _print_brief(brief)


@app.command()
def demo() -> None:
    """Run the analyzer against bundled demo HTML snippets."""
    demo_dir = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
    briefs: list[SiteBrief] = []
    for fixture, root_url in [
        ("b2b_saas.html", "https://flowpilot.example"),
        ("ecommerce.html", "https://nordiccart.example"),
    ]:
        html = (demo_dir / fixture).read_text(encoding="utf-8")
        page = extract_page_snapshot(root_url, html)
        briefs.append(analyze_site(root_url, [page]))
    _render_table(briefs)
    for brief in briefs:
        _print_brief(brief)


@app.command()
def inspect(
    url: str = typer.Argument(..., help="Analyze a single URL without crawling"),
) -> None:
    """Fetch one page and print its extracted signals."""
    result = fetch_html(url)
    page = extract_page_snapshot(url, result.html, final_url=result.final_url, status_code=result.status_code)
    console.print_json(data=page.model_dump())


if __name__ == "__main__":
    app()
