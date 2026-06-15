# Site Signal

**Website intelligence briefs for B2B outreach and conversion research.**

Site Signal crawls a site, extracts the messaging and conversion signals, and turns them into a practical brief you can use for outreach, audits or lead qualification.

## Why this is useful

For Jonas' stack this fits directly into:
- cold outreach
- B2B-data enrichment
- conversion research for e-commerce
- automated account research before a sales call

It is designed to answer:
- What does the site sell?
- Who is it for?
- Where is the buying intent?
- What pain points can I reference in outreach?
- What conversion angle looks strongest?

## Features

- Crawl a homepage plus a few high-intent pages on the same domain
- Extract title, meta description, H1/H2s, CTAs, links and forms
- Classify the site into a practical business type
- Infer likely pain points and outreach opportunities
- Export to table, JSON or CSV
- Demo mode with bundled HTML fixtures

## Install

```bash
cd /c/Users/ryd/repos/nattbyggen/site-signal
uv pip install -e .
```

## Run

### Demo

```bash
uv run site-signal demo
```

### Analyze a site

```bash
uv run site-signal analyze https://example.com --max-pages 4
```

### Save output

```bash
uv run site-signal analyze https://example.com --output site-signal.json --format json
uv run site-signal analyze https://example.com --output site-signal.csv --format csv
```

### Inspect one page only

```bash
uv run site-signal inspect https://example.com
```

## Output

A brief contains:
- company type
- audience
- pains
- opportunities
- priority score
- confidence
- recommended next steps
- page-level snapshots

## Test

```bash
uv run pytest -v
```

## Project structure

```text
site-signal/
├── src/site_signal/
│   ├── analyze.py
│   ├── cli.py
│   ├── extract.py
│   ├── fetch.py
│   └── models.py
├── tests/
│   ├── fixtures/
│   └── test_site_signal.py
├── pyproject.toml
├── .gitignore
└── README.md
```

## Notes

- No secrets are required.
- The crawler only follows same-domain links.
- For JS-heavy sites, use the extracted signals as a first pass and refine with manual review.
