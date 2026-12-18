#!/usr/bin/env python3
"""Build a multi-page draw.io file from an HLSA spec (JSON).

One page per entry in spec["pages"]. Two page kinds:
  - "flow":     nodes on a column/row grid, groups (AWS cloud, VPC, subnets, trust
                boundaries) sized automatically around their members, and edges.
  - "sequence": participants as lifelines, messages top to bottom, notes and frames.

Usage:
    python build_drawio.py <hlsa-spec.json> <output.drawio>

Standard library only. See references/spec-format.md for the spec schema.
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

# --- Layout constants -------------------------------------------------------
COL_W, ROW_H, MARGIN = 230, 160, 60
BOX_W, BOX_H = 170, 64
ICON = 60  # AWS resource icon size
GROUP_PAD, GROUP_LABEL = 28, 34
SEQ_COL_W, SEQ_ROW_H, SEQ_HEAD = 210, 46, 50

# --- AWS icons: key -> (resIcon name, category fill colour) ------------------
# Names follow draw.io's AWS 2021+ (aws4) library. Unknown keys fall back to a
# coloured box so the diagram never shows an empty shape.
AWS = {
    # compute
    "lambda": ("lambda", "#ED7100"), "fargate": ("fargate", "#ED7100"),
    "ecs": ("ecs", "#ED7100"), "eks": ("eks", "#ED7100"), "ec2": ("ec2", "#ED7100"),
    "batch": ("batch", "#ED7100"),
    # application integration
    "api_gateway": ("api_gateway", "#E7157B"), "sqs": ("sqs", "#E7157B"),
    "sns": ("sns", "#E7157B"), "eventbridge": ("eventbridge", "#E7157B"),
    "step_functions": ("step_functions", "#E7157B"), "appflow": ("appflow", "#E7157B"),
    # machine learning
    "bedrock": ("bedrock", "#01A88D"), "bedrock_agentcore": ("bedrock_agentcore", "#01A88D"),
    "textract": ("textract", "#01A88D"), "comprehend": ("comprehend", "#01A88D"),
    "comprehend_medical": ("comprehend_medical", "#01A88D"), "sagemaker": ("sagemaker", "#01A88D"),
    # database
    "aurora": ("aurora", "#C925D1"), "rds": ("rds", "#C925D1"),
    "dynamodb": ("dynamodb", "#C925D1"), "elasticache": ("elasticache", "#C925D1"),
    # storage
    "s3": ("s3", "#7AA116"), "efs": ("elastic_file_system", "#7AA116"),
    # security, identity, compliance
    "secrets_manager": ("secrets_manager", "#DD344C"), "cognito": ("cognito", "#DD344C"),
    "kms": ("key_management_service", "#DD344C"), "waf": ("waf", "#DD344C"),
    "iam": ("identity_and_access_management", "#DD344C"), "guardduty": ("guardduty", "#DD344C"),
    "macie": ("macie", "#DD344C"), "shield": ("shield", "#DD344C"),
    # networking
    "cloudfront": ("cloudfront", "#8C4FFF"), "alb": ("elastic_load_balancing", "#8C4FFF"),
    "route53": ("route_53", "#8C4FFF"), "transit_gateway": ("transit_gateway", "#8C4FFF"),
    "direct_connect": ("direct_connect", "#8C4FFF"),
    # management and observability
    "cloudwatch": ("cloudwatch_2", "#E7157B"), "cloudtrail": ("cloudtrail", "#E7157B"),
    "xray": ("xray", "#E7157B"), "systems_manager": ("systems_manager", "#E7157B"),
    # analytics
    "opensearch": ("elasticsearch_service", "#8C4FFF"), "athena": ("athena", "#8C4FFF"),
    "glue": ("glue", "#8C4FFF"), "kinesis": ("kinesis", "#8C4FFF"),
    "quicksight": ("quicksight", "#8C4FFF"),
}

NODE_STYLES = {
    "person": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fillColor=#dae8fc;strokeColor=#6c8ebf;",
    "system": "rounded=1;whiteSpace=wrap;html=1;fillColor=#1168BD;fontColor=#ffffff;strokeColor=#0B4884;fontStyle=1;",
    "component": "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
    "external": "rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;dashed=1;fontColor=#333333;",
    "datastore": "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=12;fillColor=#e1d5e7;strokeColor=#9673a6;",
    "queue": "shape=mxgraph.flowchart.delay;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;direction=west;",
    "llm": "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5f5ee;strokeColor=#01A88D;fontStyle=1;",
    "agent": "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5f5ee;strokeColor=#01A88D;dashed=1;",
    "tool": "shape=hexagon;perimeter=hexagonPerimeter2;whiteSpace=wrap;html=1;size=0.15;fillColor=#f0f0f0;strokeColor=#666666;",
    "gate": "shape=hexagon;perimeter=hexagonPerimeter2;whiteSpace=wrap;html=1;size=0.2;fillColor=#ffe6cc;strokeColor=#d79b00;fontStyle=1;",
    "decision": "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
    "document": "shape=document;whiteSpace=wrap;html=1;boundedLbl=1;fillColor=#ffffff;strokeColor=#666666;",
    "note": "shape=note;whiteSpace=wrap;html=1;size=14;fillColor=#fff9db;strokeColor=#d6b656;align=left;spacingLeft=6;",
}

AWS_GROUP = ("outlineConnect=0;gradientColor=none;html=1;whiteSpace=wrap;fontSize=12;fontStyle=0;"
             "container=0;shape=mxgraph.aws4.group;verticalAlign=top;align=left;spacingLeft=30;dashed=0;")
GROUP_STYLES = {
    "aws_cloud": AWS_GROUP + "grIcon=mxgraph.aws4.group_aws_cloud_alt;strokeColor=#232F3E;fillColor=none;fontColor=#232F3E;",
    "region": AWS_GROUP + "grIcon=mxgraph.aws4.group_region;strokeColor=#00A4A6;fillColor=none;fontColor=#147EBA;dashed=1;",
    "vpc": AWS_GROUP + "grIcon=mxgraph.aws4.group_vpc2;strokeColor=#8C4FFF;fillColor=none;fontColor=#AAB7B8;",
    "public_subnet": AWS_GROUP + "grIcon=mxgraph.aws4.group_security_group;grStroke=0;strokeColor=#7AA116;fillColor=#F2F6E8;fontColor=#248814;",
    "private_subnet": AWS_GROUP + "grIcon=mxgraph.aws4.group_security_group;grStroke=0;strokeColor=#00A4A6;fillColor=#E6F6F7;fontColor=#147EBA;",
    "account": AWS_GROUP + "grIcon=mxgraph.aws4.group_account;strokeColor=#CD2264;fillColor=none;fontColor=#CD2264;",
    "boundary": "rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#B85450;strokeWidth=2;dashed=1;dashPattern=8 4;verticalAlign=top;align=left;spacingLeft=8;fontColor=#B85450;fontStyle=1;",
    "zone": "rounded=1;whiteSpace=wrap;html=1;fillColor=#F8F9FA;strokeColor=#999999;dashed=1;verticalAlign=top;align=left;spacingLeft=8;fontColor=#555555;fontStyle=1;arcSize=4;",
    "onprem": "rounded=0;whiteSpace=wrap;html=1;fillColor=#FAFAFA;strokeColor=#5A6C86;verticalAlign=top;align=left;spacingLeft=8;fontColor=#5A6C86;fontStyle=1;",
}

EDGE_STYLES = {
    "sync": "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;",
    "async": "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=open;dashed=1;",
    "data": "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor=#6c8ebf;",
    "sensitive": "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor=#B85450;strokeWidth=2;fontColor=#B85450;",
    "control": "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor=#d79b00;dashed=1;",
}
COMMON_EDGE = "labelBackgroundColor=#ffffff;fontSize=11;"

SEQ_MSG = {
    "sync": "html=1;verticalAlign=bottom;endArrow=block;endFill=1;",
    "async": "html=1;verticalAlign=bottom;endArrow=open;",
    "reply": "html=1;verticalAlign=bottom;endArrow=open;dashed=1;",
}

warnings: list[str] = []


class Page:
    def __init__(self, idx: int, page: dict[str, Any]) -> None:
        self.idx = idx
        self.page = page
        self.cells: list[ET.Element] = []
        self.count = 0

    def cid(self, local: str) -> str:
        return f"p{self.idx}-{local}"

    def vertex(self, local: str, value: str, style: str, x: float, y: float, w: float, h: float) -> None:
        c = ET.Element("mxCell", id=self.cid(local), value=value, style=style, vertex="1", parent="1")
        ET.SubElement(c, "mxGeometry", x=f"{x:.0f}", y=f"{y:.0f}", width=f"{w:.0f}", height=f"{h:.0f}").set("as", "geometry")
        self.cells.append(c)

    def edge(self, value: str, style: str, source: str | None = None, target: str | None = None,
             src_pt: tuple[float, float] | None = None, tgt_pt: tuple[float, float] | None = None,
             points: list[tuple[float, float]] | None = None) -> None:
        self.count += 1
        attrs = {"id": self.cid(f"e{self.count}"), "value": value, "style": style, "edge": "1", "parent": "1"}
        if source:
            attrs["source"] = self.cid(source)
        if target:
            attrs["target"] = self.cid(target)
        c = ET.Element("mxCell", attrs)
        g = ET.SubElement(c, "mxGeometry", relative="1")
        g.set("as", "geometry")
        if src_pt:
            ET.SubElement(g, "mxPoint", x=f"{src_pt[0]:.0f}", y=f"{src_pt[1]:.0f}").set("as", "sourcePoint")
        if tgt_pt:
            ET.SubElement(g, "mxPoint", x=f"{tgt_pt[0]:.0f}", y=f"{tgt_pt[1]:.0f}").set("as", "targetPoint")
        if points:
            arr = ET.SubElement(g, "Array")
            arr.set("as", "points")
            for px, py in points:
                ET.SubElement(arr, "mxPoint", x=f"{px:.0f}", y=f"{py:.0f}")
        self.cells.append(c)


def node_box(node: dict[str, Any]) -> tuple[str, float, float, bool]:
    """Return style, width, height and whether the label sits below the shape."""
    ntype = node.get("type", "component")
    if ntype.startswith("aws:"):
        key = ntype[4:]
        if key in AWS:
            res, colour = AWS[key]
            style = ("sketch=0;outlineConnect=0;fontColor=#232F3E;strokeColor=#ffffff;dashed=0;"
                     "verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;whiteSpace=wrap;"
                     f"fontSize=11;aspect=fixed;shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};fillColor={colour};")
            return style, ICON, ICON, True
        warnings.append(f"Unknown AWS icon key '{key}' for node '{node['id']}'; drawn as a box")
        return "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFF4E5;strokeColor=#ED7100;", BOX_W, BOX_H, False
    if ntype == "person":
        return NODE_STYLES["person"], 36, 66, True
    if ntype not in NODE_STYLES:
        warnings.append(f"Unknown node type '{ntype}' for node '{node['id']}'; drawn as component")
        ntype = "component"
    w = node.get("w", BOX_W)
    h = node.get("h", BOX_H if ntype not in ("decision", "datastore") else 80)
    return NODE_STYLES[ntype], w, h, False


def label(node: dict[str, Any]) -> str:
    text = node.get("label", node["id"])
    if node.get("tech"):
        text += f"\n[{node['tech']}]"
    if node.get("traces"):
        text += f"\n{', '.join(node['traces'])}"
    return text


def build_flow(p: Page) -> None:
    spec = p.page
    boxes: dict[str, tuple[float, float, float, float]] = {}  # id -> x, y, w, h (incl. label)
    shapes: list[tuple[str, str, str, float, float, float, float]] = []
    for n in spec.get("nodes", []):
        style, w, h, label_below = node_box(n)
        cx = MARGIN + n.get("col", 0) * COL_W + (COL_W - w) / 2
        cy = MARGIN + GROUP_LABEL * 2 + n.get("row", 0) * ROW_H + (ROW_H - h) / 2 - 20
        shapes.append((n["id"], label(n), style, cx, cy, w, h))
        extra = 44 if label_below else 0
        boxes[n["id"]] = (cx - (40 if label_below else 0), cy, w + (80 if label_below else 0), h + extra)

    groups = {g["id"]: g for g in spec.get("groups", [])}
    children: dict[str, list[str]] = {gid: [] for gid in groups}
    for n in spec.get("nodes", []):
        if n.get("group"):
            if n["group"] not in groups:
                warnings.append(f"Node '{n['id']}' references unknown group '{n['group']}'")
            else:
                children[n["group"]].append(n["id"])
    for g in groups.values():
        if g.get("parent") in groups:
            children[g["parent"]].append(g["id"])

    depth: dict[str, int] = {}

    def gdepth(gid: str) -> int:
        if gid not in depth:
            par = groups[gid].get("parent")
            depth[gid] = 0 if par not in groups else gdepth(par) + 1
        return depth[gid]

    def gbox(gid: str) -> tuple[float, float, float, float] | None:
        if gid in boxes:
            return boxes[gid]
        members = [boxes.get(m) or gbox(m) for m in children[gid]]
        members = [b for b in members if b]
        if not members:
            warnings.append(f"Group '{gid}' has no members; skipped")
            return None
        x0 = min(b[0] for b in members) - GROUP_PAD
        y0 = min(b[1] for b in members) - GROUP_PAD - GROUP_LABEL
        x1 = max(b[0] + b[2] for b in members) + GROUP_PAD
        y1 = max(b[1] + b[3] for b in members) + GROUP_PAD
        boxes[gid] = (x0, y0, x1 - x0, y1 - y0)
        return boxes[gid]

    for gid in sorted(groups, key=gdepth):
        b = gbox(gid)
        if b:
            gtype = groups[gid].get("type", "zone")
            style = GROUP_STYLES.get(gtype)
            if style is None:
                warnings.append(f"Unknown group type '{gtype}' for '{gid}'; drawn as zone")
                style = GROUP_STYLES["zone"]
            p.vertex(gid, groups[gid].get("label", gid), style, *b)

    for sid, text, style, x, y, w, h in shapes:
        p.vertex(sid, text, style, x, y, w, h)

    known = {n["id"] for n in spec.get("nodes", [])}
    for e in spec.get("edges", []):
        if e["from"] not in known or e["to"] not in known:
            warnings.append(f"Edge {e['from']} -> {e['to']} references an unknown node; skipped")
            continue
        style = EDGE_STYLES.get(e.get("style", "sync"), EDGE_STYLES["sync"]) + COMMON_EDGE
        p.edge(e.get("label", ""), style, e["from"], e["to"])

    bottom = max((b[1] + b[3] for b in boxes.values()), default=MARGIN)
    add_notes(p, MARGIN, bottom + 40)


def build_sequence(p: Page) -> None:
    spec = p.page
    parts = spec.get("participants", [])
    xs = {pt["id"]: MARGIN + i * SEQ_COL_W + SEQ_COL_W / 2 for i, pt in enumerate(parts)}
    rows = spec.get("messages", [])
    height = SEQ_HEAD + (len(rows) + 2) * SEQ_ROW_H
    for pt in parts:
        ptype = pt.get("type", "component")
        fill = {"person": "#dae8fc", "external": "#f5f5f5", "llm": "#d5f5ee", "datastore": "#e1d5e7",
                "gate": "#ffe6cc"}.get(ptype, "#ffffff")
        style = (f"shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;"
                 f"collapsible=0;recursiveResize=0;outlineConnect=0;size={SEQ_HEAD};fillColor={fill};")
        p.vertex(pt["id"], pt.get("label", pt["id"]), style, xs[pt["id"]] - 75, MARGIN, 150, height)

    y = MARGIN + SEQ_HEAD + SEQ_ROW_H
    frames: list[tuple[str, str, float]] = []
    for m in rows:
        if "frame" in m:  # {"frame": "alt", "label": "..."} opens; {"end": true} closes
            frames.append((m["frame"], m.get("label", ""), y - 18))
            y += 20
            continue
        if m.get("end"):
            if not frames:
                warnings.append("Sequence 'end' without an open frame")
                continue
            kind, text, y0 = frames.pop()
            x0 = min(xs.values()) - 95
            x1 = max(xs.values()) + 95
            p.vertex(f"frame{len(p.cells)}", f"{kind} [{text}]",
                     "rounded=0;whiteSpace=wrap;html=1;fillColor=none;dashed=1;strokeColor=#888888;verticalAlign=top;align=left;spacingLeft=6;fontStyle=2;",
                     x0, y0, x1 - x0, y - y0)
            y += 16
            continue
        if "note" in m:
            over = [xs[o] for o in m.get("over", []) if o in xs] or [min(xs.values())]
            x0, x1 = min(over) - 80, max(over) + 80
            p.vertex(f"note{len(p.cells)}", m["note"], NODE_STYLES["note"], x0, y - 14, x1 - x0, 32)
            y += SEQ_ROW_H
            continue
        src, dst = m.get("from"), m.get("to")
        if src not in xs or dst not in xs:
            warnings.append(f"Message '{m.get('label', '')}' references unknown participant")
            continue
        style = SEQ_MSG.get(m.get("kind", "sync"), SEQ_MSG["sync"])
        if src == dst:
            x = xs[src]
            p.edge(m.get("label", ""), style + "align=left;spacingLeft=4;", src_pt=(x, y), tgt_pt=(x, y + 22),
                   points=[(x + 45, y), (x + 45, y + 22)])
            y += 12
        else:
            p.edge(m.get("label", ""), style, src_pt=(xs[src], y), tgt_pt=(xs[dst], y))
        y += SEQ_ROW_H
    if frames:
        warnings.append(f"Page '{spec['id']}': {len(frames)} sequence frame(s) not closed")
    add_notes(p, MARGIN, MARGIN + height + 30)


def add_notes(p: Page, x: float, y: float) -> None:
    spec = p.page
    lines = []
    if spec.get("covers"):
        lines.append("<b>Covers:</b> " + ", ".join(spec["covers"]))
    for note in spec.get("notes", []):
        lines.append("• " + note)
    if lines:
        p.vertex("notes", "<br>".join(lines), NODE_STYLES["note"] + "verticalAlign=top;fontSize=11;",
                 x, y, 900, 24 + 18 * len(lines))


def build(spec: dict[str, Any]) -> ET.Element:
    mxfile = ET.Element("mxfile", host="hlsa-system-design", type="device")
    seen: set[str] = set()
    for i, page in enumerate(spec.get("pages", []), start=1):
        if page["id"] in seen:
            warnings.append(f"Duplicate page id '{page['id']}'")
        seen.add(page["id"])
        p = Page(i, page)
        kind = page.get("kind", "flow")
        (build_sequence if kind == "sequence" else build_flow)(p)
        diagram = ET.SubElement(mxfile, "diagram", id=f"page-{i}", name=page.get("name", page["id"]))
        model = ET.SubElement(diagram, "mxGraphModel", dx="1600", dy="1000", grid="1", gridSize="10",
                              guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="0",
                              pageScale="1", pageWidth="1654", pageHeight="1169", math="0", shadow="0")
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", id="0")
        ET.SubElement(root, "mxCell", id="1", parent="0")
        root.extend(p.cells)
    return mxfile


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    tree = ET.ElementTree(build(spec))
    ET.indent(tree, space="  ")
    out = Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out, encoding="utf-8", xml_declaration=False)
    print(f"Wrote {out} with {len(spec.get('pages', []))} page(s)")
    for w in warnings:
        print(f"WARNING {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
