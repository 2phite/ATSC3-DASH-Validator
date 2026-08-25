# ATSC3 DASH Stream Validator

Validate DASH streams against ATSC 3.0 and DASH-IF IOP specifications.

Built with AI-assisted development (Claude Opus 4.6 + Gemini 2.5 Flash) under
active human supervision. See [DEVELOPMENT_NARRATIVE.md](DEVELOPMENT_NARRATIVE.md) for why that
distinction matters.

---

## Features

- **141 validation rules** across 8 categories: MPD Structure, XSD Schema,
  ATSC3 Profile, HEVC, Segment Structure, Timing, Codec, Cross-Validation
- **78 Gemini Tier A rules** — MPD-only XML checks extracted from spec PDFs,
  implemented in `gemini_mpd.py` with full spec citations
- **Gemini spec analysis pipeline** — feeds actual spec PDFs to Gemini,
  extracts normative requirements as structured JSON with spec citations
- **Binary segment parsing** — fetches and parses ISO BMFF init/media
  segments (hvcC, tkhd, mdhd, hdlr, tfdt)
- **FastAPI web UI** — validate by URL or file upload, HTML report output
- **JSON API** — `POST /api/validate` for programmatic access
- **Deterministic** — no runtime LLM calls; same input always produces
  same output

## Quick Start

```bash
# Clone and set up
git clone https://github.com/2phite/ATSC3-DASH-Validator
cd ATSC3-DASH-Validator
python -m venv .venv
.venv\Scripts\activate    # Windows
# source .venv/bin/activate  # macOS/Linux

# Install
pip install -e ".[dev]"

# Run the validator
uvicorn atsc3_validator.main:app --host 0.0.0.0 --port 8000 --reload

# Open http://127.0.0.1:8000 in your browser
```

## Running Tests

```bash
pytest tests/ -v
```

## Gemini Spec Analysis Pipeline

The pipeline reads ATSC specification PDFs and extracts validation rules
with direct spec citations. This is the project's key differentiator —
every rule is traceable to its source.

```bash
# 1. Copy .env.example to .env, add your Gemini API key
cp .env.example .env

# 2. Place spec PDFs in docs/specs/

# 3. Run analysis (single spec or all)
python scripts/analyze_specs.py --spec "DASH-IF-IOP-for-ATSC3-0-v1.1.pdf"
python scripts/analyze_specs.py  # all specs

# Output: scripts/output/all_rules.json
```

## Project Structure

```
atsc3_validator/
├── main.py              # FastAPI app, /validate endpoints
├── models.py            # Pydantic models (ValidationResult, ValidatorReport)
├── parser.py            # MPD XML parser (lxml, DASH namespace handling)
├── segment.py           # ISO BMFF segment fetcher + binary box parser
├── engine.py            # Rule registry, execution loop, report builder
├── rules/
│   ├── base.py          # @register_rule decorator
│   ├── mpd_structure.py # ISO 23009-1 MPD checks
│   ├── xsd_schema.py    # XSD structural validation
│   ├── atsc_profile.py  # DASH-IF IOP for ATSC3 checks
│   ├── hevc.py          # A/341 HEVC binary checks
│   ├── segment_structure.py  # Init + media segment box checks
│   ├── timing.py        # tfdt continuity checks
│   ├── codec.py         # Codec string + hvcC checks
│   ├── cross_validation.py   # MPD vs init segment consistency
│   └── gemini_mpd.py    # 78 Tier A rules from Gemini spec analysis
├── templates/report.html
└── static/
scripts/
├── analyze_specs.py     # Gemini spec analysis pipeline
├── prompts/             # System prompt + example rules for Gemini
└── output/              # Generated rule JSON (gitignored)
tests/
├── test_engine.py       # Engine integration tests
├── test_rules_mpd.py    # Rule tests (good + bad MPD)
└── data/                # Test fixtures (manifest.mpd, manifest_bad.mpd)
```

## Specifications Referenced

| Spec | Document |
|------|----------|
| A/331 | ATSC 3.0 Signaling, Delivery, Synchronization, and FEC |
| A/341 | Video — HEVC |
| A/342-2 | Audio — AC-4 System |
| A/343 | Captions and Subtitles |
| DASH-IF IOP | DASH-IF Interoperability Points for ATSC 3.0 v1.1 |

## Documentation

- [PROJECT_PLAN.md](PROJECT_PLAN.md) — Architecture, rule inventory, sprint schedule
- [DEVELOPMENT_NARRATIVE.md](DEVELOPMENT_NARRATIVE.md) — Why this project exists and what it proves
