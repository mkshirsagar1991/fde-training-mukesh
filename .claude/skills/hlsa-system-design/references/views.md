# HLSA Views: Content, Mermaid Patterns and AWS Choices

## Contents
- View checklist
- 1. System context
- 2. Logical / container architecture
- 3. Sequence diagrams
- 4. Data flow
- 5. AWS deployment
- 6. Security and trust boundaries
- 7. AI / agent view
- 8. State view (optional)
- Mermaid conventions
- AWS service selection guide

---

## View checklist

| Page | Must show | Mermaid type |
|---|---|---|
| System context | System as one box, every actor, every external system, labelled interactions | `flowchart LR` |
| Logical architecture | Components, data stores, integrations, sync vs async | `flowchart LR` with subgraphs |
| Sequence (per key flow) | Participants, ordered calls, failure / retry / approval branches | `sequenceDiagram` |
| Data flow | Data entities moving between components; sensitive data marked; where it is stored | `flowchart LR` |
| AWS deployment | AWS services in Region / VPC / subnets; external systems; connectivity | `flowchart TB` with nested subgraphs |
| Security & trust boundaries | Trust zones, authN/authZ at each crossing, secrets, encryption, audit | `flowchart LR` with boundary subgraphs |
| AI / agent view | Model calls, prompts, tools/MCP, orchestration, guardrails, human gates, evals and tracing | `flowchart LR` |
| State (optional) | Lifecycle states of the main object, including failure and manual paths | `stateDiagram-v2` |

## 1. System context

- One box for the system (`type: system`); no internal detail.
- Every persona from the requirements as `person`; every external system as `external`.
- Edge labels say what is exchanged ("submits invoice", "reads patient summary").
- Covers: the BRs and the FRs about actors and integrations.

```mermaid
flowchart LR
  clerk["AP clerk"] -->|"drops invoices"| sys["Invoice Extraction Service"]
  sys -->|"messages.create"| claude["Claude API"]
  reviewer["AP reviewer"] -->|"reviews needs_review"| sys
```

## 2. Logical / container architecture

- Components with responsibilities, grouped by subsystem (`zone` groups / Mermaid subgraphs).
- Data stores with their owner component; queues for async work.
- Distinguish sync (`-->`) and async (`-.->`) edges.
- Show human gates as `gate` nodes where the requirements need approval.
- Covers: most FRs; reference FR IDs in the `%% Covers` line, not in every label.

## 3. Sequence diagrams

- One page per key flow: the main happy path, the main failure/retry path, and any human-approval path.
- Use `autonumber`; use `alt` for validation failure or rejection, `loop` for retries, `opt` for optional steps.
- Show limits from NFRs in notes (timeouts, retry caps, iteration caps).

```mermaid
sequenceDiagram
  autonumber
  participant worker as Extraction worker
  participant claude as Claude API
  worker->>claude: messages.create (tool_choice=record_invoice)
  claude-->>worker: tool_use input
  alt validation fails
    worker->>claude: tool_result is_error=true
    claude-->>worker: corrected tool_use
  end
```

## 4. Data flow

- Nodes are components and stores; edges are labelled with the data entity ("invoice PDF", "patient summary").
- Mark sensitive flows (`sensitive` edge style; Mermaid `classDef pii` or `linkStyle` red) and note the classification.
- Show where each entity is stored and for how long if the requirements say so.
- Covers: data requirements, privacy and retention NFRs.

## 5. AWS deployment

- Nest AWS Cloud → Region → VPC → public/private subnets. Managed regional services (S3, SQS, Bedrock, Secrets Manager) sit inside the Region but outside the VPC, reached through VPC endpoints when data is sensitive.
- Users, client data centres and SaaS systems sit outside the AWS group.
- Label HA choices (multi-AZ) and scaling where NFRs require them.
- Mermaid has no AWS icons here: use nested subgraphs and put the service name in each label.

```mermaid
flowchart TB
  subgraph aws["AWS Cloud"]
    subgraph region["Region us-east-1"]
      s3_in["S3 input bucket"]
      subgraph vpc["VPC"]
        subgraph priv["Private subnets (2 AZ)"]
          worker["Extraction worker<br/>ECS Fargate"]
        end
      end
    end
  end
```

## 6. Security and trust boundaries

- Draw each trust zone as a `boundary` group: users/internet, application zone, data zone, third-party/model provider, client network.
- Label every boundary crossing with authentication and transport ("OAuth 2.1 user token, TLS 1.2").
- Show where secrets live (Secrets Manager / vault), encryption (KMS), audit logs (CloudTrail / audit store) and approval gates.
- Covers: security, privacy, compliance and audit NFRs.

## 7. AI / agent view

Include when the system calls an LLM, runs agents, or uses tools / MCP.

- Model endpoints (`llm`), prompts or prompt registry, tools / MCP servers (`tool`), orchestrator and workers (`agent`).
- Guardrails: schema validation, retries and caps, prompt-injection handling, PII handling.
- Human-in-the-loop gates (`gate`) and evaluation / tracing loops.
- Note model-selection and caching decisions from the requirements.

## 8. State view (optional)

Use `stateDiagram-v2` when a business object (claim, invoice, PA case) has a lifecycle the design must enforce. Include failure, manual-queue and approval states. In the draw.io spec, draw it as a flow page with `decision` and `component` nodes.

## Mermaid conventions

- Quote all labels: `node_id["Label text"]`; use `<br/>` for line breaks; avoid `(`, `)`, `[`, `]`, `{`, `}` inside labels unless quoted.
- Node IDs: snake_case, identical to the spec IDs.
- One `subgraph id["Label"] … end` per group; every `subgraph` has an `end`.
- Edge labels with `-->|"label"|`.
- Header comment lines (`%% View`, `%% Source`, `%% Covers`, `%% Notes`) at the top.
- Optional styling: `classDef sensitive stroke:#B85450,stroke-width:2px;` then `class a,b sensitive`.

## AWS service selection guide

| Need | Default choice | When to choose otherwise |
|---|---|---|
| HTTPS API entry | API Gateway | ALB for long-lived or container-native traffic |
| Short, event-driven compute (< 15 min) | Lambda | Fargate for long runs, large dependencies, steady load |
| Long-running services, agents, workers | ECS on Fargate | EKS if the client standardises on Kubernetes |
| Workflow orchestration with retries | Step Functions | LangGraph or app code when the requirements mandate it |
| Queue / buffering | SQS | EventBridge for routing events; Kinesis for high-volume streams |
| Object / document storage | S3 (SSE-KMS) | — |
| Relational data | Aurora PostgreSQL | RDS for simpler single-engine needs |
| Key-value / state / checkpoints | DynamoDB | Aurora when the checkpointer requires PostgreSQL |
| LLM access | Amazon Bedrock (Claude) inside the account | Anthropic API when the requirements name it; note data-processing terms |
| OCR / document text | Textract | — |
| Secrets and tokens | Secrets Manager | — |
| Encryption keys | KMS (customer-managed for regulated data) | — |
| End-user identity | Cognito, or federation to the client IdP | — |
| Logs, metrics, traces | CloudWatch, X-Ray | Client's observability stack if mandated |
| Audit of API activity | CloudTrail | — |
| Search / retrieval | OpenSearch Service | Aurora pgvector for small corpora |

For PHI or other regulated data, use HIPAA-eligible services under a BAA, keep data in private subnets with VPC endpoints, and say so in the page notes.
