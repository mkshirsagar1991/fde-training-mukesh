#!/usr/bin/env python3
"""Check that a SKILL.md follows the four-part structure.

Expected level-2 headings, in order (numbering optional, case-insensitive):
    ## 1. Role
    ## 2. Objective
    ## 3. Instruction(s)
    ## 4. Data & Notes   (also accepts "Data and Notes")

Usage:
    python -m scripts.check_structure <path/to/skill-folder>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SECTIONS: list[tuple[str, re.Pattern[str]]] = [
    ("Role", re.compile(r"^role\b")),
    ("Objective", re.compile(r"^objectives?\b")),
    ("Instruction", re.compile(r"^instructions?\b")),
    ("Data & Notes", re.compile(r"^data\s*(&|and)\s*notes\b")),
]

HEADING = re.compile(r"^##\s+(?:\d+[.)]?\s*)?(.+?)\s*$")


def _body(text: str) -> str:
    """Strip YAML frontmatter and fenced code blocks so examples don't count."""
    text = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n", "", text, flags=re.DOTALL)
    return re.sub(r"^```.*?^```", "", text, flags=re.DOTALL | re.MULTILINE)


def check_structure(skill_path: str | Path) -> tuple[bool, list[str]]:
    skill_md = Path(skill_path) / "SKILL.md"
    if not skill_md.exists():
        return False, [f"SKILL.md not found in {skill_path}"]

    headings = [
        m.group(1).strip().lower()
        for line in _body(skill_md.read_text(encoding="utf-8")).splitlines()
        if (m := HEADING.match(line))
    ]

    problems: list[str] = []
    positions: list[int] = []
    for label, pattern in SECTIONS:
        idx = next((i for i, h in enumerate(headings) if pattern.match(h)), None)
        if idx is None:
            problems.append(f"Missing section: '## {label}'")
        else:
            positions.append(idx)

    if not problems and positions != sorted(positions):
        problems.append(
            "Sections are out of order; expected Role -> Objective -> Instruction -> Data & Notes"
        )
    return not problems, problems


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m scripts.check_structure <skill_directory>")
        return 1
    ok, problems = check_structure(sys.argv[1])
    if ok:
        print("Four-part structure OK (Role, Objective, Instruction, Data & Notes)")
        return 0
    for p in problems:
        print(f"- {p}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
