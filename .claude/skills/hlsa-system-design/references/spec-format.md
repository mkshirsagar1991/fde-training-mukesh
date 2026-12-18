# hlsa-spec.json format

The spec is the single build source for the draw.io file. IDs must match the Mermaid files.

## Contents
- Top level
- Flow pages
- Sequence pages
- Node types
- AWS icon keys
- Group types
- Edge styles
- Layout tips

## Top level

```json
{
  "title": "Invoice Extraction Service — HLSA",
  "source": "docs/usecases/invoice-extraction-service.md",
  "pages": [ { ...page... }, { ...page... } ]
}
```

Every page has:

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Page ID; must equal the Mermaid file stem (`02-logical-architecture`) |
| `name` | yes | Page tab name in draw.io (`02 Logical Architecture`) |
| `kind` | no | `flow` (default) or `sequence` |
| `covers` | yes | FR/NFR IDs this view covers |
| `notes` | no | Short lines: `HA-n` assumptions, decisions, NFR mechanisms, open questions |

## Flow pages

```json
{
  "id": "02-logical-architecture", "name": "02 Logical Architecture", "kind": "flow",
  "covers": ["FR-001", "FR-003"],
  "notes": ["HA-1: one Lambda per pipeline stage"],
  "groups": [
    {"id": "aws", "label": "AWS Cloud", "type": "aws_cloud"},
    {"id": "core", "label": "Extraction pipeline", "type": "zone", "parent": "aws"}
  ],
  "nodes": [
    {"id": "clerk", "label": "AP clerk", "type": "person", "col": 0, "row": 1},
    {"id": "ingest", "label": "Ingest", "type": "aws:lambda", "col": 2, "row": 1, "group": "core", "traces": ["FR-001"]}
  ],
  "edges": [
    {"from": "clerk", "to": "ingest", "label": "upload invoice", "style": "sync"}
  ]
}
```

- Nodes sit on a grid: `col` (0, 1, 2 …, left to right) and `row` (0, 1, 2 …, top to bottom). Each cell is about 230 × 160 px.
- Optional node fields: `tech` (shown in brackets under the label), `traces` (requirement IDs shown under the label — use sparingly), `w`, `h`.
- Groups are sized automatically around their member nodes and child groups. Assign a node with `"group"`, nest groups with `"parent"`. Give sibling groups non-overlapping columns or rows, or their boxes will overlap.

## Sequence pages

```json
{
  "id": "03-seq-extract-invoice", "name": "03 Seq: Extract invoice", "kind": "sequence",
  "covers": ["FR-003", "FR-010"],
  "participants": [
    {"id": "worker", "label": "Extraction worker", "type": "component"},
    {"id": "claude", "label": "Claude API", "type": "llm"}
  ],
  "messages": [
    {"from": "worker", "to": "claude", "label": "messages.create (forced tool)", "kind": "sync"},
    {"from": "claude", "to": "worker", "label": "tool_use: record_invoice", "kind": "reply"},
    {"frame": "alt", "label": "validation fails"},
    {"from": "worker", "to": "worker", "label": "validate (Pydantic)"},
    {"end": true},
    {"note": "Max 2 attempts per invoice", "over": ["worker", "claude"]}
  ]
}
```

- Message `kind`: `sync` (solid, filled arrow), `async` (solid, open arrow), `reply` (dashed).
- A message with the same `from` and `to` is a self-call.
- Frames: `{"frame": "alt|opt|loop|par", "label": "..."}` opens a frame and `{"end": true}` closes it; frames must balance.
- Participant `type` only sets the header colour: `person`, `component`, `external`, `llm`, `datastore`, `gate`.

## Node types

| Type | Use for |
|---|---|
| `person` | Human actor (stick figure) |
| `system` | The system being designed (context view) |
| `component` | Service, module, container |
| `external` | External or legacy system outside your control |
| `datastore` | Database or store (cylinder) |
| `queue` | Queue or stream (non-AWS) |
| `llm` | Model endpoint (Claude API, Bedrock model) |
| `agent` | Agent, orchestrator or subagent |
| `tool` | Tool, MCP server or function |
| `gate` | Human approval or policy gate |
| `decision` | Routing decision (diamond) |
| `document` | File or document input |
| `note` | Free-text annotation |
| `aws:<key>` | AWS service icon (see below) |

## AWS icon keys

`lambda`, `fargate`, `ecs`, `eks`, `ec2`, `batch`, `api_gateway`, `sqs`, `sns`, `eventbridge`, `step_functions`, `appflow`, `bedrock`, `bedrock_agentcore`, `textract`, `comprehend`, `comprehend_medical`, `sagemaker`, `aurora`, `rds`, `dynamodb`, `elasticache`, `s3`, `efs`, `secrets_manager`, `cognito`, `kms`, `waf`, `iam`, `guardduty`, `macie`, `shield`, `cloudfront`, `alb`, `route53`, `transit_gateway`, `direct_connect`, `cloudwatch`, `cloudtrail`, `xray`, `systems_manager`, `opensearch`, `athena`, `glue`, `kinesis`, `quicksight`.

An unknown key is drawn as an orange box and reported as a warning; pick the nearest key or use `component` with `tech`.

## Group types

| Type | Look |
|---|---|
| `aws_cloud` | AWS Cloud group |
| `account` | AWS account |
| `region` | AWS Region (dashed) |
| `vpc` | VPC |
| `public_subnet` / `private_subnet` | Subnets (green / teal) |
| `boundary` | Trust boundary (red dashed) |
| `zone` | Logical grouping (grey dashed) |
| `onprem` | On-premises or client data centre |

## Edge styles

| Style | Meaning |
|---|---|
| `sync` | Synchronous request |
| `async` | Asynchronous / event / queue (dashed) |
| `data` | Data movement (blue) |
| `sensitive` | Sensitive data — PII, PHI, PCI, credentials (red, thick) |
| `control` | Approval, policy or control signal (orange dashed) |

## Layout tips

- Context view: actors in column 0, the system in the middle, external systems on the right.
- Logical view: flow left to right — entry points, processing, data stores, external systems.
- Deployment view: nest `aws_cloud` → `region` → `vpc` → subnets; put users and external systems outside the AWS group.
- Keep one row per tier and leave an empty column between groups that should not overlap.
- Keep labels short (2–4 words); put technology in `tech`.
