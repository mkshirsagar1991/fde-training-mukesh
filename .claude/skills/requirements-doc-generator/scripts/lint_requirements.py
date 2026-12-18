#!/usr/bin/env python3
"""Lint a BRD + FRD Markdown document produced by requirements-doc-generator.

Checks:
  errors   - required sections missing; duplicate IDs; leftover template placeholders;
             Must FRs without acceptance criteria; BR/FR missing from traceability matrix;
             requirement rows citing an undefined SRC/AS id
  warnings - non-Must FRs without acceptance criteria; references to undefined IDs;
             vague words in requirement rows; no open questions logged

Usage:
    python lint_requirements.py <document.md> [--json]
Exit code 0 when there are no errors, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

REQUIRED_SECTIONS = [
    "Document Control", "Executive Summary", "Business Context", "Business Objectives",
    "Scope", "Stakeholders", "Assumptions", "Business Requirements",
    "Functional Requirements", "User Stories", "Non-Functional Requirements",
    "Data Requirements", "Integrations", "Business Rules", "Risks",
    "Traceability Matrix", "Open Questions", "Glossary",
]
PLACEHOLDERS = ["[Project / Feature Name]", "The system shall …", "Given … When … Then …", "[YYYY-MM-DD]"]
VAGUE = re.compile(r"\b(fast|user-friendly|easy to use|intuitive|flexible|robust|efficient|as needed|etc\.?|and/or)\b", re.I)
ID = r"(?:SRC-\d+|(?:OBJ|AS|BR|FR|NFR|US|RL|RK|OQ)-\d{3})"
ROW_DEF = re.compile(rf"^\|\s*({ID})\s*\|")
US_DEF = re.compile(r"^#{2,4}\s+(US-\d{3})\b")
ANY_REF = re.compile(rf"\b{ID}\b")


def sections(text: str) -> dict[str, str]:
    """Map level-2 heading title -> body."""
    out: dict[str, str] = {}
    parts = re.split(r"^##\s+(?!#)(.+)$", text, flags=re.M)
    for i in range(1, len(parts), 2):
        title = re.sub(r"^\d+[.)]?\s*", "", parts[i].strip())
        out[title] = parts[i + 1]
    return out


def find_section(secs: dict[str, str], name: str) -> str | None:
    for title, body in secs.items():
        if title.lower().startswith(name.lower()):
            return body
    return None


def lint(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    text_nocode = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    errors: list[str] = []
    warnings: list[str] = []
    secs = sections(text)

    for name in REQUIRED_SECTIONS:
        if find_section(secs, name) is None:
            errors.append(f"Missing section: {name}")

    for ph in PLACEHOLDERS:
        if ph in text:
            errors.append(f"Template placeholder left in document: {ph!r}")

    defs: list[str] = []
    rows: dict[str, list[str]] = {}
    in_trace = False
    for line in text_nocode.splitlines():
        if re.match(r"^##\s+(?!#)", line):
            # IDs inside the traceability matrix are references, not definitions.
            in_trace = "traceability" in line.lower()
            continue
        if in_trace:
            continue
        if m := ROW_DEF.match(line):
            defs.append(m.group(1))
            rows.setdefault(m.group(1), [c.strip() for c in line.strip().strip("|").split("|")])
        elif m := US_DEF.match(line):
            defs.append(m.group(1))
    trace = find_section(secs, "Traceability Matrix") or ""
    counts = Counter(defs)
    dups = sorted(i for i, n in counts.items() if n > 1)
    if dups:
        errors.append(f"Duplicate ID definitions: {', '.join(dups)}")
    defined = {i for i, n in counts.items() if n > 0}

    def ids(prefix: str) -> list[str]:
        return sorted(i for i in defined if i.startswith(prefix + "-"))

    brs, frs, nfrs, uss = ids("BR"), ids("FR"), ids("NFR"), ids("US")
    if not frs:
        errors.append("No functional requirements (FR-nnn) defined")

    # Acceptance criteria per FR
    fr_sec = find_section(secs, "Functional Requirements") or ""
    for fr in frs:
        block = re.search(rf"^#{{3,5}}\s+{fr}\b(.*?)(?=^#{{2,5}}\s|\Z)", fr_sec, flags=re.S | re.M)
        has_ac = bool(block and re.search(r"\bGiven\b.*\bWhen\b.*\bThen\b", block.group(1), flags=re.S | re.I))
        if not has_ac:
            priority = " ".join(rows.get(fr, []))
            if re.search(r"\bMust\b", priority):
                errors.append(f"{fr} (Must) has no Given/When/Then acceptance criteria under '#### {fr}'")
            else:
                warnings.append(f"{fr} has no Given/When/Then acceptance criteria")

    # Traceability
    for rid in brs + frs:
        if not re.search(rf"\b{rid}\b", trace):
            errors.append(f"{rid} is not in the Traceability Matrix")

    # Source citations on requirement rows
    for rid in brs + frs + nfrs:
        cited = set(re.findall(r"\b(?:SRC-\d+|AS-\d{3})\b", " ".join(rows.get(rid, [])[1:])))
        if not cited:
            warnings.append(f"{rid} cites no source (SRC-n or AS-nnn)")
        for c in sorted(cited - defined):
            errors.append(f"{rid} cites undefined source {c}")
        if VAGUE.search(" ".join(rows.get(rid, [])[1:2])):
            warnings.append(f"{rid} uses vague wording: {VAGUE.search(' '.join(rows[rid][1:2])).group(0)!r}")

    undefined = sorted(set(ANY_REF.findall(text_nocode)) - defined)
    if undefined:
        warnings.append(f"Referenced but not defined: {', '.join(undefined)}")
    if not ids("OQ"):
        warnings.append("No open questions logged; confirm the input really had no gaps")

    return {
        "file": str(path),
        "counts": {"BR": len(brs), "FR": len(frs), "NFR": len(nfrs), "US": len(uss),
                   "AS": len(ids("AS")), "OQ": len(ids("OQ")), "SRC": len(ids("SRC"))},
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Lint a requirements document.")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    path = Path(args.file)
    if not path.is_file():
        print(f"File not found: {path}", file=sys.stderr)
        return 1
    result = lint(path)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        c = result["counts"]
        print("Counts: " + ", ".join(f"{k}={v}" for k, v in c.items()))
        for e in result["errors"]:
            print(f"ERROR   {e}")
        for w in result["warnings"]:
            print(f"WARNING {w}")
        print("PASS" if not result["errors"] else f"FAIL ({len(result['errors'])} errors)")
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
