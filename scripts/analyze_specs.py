"""
Gemini Spec Analysis Pipeline
==============================
Reads ATSC spec PDFs from docs/specs/, sends each to Gemini with a
structured prompt, and collects extracted validation rules into
a single JSON output file for human review.

Usage:
    python scripts/analyze_specs.py [--spec FILENAME] [--out OUTPUT_DIR]

If --spec is omitted, all PDFs in docs/specs/ are processed.
Results are saved to scripts/output/ by default.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

# ── Paths ────────────────────────────────────────────────────────────
REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

SPECS_DIR = Path(os.getenv("SPECS_DIR", "docs/specs"))
if not SPECS_DIR.is_absolute():
    SPECS_DIR = REPO_ROOT / SPECS_DIR

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
SYSTEM_PROMPT = (PROMPTS_DIR / "system.md").read_text(encoding="utf-8")
EXAMPLES = (PROMPTS_DIR / "examples.json").read_text(encoding="utf-8")

# ── Config ───────────────────────────────────────────────────────────
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not API_KEY:
    print("ERROR: GEMINI_API_KEY not set in .env")
    sys.exit(1)


def _salvage_truncated_json(text: str) -> list:
    """Try to recover complete rule objects from truncated JSON array.

    Strategy: find the last complete '}, {' or '}]' boundary and parse
    everything up to that point as a valid JSON array.
    """
    # Find the last complete object boundary
    last_close = text.rfind("}")
    if last_close == -1:
        return []

    # Try progressively shorter substrings ending with }]
    candidate = text[:last_close + 1].rstrip().rstrip(",") + "\n]"
    try:
        rules = json.loads(candidate)
        if isinstance(rules, list):
            return rules
    except json.JSONDecodeError:
        pass

    # More aggressive: find last '},\n' pattern
    last_obj_end = text.rfind("},")
    if last_obj_end == -1:
        return []

    candidate = text[:last_obj_end + 1] + "\n]"
    try:
        rules = json.loads(candidate)
        if isinstance(rules, list):
            return rules
    except json.JSONDecodeError:
        pass

    return []


def build_user_prompt(spec_filename: str) -> str:
    """Build the user-turn prompt that wraps the spec document."""
    return (
        f"I am uploading the specification document: **{spec_filename}**\n\n"
        "Please analyze the ENTIRE document and extract ALL normative "
        "validation requirements that can be checked against an MPD XML "
        "and/or ISO BMFF init/media segments.\n\n"
        "Here are example rules showing the exact JSON format I expect:\n\n"
        f"```json\n{EXAMPLES}\n```\n\n"
        "Return ONLY the JSON array of extracted rules. "
        "No markdown fences, no commentary."
    )


def analyze_spec(spec_path: Path) -> dict:
    """Send one spec PDF to Gemini and return parsed rules."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=API_KEY)

    print(f"\n{'='*60}")
    print(f"Analyzing: {spec_path.name}")
    print(f"Model:     {MODEL}")
    print(f"{'='*60}")

    # Upload PDF
    print("  Uploading PDF...")
    uploaded = client.files.upload(file=spec_path)
    print(f"  Uploaded: {uploaded.name} ({uploaded.size_bytes} bytes)")

    # Wait for file to be processed
    while uploaded.state.name == "PROCESSING":
        print("  Waiting for processing...")
        time.sleep(3)
        uploaded = client.files.get(name=uploaded.name)

    if uploaded.state.name != "ACTIVE":
        print(f"  ERROR: File state is {uploaded.state.name}")
        return {"spec": spec_path.name, "rules": [], "error": str(uploaded.state)}

    user_prompt = build_user_prompt(spec_path.name)

    print("  Sending to Gemini...")
    response = client.models.generate_content(
        model=MODEL,
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part.from_uri(
                        file_uri=uploaded.uri,
                        mime_type="application/pdf",
                    ),
                    types.Part.from_text(text=user_prompt),
                ],
            ),
        ],
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,
            max_output_tokens=65536,
        ),
    )

    raw_text = response.text.strip()
    print(f"  Response length: {len(raw_text)} chars")

    # Parse JSON from response (strip markdown fences if present)
    json_text = raw_text
    if json_text.startswith("```"):
        # Remove opening fence
        first_newline = json_text.index("\n")
        json_text = json_text[first_newline + 1:]
    if json_text.endswith("```"):
        json_text = json_text[:-3]
    json_text = json_text.strip()

    try:
        rules = json.loads(json_text)
        print(f"  Extracted {len(rules)} rules")
    except json.JSONDecodeError as e:
        print(f"  WARN: JSON parse failed: {e}")
        print("  Attempting to salvage truncated output...")
        rules = _salvage_truncated_json(json_text)
        if rules:
            print(f"  Salvaged {len(rules)} rules from truncated response")
        else:
            print("  Could not salvage any rules")
            return {
                "spec": spec_path.name,
                "rules": [],
                "error": str(e),
                "raw_response": raw_text,
            }

    # Clean up uploaded file
    try:
        client.files.delete(name=uploaded.name)
        print("  Cleaned up uploaded file")
    except Exception:
        pass

    return {"spec": spec_path.name, "rules": rules}


