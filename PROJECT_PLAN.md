# ATSC3 DASH Stream Validator — Project Plan

**Author:** Fai + Cascade (Windsurf)
**Created:** 2026-04-09
**Goal:** Build an ATSC 3.0 DASH stream validator within 24 hours, matching the scope of Yossi's entry, to prove that "shipping fast" is the easy part.

---

## 1. Strategic Context

- Yossi submitted a "vibe-coded" ATSC3 DASH validator for Ben's challenge (which was actually for a *streaming server* — scope mismatch).
- Their entry: 121 checks, all PASS on their own MPD, no source code shared, no tests, no docs, playback broken (Shaka Error 4032).
- Our goal: replicate equivalent scope in 24 hours, then use the result to argue that implementation without analysis, testing, and documentation is not "done."
- We are **not** building a streaming server. We're deliberately matching their validator scope to make the comparison direct.

---

## 2. Technical Decisions

### Stack
| Component | Choice | Rationale |
|---|---|---|
| Language | Python 3.9+ | SRS says 3.10+, but dev machine has 3.9.13; code is compatible |
| Web framework | FastAPI | Built-in OpenAPI docs (free documentation), async-ready |
| XML parsing | `lxml` | XPath support, namespace handling, fast |
| Data models | Pydantic v2 | Enforces report structure, serializes to JSON |
| Binary parsing | `construct` | For ISO BMFF init segment box parsing (hvcC, ftyp, moov, etc.) |
| HTTP client | `httpx` | Async segment fetching, timeout control |
| Testing | `pytest` | Standard, fast |
| Frontend | Jinja2 templates (or minimal React if time) | Keep it simple, server-rendered |
| Spec analysis | Google Gemini 2.5 Flash via `google-genai` | Offline rule extraction from spec PDFs; model swappable via `.env` |
| Config | `python-dotenv` | Load API keys from `.env` (gitignored) |

### No Runtime LLM
All validation rules are written during development (AI-assisted via Cascade/Gemini, then reviewed and committed). Zero LLM calls at runtime. Same input MPD → same output report, always.

### Rule Authoring Process
1. Read spec sections (from PDFs or markdown conversions)
2. Have Cascade/Gemini generate rule functions from spec text
3. Review, fix, and commit each rule as a Python function in `rules/`
4. Each rule is independently testable

---

## 3. Directory Structure

```text
ATSC3-DASH-Validator/
├── atsc3_validator/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app, endpoints
│   ├── models.py                # Pydantic models: ValidationRule, ValidationCategory, ValidatorReport
│   ├── parser.py                # MPD XML parser (lxml, DASH namespace handling)
│   ├── segment.py               # ISO BMFF init segment fetcher + binary parser
│   ├── engine.py                # Rule registry, rule execution loop, report compilation
│   ├── rules/
│   │   ├── __init__.py
│   │   ├── base.py              # @register_rule decorator, Rule base class
│   │   ├── mpd_structure.py     # ISO 23009-1 checks (e.g., DASH-MPD-001)
│   │   ├── xsd_schema.py        # XSD structural/type validation
│   │   ├── atsc_profile.py      # DASH-IF IOP for ATSC3 checks (e.g., ATSC-3.1, ATSC-4.2.1a)
│   │   ├── hevc.py              # A/341 HEVC checks (binary)
│   │   ├── segment_structure.py # Init + media segment box checks (binary)
│   │   ├── timing.py            # tfdt continuity checks (binary)
│   │   ├── codec.py             # Codec string + hvcC checks (mixed)
│   │   └── cross_validation.py  # MPD vs init segment consistency (mixed)
│   ├── templates/
│   │   └── report.html          # Jinja2 report template
│   └── static/                  # CSS/JS for the report page
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Shared fixtures (parsed MPD, mock segments)
│   ├── test_engine.py           # Engine integration tests
│   ├── test_parser.py           # XML parser unit tests
│   ├── test_rules_mpd.py        # MPD structure rule tests
│   ├── test_rules_atsc.py       # ATSC profile rule tests
│   └── data/
│       ├── manifest.mpd         # Known-good MPD (from Yossi's server)
│       └── manifest_bad.mpd     # Intentionally broken MPD for failure testing
├── pyproject.toml               # Dependencies, project metadata
├── PROJECT_PLAN.md              # This file
├── README.md                    # Project overview, setup, usage
└── .gitignore
```

