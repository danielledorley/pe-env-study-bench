#!/usr/bin/env python3
"""Validate the live data/problems.json file used by the Study Bench app.

This is a structural consistency check. It deliberately does not claim to
independently solve every engineering problem; quantitative calculations
require topic-specific, independently reviewed reference calculations.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROBLEMS_PATH = ROOT / "data" / "problems.json"
if not PROBLEMS_PATH.exists():
    PROBLEMS_PATH = ROOT / "problems.json"

problems = json.loads(PROBLEMS_PATH.read_text(encoding="utf-8"))
errors = []
ids = set()

for p in problems:
    pid = p.get("id", "<missing-id>")
    if pid in ids:
        errors.append(f"{pid}: duplicate ID")
    ids.add(pid)

    for field in ("topic", "difficulty", "question", "choices", "answerIndex", "explanation"):
        if field not in p:
            errors.append(f"{pid}: missing required field {field}")

    choices = p.get("choices", [])
    idx = p.get("answerIndex")
    if not isinstance(choices, list) or len(choices) < 2:
        errors.append(f"{pid}: choices must contain at least two options")
    elif not isinstance(idx, int) or not 0 <= idx < len(choices):
        errors.append(f"{pid}: answerIndex is outside the choices array")
    elif len(set(choices)) != len(choices):
        errors.append(f"{pid}: duplicate answer choices")

    # Catch known authoring artifacts that are not valid instructional content.
    combined = " ".join(
        [p.get("question", ""), p.get("explanation", ""),
         p.get("concept", ""), p.get("shortcut", ""), p.get("gotcha", "")] +
        [s.get("detail", "") for s in p.get("steps", [])]
    )
    if "The key relationship here is" in combined:
        errors.append(f"{pid}: contains leftover walkthrough template text")
    if re.search(r"\\bWait:", combined, re.I):
        errors.append(f"{pid}: contains an unresolved self-correction ('Wait:')")

    # If the explanation explicitly says approximately/approx. <number>, flag
    # when that value is absent from the selected answer text. Human review
    # remains necessary for units, ranges, and multi-value answers.
    if choices and isinstance(idx, int) and 0 <= idx < len(choices):
        selected = choices[idx]
        exp = p.get("explanation", "")
        m = re.search(r"(?:approximately|approx\\.?|about)\\s*\\$?([0-9][0-9,]*(?:\\.[0-9]+)?)", exp, re.I)
        if m:
            stated = m.group(1).replace(",", "")
            if stated not in selected.replace(",", ""):
                errors.append(
                    f"{pid}: explanation's approximate value {stated} "
                    f"does not appear in selected choice {selected!r}"
                )

print(f"Live problem bank: {len(problems)} problems; {len(ids)} unique IDs.")
if errors:
    print(f"Found {len(errors)} validation issue(s):")
    for error in errors:
        print(" - " + error)
    raise SystemExit(1)
print("Structural checks passed. Numerical correctness still requires independent engineering review.")