def main():
    parser = argparse.ArgumentParser(
        description="Analyze ATSC spec PDFs with Gemini"
    )
    parser.add_argument(
        "--spec",
        help="Specific PDF filename to analyze (default: all in SPECS_DIR)",
    )
    parser.add_argument(
        "--out",
        default="scripts/output",
        help="Output directory (default: scripts/output)",
    )
    parser.add_argument(
        "--merge",
        action="store_true",
        help="Skip analysis; rebuild all_rules.json from existing per-spec JSONs",
    )
    args = parser.parse_args()

    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = REPO_ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Merge mode: rebuild combined output from existing per-spec JSONs
    if args.merge:
        return merge_outputs(out_dir)

    # Collect spec files
    if args.spec:
        spec_files = [SPECS_DIR / args.spec]
        if not spec_files[0].exists():
            print(f"ERROR: {spec_files[0]} not found")
            sys.exit(1)
    else:
        spec_files = sorted(SPECS_DIR.glob("*.pdf"))
        if not spec_files:
            print(f"ERROR: No PDFs found in {SPECS_DIR}")
            sys.exit(1)

    print(f"Found {len(spec_files)} spec file(s) to analyze:")
    for f in spec_files:
        print(f"  - {f.name}")

    # Process each spec
    all_results = []
    all_rules = []

    for spec_path in spec_files:
        result = analyze_spec(spec_path)
        all_results.append(result)
        all_rules.extend(result.get("rules", []))

        # Save per-spec output
        spec_out = out_dir / f"{spec_path.stem}.json"
        with open(spec_out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"  Saved to {spec_out}")

    # Save combined output (only when running all specs, not single --spec)
    combined_path = out_dir / "all_rules.json"
    if not args.spec:
        with open(combined_path, "w", encoding="utf-8") as f:
            json.dump(all_rules, f, indent=2, ensure_ascii=False)
    else:
        print(f"\n  (Single-spec run — run with --merge to rebuild {combined_path.name})")

    # Print summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for r in all_results:
        n = len(r.get("rules", []))
        err = f" (ERROR: {r['error']})" if r.get("error") else ""
        print(f"  {r['spec']}: {n} rules{err}")
    print(f"\n  Total: {len(all_rules)} rules")
    print(f"  Combined output: {combined_path}")

    # Category breakdown
    cats = {}
    for rule in all_rules:
        cat = rule.get("category", "Unknown")
        cats[cat] = cats.get(cat, 0) + 1
    if cats:
        print("\n  By category:")
        for cat, count in sorted(cats.items()):
            print(f"    {cat}: {count}")


def merge_outputs(out_dir: Path):
    """Rebuild all_rules.json from individual per-spec JSON files."""
    spec_jsons = sorted(out_dir.glob("*.json"))
    spec_jsons = [f for f in spec_jsons if f.name != "all_rules.json"]

    if not spec_jsons:
        print(f"ERROR: No per-spec JSON files in {out_dir}")
        sys.exit(1)

    all_rules = []
    print(f"Merging {len(spec_jsons)} per-spec JSON files:")
    for path in spec_jsons:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        rules = data.get("rules", []) if isinstance(data, dict) else data
        print(f"  {path.name}: {len(rules)} rules")
        all_rules.extend(rules)

    combined_path = out_dir / "all_rules.json"
    with open(combined_path, "w", encoding="utf-8") as f:
        json.dump(all_rules, f, indent=2, ensure_ascii=False)

    print(f"\nTotal: {len(all_rules)} rules")
    print(f"Saved to: {combined_path}")

    cats = {}
    for rule in all_rules:
        cat = rule.get("category", "Unknown")
        cats[cat] = cats.get(cat, 0) + 1
    if cats:
        print("\nBy category:")
        for cat, count in sorted(cats.items()):
            print(f"  {cat}: {count}")


if __name__ == "__main__":
    main()