---

## 4. Data Models

```python
from pydantic import BaseModel
from typing import Optional
from enum import Enum

class RuleStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    ERROR = "ERROR"  # rule itself crashed

class ValidationResult(BaseModel):
    id: str                          # e.g. "DASH-MPD-001"
    name: str                        # e.g. "Well-formed XML"
    status: RuleStatus
    value: Optional[str] = None      # e.g. "dynamic", "PT2S"
    reference: str                   # spec citation
    detail: Optional[str] = None     # extra info on failure

class ValidationCategory(BaseModel):
    category: str                    # e.g. "MPD Structure"
    results: list[ValidationResult]

class ValidatorReport(BaseModel):
    url: Optional[str] = None
    total: int
    passed: int
    failed: int
    warnings: int
    errors: int
    categories: list[ValidationCategory]
```

Note the `ERROR` status and `detail` field. If a rule function crashes (bad XPath, network timeout, malformed binary), it reports ERROR instead of silently passing. This is critical for honesty — we don't hide broken checks.

---

## 5. Rule Registry Design

```python
# rules/base.py — conceptual sketch

from typing import Callable
from atsc3_validator.models import ValidationResult

_registry: list[dict] = []

def register_rule(id: str, name: str, category: str, reference: str):
    """Decorator to register a validation rule function."""
    def decorator(func: Callable[..., ValidationResult]):
        _registry.append({
            "id": id,
            "name": name,
            "category": category,
            "reference": reference,
            "func": func,
        })
        return func
    return decorator

def get_all_rules() -> list[dict]:
    return list(_registry)
```

Each rule function signature:
```python
@register_rule(
    id="DASH-MPD-003",
    name="@type attribute present",
    category="MPD Structure",
    reference="ISO 23009-1: @type shall be static or dynamic"
)
def check_mpd_type(mpd_xml, segments=None, init_data=None) -> ValidationResult:
    ...
```

- `mpd_xml`: parsed lxml `ElementTree` (always provided)
- `segments`: optional dict of fetched segment binary data (for segment/timing/cross-val rules)
- `init_data`: optional parsed init segment box structure (for HEVC/codec rules)

Rules that don't need segments simply ignore those params. The engine passes everything; each rule takes what it needs.

---

## 6. Rule Inventory (Target: ~120 checks)

Mapped from Yossi's page dump. This is our feature parity target.

### 6.1 MPD Structure (10 rules) — XML only
| ID | Check | Complexity |
|---|---|---|
| DASH-MPD-001 | Well-formed XML | Trivial (lxml parse succeeds) |
| DASH-MPD-002 | DASH namespace present | XPath |
| DASH-MPD-003 | @type is static or dynamic | XPath + enum check |
| DASH-MPD-004 | @profiles present | XPath |
| DASH-MPD-005 | @minBufferTime present | XPath |
| DASH-MPD-009 | SegmentTemplate present | XPath |
| DASH-MPD-012 | @availabilityStartTime present (if dynamic) | XPath + conditional |
| DASH-MPD-014 | UTCTiming element present | XPath |
| DASH-MPD-018 | @codecs attribute present | XPath |
| DASH-MPD-019 | @startWithSAP valid | XPath + value check |

### 6.2 XSD Schema (8 rules) — XML only
| ID | Check | Complexity |
|---|---|---|
| XSD-MPD-001 | @profiles present (required attr) | XPath |
| XSD-MPD-002 | @minBufferTime valid xs:duration | Regex/parse |
| XSD-MPD-003 | @type valid enum | Enum check |
| XSD-R1.0 | Dynamic MPD has @availabilityStartTime | Conditional |
| XSD-MPD-004 | At least one Period | XPath count |
| XSD-DUR (x2) | @timeShiftBufferDepth, @maxSegmentDuration valid duration | Regex/parse |
| XSD-VALID | Overall structural pass | Aggregate |

