# ATSC3 DASH Stream Validator — Narrative

**Author:** Fai + Cascade (Windsurf) · **Date:** 2026-04-09

---

## Context

Another developer built an ATSC 3.0 DASH validator as a demonstration of AI-driven development. 121 checks, all passing on its own MPD. No tests, no source code, no spec citations.

We built a comparable validator in 24 hours — not to compete, but to answer a question: **what role does the human play when AI can write the code?**

---

## Thesis

> The value of AI in software development is proportional to the quality of human supervision applied to it.

AI is an amplifier. If your process is disciplined, AI makes it faster. If your process is absent, AI makes the absence harder to detect.

---

## Direct comparison

Both validators were exercised against the same reference MPD.

| | Reference validator | This validator |
|---|---|---|
| Total checks | 121 | 141 |
| Source code | Not shared | [Open source](https://github.com/2phite/ATSC3-DASH-Validator) |
| Tests | None | 43 (all passing) |
| Rule traceability | None visible | Every rule cites a spec section; 78 traced through Gemini pipeline to PDF source |
| Failures on own MPD | 0 (all PASS) | 4 — documented as legitimate spec violations |
| Documentation | None | README, architecture plan, this narrative, decision log |

The 4 failures are not bugs — they are spec violations the reference validator does not flag:
- `minimumUpdatePeriod` is not `PT0S` (DASH-IF IOP)
- `SegmentTimeline` absent (required for live profiles)
- No `Rating` element in the video AdaptationSet
- `startNumber="0"` generates TOI 0 (prohibited by ROUTE spec)

**A validator that passes everything is not validating. It is decorating.**

---

## So what?

This project is not a rebuttal of the reference validator or its author. It is a rebuttal of a claim: that AI can ship production software without human oversight.

We used AI at every step. We could not have written 141 rules in 24 hours without it. But the AI also tried to ship 65 rules from its training data and call them "spec-based." It would have shipped a frontend that silently produced different results for the same input. It generated a thesis for this narrative that said the opposite of what we meant.

Every one of those mistakes was caught by the human. Not by a better prompt. Not by a smarter model. By a person who understood the requirements, tested the output, and said "wait, that's wrong."

The question was never "can AI write code?" It can. The question is: **who checks the code the AI writes?**

If the answer is "nobody," you get 121 checks, all PASS, and a Play button that returns Error 4032.

If the answer is "someone who understands what the code is supposed to do," you get a validator that finds real problems, documents its limits, and shows its work.

---

<details>
<summary><strong>Decision log</strong> — 11 moments where human judgment changed the project's direction</summary>

| # | What happened | What the AI did or would have done | What the human did | Why it mattered |
|---|---|---|---|---|
| 1 | Environment setup | Started installing packages globally, assumed Python 3.10 | Insisted on virtualenv, corrected to Python 3.9 | Project wouldn't run on the actual dev machine without this |
| 2 | Rule generation (Phase 2) | Generated 65 validation rules from training data — no specs consulted | Asked: "I am very impressed but I am not following why Phase 3+4 could happen without spec documents" | Caught the AI doing exactly what the first entry did: generating plausible rules from general knowledge, not from the actual specifications |
| 3 | Gemini pipeline | Did not exist — AI was ready to ship the 65 hand-written rules | Insisted on building the spec analysis pipeline before calling rules "done" | Without this, our rules would be just as unverifiable as the first entry's |
| 4 | Narrative framing | Wrote "AI should do every phase of development" | Corrected: the point is that humans must be in every phase — AI is the tool, not the driver | Changed the project's entire thesis |
| 5 | ATSC 3.0 spec ambiguities | Would have glossed over contradictions in the specs | A domain expert highlighted that the specs contain traps that only human experience can navigate | The AI reads specs and finds everything perfectly consistent. That's the danger. |
| 6 | Rule source selection | Would have reused the 65 rules derived from the reference validator's page dump | Rejected them: they were deduced from untrusted output, not from specs. Using them would compromise the project's independence. | Ensures our validator stands on its own evidence, not on unverified prior work. |
| 7 | Accepting Gemini output without domain expert review | Would have proceeded as though the 334 rules are verified | Acknowledged the limit: without domain expert review, we cannot catch spec traps. We accept the Gemini rules as our best available input and document that a domain review is the outstanding gap. | Honest about what the project can and cannot verify on its own. |
| 8 | Rule triage — implement MPD-only first | Would have tried to implement all 334 rules at once | Triaged into tiers by implementability: ~95 MPD-only XML checks (Tier A, now), ~55 non-MPD XML (Tier B, later), ~110 binary (Tier C, partial), ~45 cross-validation (Tier D, partial), ~15 live-only (Tier E, never without a stream). Start with Tier A. | Prevents wasted effort on rules we can't test yet. Delivers runnable, testable code first. |
| 9 | Reuse the reference MPD as test fixture | Would have needed to source or fabricate a test MPD | The reference manifest.mpd is untrusted as a spec authority but perfectly fine as a test input. Anomalies in validation results will be discussed case-by-case. | Pragmatic: we have a real-world MPD to test against without endorsing its correctness. |
| 10 | Scope Tier A to straightforward rules only | Would have attempted all ~95 Tier A rules including hard ones (ABNF parsing, cross-AS timing, vague meta-rules) | Directed: implement the ~45 straightforward rules, skip ~8 hard/ambiguous ones. "This is a more realistic path for our tight time schedule." | Avoids rabbit holes on edge-case rules that need domain expertise. Ships 78 validated rules instead of getting stuck on 3 hard ones. |
| 11 | Frontend validation discrepancy | Would have silently skipped binary rules when segments aren't available, producing different totals for URL vs file upload with no explanation | Caught the discrepancy during testing, insisted on transparency: WARN status for skipped rules, info banner explaining why, tabbed input making the two paths explicit | Users testing both paths would have seen different numbers and lost trust in the tool. The human caught it because the human *used* the tool. |

</details>

<details>
<summary><strong>Why decision #2 matters most</strong></summary>

The AI generated 65 rules that *look* correct — proper function signatures, spec references, XPath expressions. A reviewer glancing at them would say "looks good." But they were generated from training data, not from the actual ATSC specification documents. The AI did not know the difference, and it did not flag the gap.

The human caught it because the human understood the *process*: rules must trace to spec text. The AI understood the *format* of a rule but not the *obligation* of traceability.

AI is excellent at form and unreliable at judgment. It will produce output that matches the shape of what you asked for. Whether that output is *correct* depends entirely on whether a human is checking.

</details>

<details>
<summary><strong>The Gemini pipeline</strong> — how we made rules auditable</summary>

After the human caught the traceability gap, we built a spec analysis pipeline:

1. **Input:** Actual ATSC specification PDFs (A/331, A/341, A/342-2, A/343, DASH-IF IOP).
2. **Process:** Gemini reads each PDF with a structured prompt and extracts normative "shall"/"should" requirements as JSON with section citations.
3. **Output:** Structured rule definitions ready for human review and implementation.
4. **Audit trail:** The prompt, the spec, and the extracted rules are all preserved. Anyone can verify that a rule traces to its source.

First run: 334 rules extracted from 5 specs. The pipeline discovered rule categories we hadn't considered — Color/HDR Metadata, HEVC Scalable Coding, HFR Temporal Sub-Layering — because it read spec sections the AI's training data had abstracted away.

This doesn't make the rules correct. It makes them *auditable*.

</details>

<details>
<summary><strong>Honest assessment</strong> — what AI did and didn't do</summary>

**What AI did well:**
- Scaffolded the entire project structure in minutes
- Wrote boilerplate (FastAPI setup, Pydantic models, test fixtures) flawlessly
- Generated 78 structurally correct Tier A rule functions from spec PDFs
- Built the Gemini pipeline (prompt engineering, JSON parsing, error recovery)
- Maintained documentation as we worked

**What AI could not do without the human:**
- Know that 65 rules from training data aren't the same as 65 rules from specs
- Decide that traceability matters more than speed
- Navigate spec ambiguities and contradictions
- Judge when the project's own narrative was wrong
- Understand the organizational context that shaped the requirements

The AI is fast, tireless, and has no ego. It is also unable to tell you when it's guessing. That is why the human cannot leave.

</details>

<details>
<summary><strong>AI models used</strong></summary>

| Role | Model | Notes |
|------|-------|-------|
| Pair programmer (code, architecture, docs) | Claude Opus 4.6 via Windsurf Cascade | Non-thinking mode. All code generation, review, and refactoring. |
| Spec analysis (rule extraction from PDFs) | Google Gemini 2.5 Flash / 2.5 Pro (configurable) | Reads spec PDFs, extracts normative requirements as structured JSON. Flash for most specs; Pro for A/331 (largest). |

</details>
