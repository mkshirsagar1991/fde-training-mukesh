#!/usr/bin/env python3
"""Validate an HLSA output folder: draw.io file, Mermaid files, spec and traceability.

Checks
  errors   - .drawio does not parse; page count or names differ from the spec; an edge
             points at a missing cell; a spec page has no Mermaid file (or vice versa);
             Mermaid file has no valid diagram header or unbalanced blocks/brackets;
             node IDs differ between a flow page and its Mermaid file; a required view
             is missing; a Must FR/NFR in the requirements doc is not covered by any view
  warnings - Should FR/NFRs not covered; Mermaid file without a %% Covers line;
             mermaid-cli (mmdc) render failures when mmdc is installed

Usage:
    python validate_hlsa.py <output-dir> [--requirements <req.md>] [--json]
The output dir must contain hlsa-spec.json, one *.drawio file and mermaid/*.mmd.
Exit code 0 when there are no errors.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REQUIRED_VIEWS = {
    "system context": r"context",
    "logical / container architecture": r"logical|container",
    "sequence (at least one key flow)": r"seq",
    "data flow": r"data-?flow",
    "AWS deployment": r"deploy|aws",
    "security & trust boundaries": r"secur|trust",
}
MERMAID_TYPES = ("flowchart", "graph", "sequenceDiagram", "stateDiagram", "stateDiagram-v2",
                 "classDiagram", "erDiagram", "C4Context", "C4Container")
FLOW_BLOCK_OPEN = re.compile(r"^\s*subgraph\b")
SEQ_BLOCK_OPEN = re.compile(r"^\s*(alt|opt|loop|par|critical|break|rect|box)\b")
BLOCK_END = re.compile(r"^\s*end\s*$")
FLOW_NODE = re.compile(r"(?:^|[\s;&>|-])([A-Za-z_][\w]*)\s*(?:\[|\(|\{|>\[|\[\(|\(\()")
FLOW_EDGE = re.compile(r"([A-Za-z_][\w]*)\s*(?:-->|-\.->|==>|---|-\.-|--[^-]*?-->|<-->|--o|--x)")
FLOW_EDGE_TGT = re.compile(r"(?:-->|-\.->|==>|---|<-->)\s*(?:\|[^|]*\|\s*)?([A-Za-z_][\w]*)")
SEQ_PART = re.compile(r"^\s*(?:participant|actor)\s+([A-Za-z_][\w]*)")
KEYWORDS = {"subgraph", "end", "classDef", "class", "style", "linkStyle", "click", "direction",
            "flowchart", "graph", "TB", "TD", "LR", "RL", "BT"}


def mermaid_body(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("%%")]


def check_mermaid(path: Path, errors: list[str], warnings: list[str]) -> tuple[str, set[str]]:
    text = path.read_text(encoding="utf-8")
    body = mermaid_body(text)
    if not body:
        errors.append(f"{path.name}: empty")
        return "", set()
    header = body[0].split()[0]
    if header not in MERMAID_TYPES:
        errors.append(f"{path.name}: first statement '{header}' is not a supported Mermaid diagram type")
    if not re.search(r"^%%\s*Covers:", text, flags=re.M):
        warnings.append(f"{path.name}: no '%% Covers:' line")
    opener = SEQ_BLOCK_OPEN if header == "sequenceDiagram" else FLOW_BLOCK_OPEN
    depth = 0
    for ln in body[1:]:
        if opener.match(ln):
            depth += 1
        elif BLOCK_END.match(ln):
            depth -= 1
            if depth < 0:
                errors.append(f"{path.name}: 'end' without an open block")
                depth = 0
    if depth:
        errors.append(f"{path.name}: {depth} block(s) not closed with 'end'")
    stripped = re.sub(r'"[^"]*"', '""', "\n".join(body))
    if header == "sequenceDiagram":
        # Async arrows "-)" / "--)" are syntax, not brackets.
        stripped = re.sub(r"--?\)", "", stripped)
    if header == "erDiagram":
        # Cardinality markers such as ||--o{ and }|..|{ are syntax, not brackets.
        stripped = re.sub(r"[|}o]{1,2}(?:--|\.\.)[|{o]{1,2}", "", stripped)
    for o, c in ("[]", "()", "{}"):
        if stripped.count(o) != stripped.count(c):
            errors.append(f"{path.name}: unbalanced '{o}{c}' ({stripped.count(o)} vs {stripped.count(c)})")

    ids: set[str] = set()
    if header == "sequenceDiagram":
        ids = {m.group(1) for ln in body if (m := SEQ_PART.match(ln))}
    elif header in ("flowchart", "graph"):
        for ln in body[1:]:
            s = ln.strip()
            if s.split()[0] in ("classDef", "class", "style", "linkStyle", "click", "direction"):
                continue
            if s.startswith("subgraph"):
                m = re.match(r"subgraph\s+([A-Za-z_][\w]*)", s)
                if m:
                    ids.add("__group__" + m.group(1))
                continue
            clean = re.sub(r'"[^"]*"', '""', s)
            clean = re.sub(r"\|[^|]*\|", "", clean)
            ids |= set(FLOW_NODE.findall(" " + clean))
            ids |= set(FLOW_EDGE.findall(clean))
            ids |= set(FLOW_EDGE_TGT.findall(clean))
            ids |= set(re.findall(r"&\s*([A-Za-z_][\w]*)", clean))
        ids = {i for i in ids if i not in KEYWORDS}
    return header, ids


def mmdc_check(files: list[Path], warnings: list[str]) -> None:
    mmdc = shutil.which("mmdc")
    if not mmdc:
        return
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            r = subprocess.run([mmdc, "-i", str(f), "-o", str(Path(tmp) / (f.stem + ".svg"))],
                               capture_output=True, text=True, timeout=120)
            if r.returncode != 0:
                warnings.append(f"{f.name}: mmdc render failed: {r.stderr.strip()[:200]}")


def requirement_ids(req: Path) -> tuple[set[str], set[str]]:
    must, should = set(), set()
    for ln in req.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*((?:FR|NFR)-\d{3})\s*\|", ln)
        if m:
            (must if re.search(r"\|\s*Must\s*\|", ln) else should).add(m.group(1))
    return must, should


def validate(out: Path, req: Path | None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    spec_path = out / "hlsa-spec.json"
    if not spec_path.exists():
        return {"errors": [f"{spec_path} not found"], "warnings": [], "pages": 0}
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    pages = spec.get("pages", [])
    page_ids = [p["id"] for p in pages]

    drawios = list(out.glob("*.drawio"))
    if len(drawios) != 1:
        errors.append(f"Expected exactly one .drawio file in {out}, found {len(drawios)}")
    else:
        try:
            root = ET.parse(drawios[0]).getroot()
            diagrams = root.findall("diagram")
            names = [d.get("name") for d in diagrams]
            if len(diagrams) != len(pages):
                errors.append(f"draw.io has {len(diagrams)} pages; spec has {len(pages)}")
            if len(set(names)) != len(names):
                errors.append("draw.io page names are not unique")
            for d in diagrams:
                cells = d.findall(".//mxCell")
                ids = {c.get("id") for c in cells}
                vertices = [c for c in cells if c.get("vertex") == "1"]
                if len(vertices) < 3:
                    errors.append(f"draw.io page '{d.get('name')}' has fewer than 3 shapes")
                for c in cells:
                    for attr in ("source", "target"):
                        if c.get(attr) and c.get(attr) not in ids:
                            errors.append(f"draw.io page '{d.get('name')}': edge {c.get('id')} {attr} missing")
        except ET.ParseError as e:
            errors.append(f"{drawios[0].name} does not parse: {e}")

    mm_dir = out / "mermaid"
    mm_files = sorted(mm_dir.glob("*.mmd")) if mm_dir.exists() else []
    stems = {f.stem for f in mm_files}
    for pid in page_ids:
        if pid not in stems:
            errors.append(f"Page '{pid}' has no mermaid/{pid}.mmd")
    for s in sorted(stems - set(page_ids)):
        errors.append(f"mermaid/{s}.mmd has no matching page in the spec")

    covered: set[str] = set()
    for f in mm_files:
        header, mm_ids = check_mermaid(f, errors, warnings)
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r"^%%\s*Covers:(.*)$", text, flags=re.M):
            covered |= set(re.findall(r"\b(?:FR|NFR)-\d{3}\b", m.group(1)))
        page = next((p for p in pages if p["id"] == f.stem), None)
        if not page:
            continue
        covered |= set(page.get("covers", []))
        if page.get("kind", "flow") == "sequence":
            spec_ids = {pt["id"] for pt in page.get("participants", [])}
            if header == "sequenceDiagram" and spec_ids != mm_ids:
                errors.append(f"{f.name}: participants differ from spec "
                              f"(only in spec: {sorted(spec_ids - mm_ids)}; only in mermaid: {sorted(mm_ids - spec_ids)})")
        elif header in ("flowchart", "graph"):
            spec_nodes = {n["id"] for n in page.get("nodes", [])}
            mm_nodes = {i for i in mm_ids if not i.startswith("__group__")}
            groups = {i[9:] for i in mm_ids if i.startswith("__group__")}
            mm_nodes -= groups
            if spec_nodes != mm_nodes:
                errors.append(f"{f.name}: node IDs differ from spec "
                              f"(only in spec: {sorted(spec_nodes - mm_nodes)}; only in mermaid: {sorted(mm_nodes - spec_nodes)})")
    mmdc_check(mm_files, warnings)

    joined = " ".join(page_ids).lower()
    for view, pattern in REQUIRED_VIEWS.items():
        if not re.search(pattern, joined):
            errors.append(f"Required view missing: {view}")

    coverage = None
    if req:
        must, should = requirement_ids(req)
        for rid in sorted(must - covered):
            errors.append(f"Must requirement {rid} is not covered by any view")
        missing_should = sorted(should - covered)
        if missing_should:
            warnings.append(f"Should/Could requirements not covered: {', '.join(missing_should)}")
        total = len(must | should)
        coverage = {"must_covered": len(must & covered), "must_total": len(must),
                    "all_covered": len((must | should) & covered), "all_total": total}

    return {"errors": errors, "warnings": warnings, "pages": len(pages), "coverage": coverage}


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate HLSA outputs.")
    ap.add_argument("out_dir")
    ap.add_argument("--requirements")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    res = validate(Path(a.out_dir), Path(a.requirements) if a.requirements else None)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Pages: {res['pages']}")
        if res.get("coverage"):
            c = res["coverage"]
            print(f"Coverage: Must {c['must_covered']}/{c['must_total']}, all FR/NFR {c['all_covered']}/{c['all_total']}")
        for e in res["errors"]:
            print(f"ERROR   {e}")
        for w in res["warnings"]:
            print(f"WARNING {w}")
        print("PASS" if not res["errors"] else f"FAIL ({len(res['errors'])} errors)")
    return 0 if not res["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