### 6.3 ATSC3 Profile (12 rules) — XML only
All XPath-based checks against the MPD. Straightforward.

### 6.4 ATSC3 HEVC (10 rules) — Binary parsing required
Requires fetching init.mp4, parsing ISO BMFF boxes, extracting hvcC record. This is the hardest category.

### 6.5 Segment Structure (10 rules) — Binary + HTTP
Fetch init + media segments, check for ftyp/moov/moof/tfdt boxes, report sizes. Needs HTTP client + binary parser.

### 6.6 Timing (3 rules) — Binary
Parse tfdt from consecutive media segments, check continuity and monotonicity.

### 6.7 Codec (6 rules) — Mixed (XML + binary)
Codec string from MPD (XML) + hvcC box inspection (binary).

### 6.8 Cross-Validation (6 rules) — Mixed
Compare init segment data (tkhd resolution, mdhd timescale) against MPD-declared values.

### Priority tiers
- **P0 (must-have):** MPD Structure, XSD Schema, ATSC3 Profile — ~30 rules, pure XML, fast to implement
- **P1 (should-have):** Codec (XML parts), Cross-Validation (where we can fake it from MPD alone) — ~8 rules
- **P2 (stretch):** HEVC, Segment Structure, Timing, Codec (binary parts), Cross-Validation (binary parts) — ~27 rules, all require binary parsing infrastructure

Even with only P0, we'd have ~30 deterministic, testable checks. With P0+P1 we'd have ~38. The binary parsing subsystem (P2) unlocks the remaining ~27.

---

## 7. Sprint Schedule

Clock starts when we begin coding. Assumes Fai is actively collaborating, handling terminal commands, and reviewing output.

### Phase 1 — Scaffold ✅
- [x] `pyproject.toml` with all dependencies
- [x] `models.py` — Pydantic models
- [x] `parser.py` — lxml MPD parser with DASH namespace map
- [x] `engine.py` — rule registry loader, execution loop, report builder
- [x] `rules/base.py` — `@register_rule` decorator
- [x] `main.py` — FastAPI app with `/validate` endpoint
- [x] Verify: app starts, accepts an MPD URL, returns empty report

### Phase 2 — P0 Rules: XML Checks ✅
- [x] `rules/mpd_structure.py` — 10 rules
- [x] `rules/xsd_schema.py` — 8 rules
- [x] `rules/atsc_profile.py` — 12 rules
- [x] Test against `manifest.mpd` (all PASS)
- [x] Create `manifest_bad.mpd` — mutated MPD that FAILs specific rules
- [x] Test against bad MPD (failures caught)

### Phase 3 — Binary Parsing Infrastructure ✅
- [x] `segment.py` — HTTP fetcher for init + media segments
- [x] ISO BMFF box parser: ftyp, moov, trak, mdia, minf, stbl, stsd, hvcC, tkhd, mdhd, hdlr, tfdt, elst
- [ ] Unit tests for box parsing against fetched init.mp4

### Phase 3.5 — Gemini Spec Analysis Pipeline ✅
- [x] `scripts/analyze_specs.py` — reads spec PDFs, sends to Gemini, outputs structured JSON
- [x] `scripts/prompts/system.md` — system prompt for rule extraction
- [x] `scripts/prompts/examples.json` — 7 example rules as few-shot template
- [x] `scripts/test_gemini.py` — API smoke test
- [x] `.env.example` — template for API key configuration
- [x] DASH-IF IOP analysis: 145 rules extracted (Flash)
- [x] Batch analysis of all 5 specs: **334 rules** (A/331+A/341 via Pro, rest via Flash)
- [ ] Human review of generated rules vs current hand-written rules

### Phase 3.6 — Gemini Rule Triage & Tier A Implementation ✅
- [x] Triage 334 rules into tiers by implementability (A–E)
- [x] Reject 65 hand-written rules (derived from untrusted source)
- [x] Accept Yossi's MPD as test fixture only
- [x] Implement Tier A MPD-only rules — 33 rules in `gemini_mpd.py` (batch 1–4)
- [x] Run tests against `tests/data/manifest.mpd` — 97 total, 0 errors
- [x] Review test output: 2 known fixture failures documented, 2 rule bugs fixed
- [x] Implement remaining Tier A rules — 45 rules in batches 5–15
- [x] Tests pass: 4 known fixture failures (all legitimate spec violations)
- [x] Rule index created at `.windsurf/rule_index.md` — all 334 rules classified

### Phase 4 — P1+P2 Rules: Binary Checks ✅ (scaffold, to be replaced)
- [x] `rules/hevc.py` — 10 rules (hvcC inspection) — scaffold from training data
- [x] `rules/segment_structure.py` — 10 rules (box presence, sizes) — scaffold
- [x] `rules/timing.py` — 3 rules (tfdt from media segments) — scaffold
- [x] `rules/codec.py` — 6 rules — scaffold
- [x] `rules/cross_validation.py` — 6 rules — scaffold
- [ ] Replace/verify scaffold rules with Gemini Tier C/D rules
- [ ] Integration test: full rule run against live MPD

### Phase 5 — Frontend + Polish ✅
- [x] `templates/report.html` — styled report page matching the page dump format
- [x] Category sections with collapsible tables (auto-collapse all-pass categories)
- [x] PASS/FAIL/WARN color coding with category-level counts
- [x] Summary bar (TOTAL | PASS | FAIL | WARN | ERROR)
- [x] Tabbed input: URL (pre-filled example) and file upload with separate hints
- [x] Info banner when binary checks skipped (file upload path)
- [x] Detail rows for failures/warnings
- [x] Loading spinner during validation
- [x] All routes on `/` — no URL confusion

### Phase 6 — Testing & Documentation ✅
- [x] `tests/test_parser.py` — 12 unit tests for MPDParser (xpath, attr, base_url, construction)
- [x] `tests/test_rules_gemini.py` — 14 tests: rule count regression + spot-checks of key Gemini rules
- [x] `tests/test_integration.py` — 9 integration tests: good MPD pass-through, bad MPD expected failures
- [x] `tests/test_engine.py` — 2 smoke tests (pre-existing)
- [x] `tests/test_rules_mpd.py` — 3 bad-MPD rule tests (pre-existing)
- [x] **43 tests total, all passing**
- [x] `README.md` — setup instructions, usage, architecture overview
- [x] Final review: run against Yossi's live MPD (same URL!) — 141 rules, results match expectations
- [x] Bug found and fixed: `BASEURL-RELATIVE-001` wasn't catching `://` absolute URLs
- [ ] Git commit history should be clean and incremental

---

## 8. Risk Register

| Risk | Impact | Mitigation |
|---|---|---|
| ISO BMFF parsing is harder than expected | P2 rules delayed or incomplete | Use `construct` library; if it fails, try `pymp4`; worst case, skip binary checks and ship ~38 XML rules |
| Yossi's server goes offline | Can't fetch segments for binary checks, can't do live comparison | We have `manifest.mpd` saved locally; mock segment data from current responses |
| lxml XPath edge cases with namespaces | Rules silently return wrong results | Write parser unit tests first; use explicit namespace maps everywhere |
| 24-hour time pressure leads to sloppy code | Undermines our thesis about quality | Stick to the phase plan; cut P2 before cutting tests; every rule gets at least one test |
| FastAPI/Pydantic version conflicts | Wasted setup time | Pin versions in `pyproject.toml` from the start |

---

## 9. Definition of "Done" (for our purposes)

**Minimum viable submission:**
- [x] FastAPI app runs, accepts an MPD URL, returns a structured validation report
- [x] At least 30 rules implemented (P0: MPD Structure + XSD + ATSC Profile)
- [ ] Report is visually comparable to Yossi's page dump
- [x] At least one test proves the validator catches a known failure
- [x] README with setup instructions
- [ ] Committed to GitHub

**Full target:**
- [x] ~142 rules across all categories (64 scaffold + 78 Gemini Tier A)
- [x] Binary segment parsing working
- [ ] Comprehensive test suite
- [ ] Clean UI with category-based report
- [x] Gemini spec analysis pipeline with traceable rule extraction
- [ ] Documentation includes architecture notes and rule authoring guide
