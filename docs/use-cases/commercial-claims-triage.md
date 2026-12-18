# Commercial Claims Triage — Business & Functional Requirements

## 1. Document Control

| Field | Value |
|---|---|
| Document ID | REQ-COMMERCIAL-CLAIMS-TRIAGE |
| Version | 0.1 (Draft) |
| Date | 2026-12-18 |
| Prepared by | Generated draft (requirements-doc-generator) — requires BA, claims operations and compliance review |
| Status | Draft |
| Reviewers / Approvers | Claims operations lead, compliance officer, solution owner — see OQ-013 |

### Sources

| Source ID | Type | Reference | Notes |
|---|---|---|---|
| SRC-1 | File (PDF) | `claude-code-training/docs/training/fde-session5/Agents_Workflows__Multi-Agent_Systems.pdf`, page 16 "Case study: commercial claims triage" | Primary source: client context, legacy adapter, router, simple workflow, complex orchestrator-workers, adjuster approval, LangGraph checkpoints, caps, traces, manual-queue fallback, outcomes, lessons |
| SRC-2 | File (PDF) | Same deck, pages 2–4 and 13 (too-clever system, autonomy spectrum, workflow patterns, choosing an approach) | Start simple; routing and prompt chaining with gates; workflow when steps are known; approval gate and checkpointing on every path |
| SRC-3 | File (PDF) | Same deck, pages 5 and 6 (agent patterns; anatomy of a multi-agent system) | Orchestrator-workers; structured handoffs (task, inputs, return format); isolated contexts; shared state with one owner per key; ~15× token cost |
| SRC-4 | File (PDF) | Same deck, pages 9 and 11 (LangGraph state graph; trade-offs) | Typed state, checkpointer after every node, interrupt and resume on the same thread, durable checkpointer in production |
| SRC-5 | File (PDF) | Same deck, pages 10 and 12 (approval gates and recovery; common mistakes) | Gate on irreversible, financial, customer-facing, regulated actions; reviewer approves, edits or rejects with evidence; caps, validation between stages, retries, traces, escalation |
| SRC-6 | Prompt | User request, 2026-12-18 | Generate requirements for the page-16 use case; save under docs/usecases |

## 2. Executive Summary

A US commercial insurance carrier (illustrative in the source) has high claim volume, legacy claims systems and regulatory review obligations (SRC-1). New claims arrive through an adapter on the legacy system and are first routed as simple or complex. Simple claims follow a fixed workflow — extract, check coverage, draft — while complex claims go to an orchestrator that delegates to four workers: documents, coverage, fraud signals and drafting. No payout or denial happens without an adjuster's approval. The flow runs as a LangGraph graph with checkpoints, iteration caps, full traces and a fallback to the manual queue. Illustrative targets are triage time cut from 2 days to 4 hours, about 30% of adjuster hours saved, 94% routing accuracy, and a cost of about $0.40 per simple claim and $3 per complex claim (SRC-1). The design principle is to route first: most claims never need agents (SRC-1).

## 3. Business Context and Problem Statement

### 3.1 Background
Module 5 of the FDE programme (Agents, Workflows & Multi-Agent Systems) uses this case to show the module's principle of choosing the least autonomy that works (SRC-1, SRC-2). The same module describes a returns system built with seven cooperating agents that took 5 months and cost about $1.90 per return, later rebuilt as a routed 4-step workflow in 3 weeks at about $0.12 per return (SRC-2).

### 3.2 Problem Statement
Claims triage takes about 2 days and consumes adjuster time on claims that follow a predictable path. Complex claims need open-ended work across documents, coverage and fraud indicators. Payouts and denials are financial, regulated and customer-affecting, so humans must own them and every step must be explainable to a regulator (SRC-1, SRC-5).

### 3.3 Current State
- New claims enter legacy systems; triage takes about 2 days (SRC-1).
- Adjusters triage all claims manually; current hours per claim not quantified (OQ-008).

### 3.4 Desired Future State
Every new claim is routed within minutes of arrival. Simple claims get a drafted recommendation through a fixed, testable chain; complex claims get a recommendation assembled by specialist workers with evidence. Adjusters approve, edit or reject every payout or denial. Any failure lands the claim in the manual queue with its partial work preserved, and every run can be traced end to end.

## 4. Business Objectives and Success Metrics

| ID | Objective | KPI / Metric | Baseline | Target | Source |
|---|---|---|---|---|---|
| OBJ-001 | Faster triage | Median time from claim receipt to recommendation ready | ~2 days | ~4 hours | SRC-1, AS-011 |
| OBJ-002 | Free adjuster capacity | Adjuster hours per claim | To be measured (OQ-008) | ~30% reduction | SRC-1 |
| OBJ-003 | Accurate routing | Router decisions matching the adjuster- or QA-assigned path | n/a | ≥ 94% | SRC-1 |
| OBJ-004 | Proportionate cost | Average model cost per claim by path | n/a | ≤ ~$0.40 simple; ≤ ~$3 complex | SRC-1 |
| OBJ-005 | Human ownership of outcomes | Payouts and denials with recorded adjuster approval | n/a | 100% | SRC-1 |

## 5. Scope

### 5.1 In Scope
- Intake of new claims from legacy systems through an adapter (SRC-1).
- Routing of each claim as simple or complex (SRC-1).
- The simple workflow: extract, check coverage, draft (SRC-1).
- The complex path: an orchestrator with documents, coverage, fraud-signals and drafting workers (SRC-1).
- Adjuster approval before any payout or denial (SRC-1).
- Checkpointing, iteration caps, traces and fallback to the manual queue (SRC-1).
- Measurement of triage time, routing accuracy, cost per claim and adjuster hours (SRC-1).

### 5.2 Out of Scope
- Executing payouts or sending denials automatically (SRC-1).
- Replacing or re-platforming the legacy claims systems (SRC-1).
- Special investigations unit (SIU) casework; the system only surfaces fraud signals (AS-008).
- Claimant-facing portals and direct communication without adjuster approval (SRC-5).
- Reserving, subrogation, litigation management and claim settlement negotiation.
- Underwriting and policy changes.

## 6. Stakeholders and User Personas

| Stakeholder / Persona | Role | Needs / Goals | Involvement |
|---|---|---|---|
| Claims adjuster | Owns claim decisions | A ready recommendation with evidence; final say on every payout and denial | Primary user; approver |
| Claims intake / operations staff | Run the claim pipeline and manual queue | Claims routed automatically; failures visible with context | User |
| Claims operations manager | Accountable for throughput and quality | Triage time, routing accuracy, adjuster hours | Business owner |
| Compliance officer | Regulatory review | Explainable, traceable decisions; human ownership of outcomes | Approver |
| SIU | Investigates suspected fraud | Fraud signals with evidence, referred through the existing process | Downstream consumer |
| Platform / FinOps owner | Cost and operations | Cost per claim within targets; reliable runs | Reviewer |
| Solution engineer / FDE | Builds and maintains the graph and prompts | Testable steps, traces, safe recovery | Implements |

## 7. Assumptions, Constraints and Dependencies

### 7.1 Assumptions

| ID | Assumption | Impact if wrong | Owner to confirm |
|---|---|---|---|
| AS-001 | Although the source calls the carrier "illustrative", requirements are written for a real implementation. | Over-specification for a training exercise. | Requester (OQ-012) |
| AS-002 | Claims the router cannot classify confidently go to the complex path. | Cost rises or simple claims are delayed. | Claims ops lead (OQ-003) |
| AS-003 | "Draft" produces a triage recommendation for the adjuster and, where needed, a draft claimant letter; nothing is sent externally without approval. | Draft outputs differ. | Claims ops lead (OQ-002) |
| AS-004 | Production uses a durable checkpointer (e.g. a Postgres-backed store); in-memory checkpointing is for development only. | Crashes lose in-flight work. | Solution engineer |
| AS-005 | Caps: 25 orchestrator iterations, 10 iterations per worker, and a per-claim token budget equal to twice the cost target for its path. | Runs cut short or cost overruns. | Solution engineer (OQ-010) |
| AS-006 | The router's confidence threshold is 0.8. | Mis-routing rate differs. | Solution engineer (OQ-003) |
| AS-007 | External calls are retried up to 3 times with exponential backoff. | Flaky systems cause manual-queue spikes. | Solution engineer |
| AS-008 | Fraud signals are informational, are referred to SIU through the existing process, and are never the sole basis for a denial recommendation. | Regulatory and fairness exposure. | Compliance (OQ-004) |
| AS-009 | Claim triage records and traces are retained for 7 years. | Retention non-compliant in some states. | Compliance (OQ-007) |
| AS-010 | A failed run reaches the manual queue within 5 minutes. | Claims stall unnoticed. | Claims ops lead |
| AS-011 | Triage time runs from claim receipt in the adapter to the recommendation being ready for an adjuster. | Metric not comparable with baseline. | Claims ops manager (OQ-008) |
| AS-012 | Claim data, including any personal or medical information, is encrypted in transit (TLS 1.2+) and at rest (AES-256). | Security baseline mismatch. | Security officer (OQ-011) |
| AS-013 | A simple-path claim that fails validation or has unclear coverage escalates once to the complex path, then to the manual queue. | Escalation path differs. | Claims ops lead |

### 7.2 Constraints
- Route first; the multi-agent path is used only for complex claims (SRC-1).
- Simple path is a fixed, code-defined chain (SRC-1, SRC-2).
- Complex path uses the orchestrator-workers pattern with documents, coverage, fraud-signals and drafting workers (SRC-1, SRC-3).
- LangGraph with checkpoints, iteration caps, traces and fallback to the manual queue (SRC-1, SRC-4).
- Adjuster approval before any payout or denial (SRC-1).
- Legacy systems are accessed only through an adapter (SRC-1).

### 7.3 Dependencies
- Legacy claims systems and the adapter interface (OQ-006).
- Policy documents or a policy administration system for coverage checks.
- An adjuster work queue for approvals and the existing manual queue.
- A labelled set of historical claims (simple/complex, outcomes) for routing accuracy and regression testing (OQ-008).
- SIU referral process (AS-008).

## 8. Business Requirements

| ID | Requirement | Rationale | Priority | Source |
|---|---|---|---|---|
| BR-001 | Claims triage time must fall from about 2 days to about 4 hours. | Stated outcome. | Must | SRC-1 |
| BR-002 | Adjuster effort per claim should fall by about 30%. | Stated outcome. | Should | SRC-1 |
| BR-003 | Claims must be routed to the right level of automation, simple or complex, with at least 94% accuracy. | Route first; most claims never need agents. | Must | SRC-1 |
| BR-004 | Model cost must stay proportionate: about $0.40 per simple claim and about $3 per complex claim. | Spend multi-agent tokens only on complex claims. | Should | SRC-1, SRC-3 |
| BR-005 | Adjusters must own every payout and denial. | Financial, regulated, customer-affecting decisions. | Must | SRC-1, SRC-5 |
| BR-006 | Every triage outcome must be explainable and traceable for regulatory review. | Regulatory review obligations. | Must | SRC-1, SRC-5 |
| BR-007 | The solution must work with existing legacy claims systems without replacing them. | Legacy systems are a stated constraint. | Must | SRC-1 |
| BR-008 | No claim may be lost or stalled by an automation failure; it must fall back to manual handling. | Fallback to manual queue. | Must | SRC-1, SRC-5 |

## 9. Functional Requirements

| ID | Requirement | Business Req | Priority | Source |
|---|---|---|---|---|
| FR-001 | The system shall receive each new claim from the legacy systems through an adapter and create a typed claim state record with a unique run identifier. | BR-007 | Must | SRC-1, SRC-4 |
| FR-002 | The router shall classify each claim as simple or complex and record the classification, its rationale and a confidence score. | BR-003 | Must | SRC-1 |
| FR-003 | The router shall apply documented routing criteria, and claims below the confidence threshold shall go to the complex path. | BR-003, BR-004 | Must | SRC-1, AS-002, AS-006 |
| FR-004 | The simple path shall run a fixed sequence — extract, check coverage, draft — with a validation gate after each step. | BR-001, BR-006 | Must | SRC-1, SRC-2 |
| FR-005 | The extract step shall produce claim fields in a defined schema, and the record shall pass validation before coverage checking starts. | BR-001, BR-006 | Must | SRC-1, SRC-5 |
| FR-006 | The coverage step shall assess the claim against the policy terms and return covered, not covered or unclear, citing the policy provisions relied on. | BR-005, BR-006 | Must | SRC-1 |
| FR-007 | The draft step shall produce a triage recommendation for the adjuster (proposed action, rationale, cited evidence) and, where needed, a draft claimant letter. | BR-001, BR-002 | Must | SRC-1, AS-003 |
| FR-008 | A simple-path claim that fails validation or has unclear coverage shall escalate once to the complex path, and on a further failure go to the manual queue. | BR-003, BR-008 | Should | SRC-2, AS-013 |
| FR-009 | On the complex path, an orchestrator shall decompose the claim at runtime and delegate to documents, coverage, fraud-signals and drafting workers. | BR-001, BR-003 | Must | SRC-1, SRC-3 |
| FR-010 | Every orchestrator-to-worker handoff shall specify the task, the inputs and the required return schema. | BR-006 | Must | SRC-3, SRC-5 |
| FR-011 | Each worker shall run in its own isolated context and write its results only to its own key in the shared claim state; only the orchestrator merges results. | BR-006 | Must | SRC-3, SRC-5 |
| FR-012 | The fraud-signals worker shall report indicators with the supporting evidence and shall not recommend denial on fraud signals alone. | BR-005, BR-006 | Must | SRC-1, AS-008 |
| FR-013 | The orchestrator shall validate merged worker results against the recommendation schema before drafting. | BR-006 | Should | SRC-5 |
| FR-014 | Before any payout or denial, the system shall pause at a checkpoint and present the adjuster with the proposed action and its evidence, allowing approve, edit or reject. | BR-005 | Must | SRC-1, SRC-4, SRC-5 |
| FR-015 | The system shall never execute or release a payout, denial or claimant communication unless an adjuster approval is recorded for it. | BR-005 | Must | SRC-1, SRC-5 |
| FR-016 | After an adjuster decision, the run shall resume from the saved checkpoint on the same thread and record the decision and any edits. | BR-005, BR-006 | Must | SRC-4 |
| FR-017 | The system shall save the typed claim state to a durable checkpointer after every step, so a crashed run resumes from its last completed step. | BR-008 | Must | SRC-1, SRC-4, AS-004 |
| FR-018 | The system shall enforce iteration caps on the orchestrator and each worker and a token budget per claim, and send the claim to the manual queue when any cap is reached. | BR-004, BR-008 | Must | SRC-1, SRC-5, AS-005 |
| FR-019 | Calls to legacy and policy systems shall be retried with exponential backoff up to the configured limit, after which the claim goes to the manual queue. | BR-008 | Must | SRC-5, AS-007 |
| FR-020 | Each claim sent to the manual queue shall carry its partial results, the failure reason and a link to its trace. | BR-008 | Must | SRC-1, SRC-5 |
| FR-021 | The system shall trace every step, routing decision, tool call, handoff, model ID, prompt version, token count and cost for each claim. | BR-004, BR-006 | Must | SRC-1, SRC-5 |
| FR-022 | The system shall report triage time, routing accuracy against adjuster-confirmed paths, cost per claim by path, manual-queue rate and adjuster override rate. | BR-001, BR-002, BR-003, BR-004 | Should | SRC-1 |

### 9.1 Acceptance Criteria

#### FR-001
- **AC-001.1** Given a new claim in the legacy system, When the adapter picks it up, Then a claim state record with a unique run ID exists and the claim is queued for routing.
- **AC-001.2** (negative) Given a claim record missing its policy number, When ingested, Then it goes to the manual queue with the reason "missing policy number".

#### FR-002
- **AC-002.1** Given a single-vehicle property-damage claim with complete documents, When routed, Then it is classified with a rationale and confidence score recorded in state.

#### FR-003
- **AC-003.1** Given a claim the router scores 0.65 for "simple", When routed with threshold 0.8, Then it goes to the complex path.
- **AC-003.2** Given the routing criteria document, When reviewed, Then each criterion used by the router is listed.

#### FR-004
- **AC-004.1** Given a simple claim, When processed, Then extract, check coverage and draft run in that order with a validation result recorded after each.
- **AC-004.2** (negative) Given extraction output failing validation, When the gate runs, Then coverage checking does not start.

#### FR-005
- **AC-005.1** Given claim documents, When extracted, Then all required schema fields are present and typed, or the gate records which are missing.

#### FR-006
- **AC-006.1** Given a claim covered under a named provision, When checked, Then the result is "covered" citing that provision.
- **AC-006.2** (edge) Given ambiguous policy language, When checked, Then the result is "unclear" with the conflicting provisions cited.

#### FR-007
- **AC-007.1** Given a covered simple claim, When drafted, Then the recommendation contains proposed action, rationale and cited evidence.

#### FR-008
- **AC-008.1** Given a simple claim with coverage "unclear", When the draft step is reached, Then the claim moves once to the complex path.
- **AC-008.2** (negative) Given a claim already escalated once that fails again, When it fails, Then it goes to the manual queue.

#### FR-009
- **AC-009.1** Given a complex claim, When the orchestrator runs, Then tasks are delegated to the documents, coverage, fraud-signals and drafting workers and their results merged.

#### FR-010
- **AC-010.1** Given any handoff, When its trace entry is inspected, Then it shows task, inputs and return schema.
- **AC-010.2** (negative) Given a worker result that does not match its return schema, When received, Then the orchestrator rejects it and retries or escalates.

#### FR-011
- **AC-011.1** Given two workers finishing at once, When they write results, Then each writes only its own state key and neither overwrites the other.

#### FR-012
- **AC-012.1** Given fraud indicators are found, When the worker reports, Then each indicator cites its evidence.
- **AC-012.2** (negative) Given only fraud indicators and otherwise covered facts, When the recommendation is drafted, Then it does not propose denial on those signals alone.

#### FR-013
- **AC-013.1** Given merged results missing the coverage result, When validated, Then drafting does not start and the gap is recorded.

#### FR-014
- **AC-014.1** Given a recommendation to pay $18,500, When reached, Then the run pauses and the adjuster sees the amount, rationale and evidence with approve, edit and reject options.
- **AC-014.2** (edge) Given the adjuster edits the amount to $16,000 and approves, When resumed, Then $16,000 is recorded as the approved action.

#### FR-015
- **AC-015.1** Given no approval is recorded, When any payout or denial release is attempted, Then it is blocked and the attempt is traced.

#### FR-016
- **AC-016.1** Given an adjuster approves two days after the pause, When the run resumes, Then it continues from the checkpoint on the same thread without repeating earlier steps.

#### FR-017
- **AC-017.1** Given the process crashes after the coverage step, When restarted, Then the run resumes at the next step with extraction and coverage results intact.

#### FR-018
- **AC-018.1** Given a worker reaching 10 iterations, When the cap is hit, Then the worker stops and the claim goes to the manual queue with its partial results.
- **AC-018.2** (negative) Given a complex claim exceeding its token budget, When the budget is reached, Then no further model calls are made for it.

#### FR-019
- **AC-019.1** Given the policy system returns errors 3 times, When the retry limit is reached, Then the claim goes to the manual queue with reason "policy system unavailable".

#### FR-020
- **AC-020.1** Given a claim sent to the manual queue, When an adjuster opens it, Then partial results, the reason and the trace link are visible.

#### FR-021
- **AC-021.1** Given any processed claim, When its trace is opened, Then every step, handoff, tool call, model ID, prompt version, token count and cost is listed.

#### FR-022
- **AC-022.1** Given a month of processed claims, When the report runs, Then it shows median triage time, routing accuracy, cost per claim by path, manual-queue rate and override rate.

## 10. User Stories

### US-001: Claims routed on arrival
**As a** claims operations staff member **I want** every new claim routed automatically as simple or complex **so that** simple claims move quickly and complex claims get deeper analysis.
**Related:** FR-001, FR-002, FR-003 · **Priority:** Must · **Source:** SRC-1

```gherkin
Scenario: New claim is routed
  Given a new claim arrives in the legacy system
  When the adapter picks it up
  Then it is routed to the simple or complex path with a recorded rationale
```

### US-002: Fast recommendation on simple claims
**As a** claims adjuster **I want** a drafted recommendation for simple claims within hours **so that** I spend my time deciding, not assembling facts.
**Related:** FR-004, FR-005, FR-006, FR-007 · **Priority:** Must · **Source:** SRC-1

```gherkin
Scenario: Simple claim ready for review
  Given a simple claim with complete documents
  When the workflow finishes
  Then I receive a recommendation with coverage citations
```

### US-003: Evidence-rich recommendation on complex claims
**As a** claims adjuster **I want** complex claims analysed by document, coverage and fraud-signal specialists **so that** my decision rests on assembled evidence.
**Related:** FR-009, FR-010, FR-011, FR-012, FR-013 · **Priority:** Must · **Source:** SRC-1, SRC-3

```gherkin
Scenario: Complex claim ready for review
  Given a complex claim with many documents
  When the orchestrator finishes
  Then I receive a recommendation combining document, coverage and fraud-signal findings
```

### US-004: Own every payout and denial
**As a** claims adjuster **I want** to approve, edit or reject every proposed payout or denial **so that** I remain accountable for claim outcomes.
**Related:** FR-014, FR-015, FR-016 · **Priority:** Must · **Source:** SRC-1, SRC-5

```gherkin
Scenario: Edit and approve a payout
  Given a recommendation to pay a claim
  When I lower the amount and approve
  Then the edited amount is the only one released
```

### US-005: Nothing gets lost
**As a** claims operations manager **I want** any failed or capped run to land in the manual queue with its partial work **so that** no claim stalls unseen.
**Related:** FR-017, FR-018, FR-019, FR-020 · **Priority:** Must · **Source:** SRC-1

```gherkin
Scenario: Legacy system outage
  Given the policy system is unavailable
  When retries are exhausted
  Then the claim appears in the manual queue with the reason and partial results
```

### US-006: Explain a decision to a regulator
**As a** compliance officer **I want** a full trace of every claim's path, steps, models and approvals **so that** I can answer regulatory reviews.
**Related:** FR-021, FR-016 · **Priority:** Must · **Source:** SRC-1, SRC-5

```gherkin
Scenario: Regulatory review of a denial
  Given a denied claim from last quarter
  When I open its trace
  Then I see routing, each step's output, the evidence and the adjuster's approval
```

### US-007: Keep cost proportionate
**As a** platform owner **I want** cost per claim reported by path **so that** I can confirm multi-agent spend goes only to complex claims.
**Related:** FR-018, FR-021, FR-022 · **Priority:** Should · **Source:** SRC-1

```gherkin
Scenario: Monthly cost review
  Given a month of processed claims
  When I open the cost report
  Then I see average cost for simple and complex claims against targets
```

## 11. Non-Functional Requirements

| ID | Category | Requirement | Measure / Target | Priority | Source |
|---|---|---|---|---|---|
| NFR-001 | Performance | Triage turnaround. | Median ≤ 4 hours from receipt to recommendation ready (illustrative target) | Must | SRC-1, AS-011 |
| NFR-002 | Accuracy | Routing accuracy against adjuster-confirmed paths. | ≥ 94% on a labelled set of 500+ claims | Must | SRC-1 |
| NFR-003 | Cost | Average model cost per claim. | ≤ ~$0.40 simple; ≤ ~$3 complex (illustrative) | Should | SRC-1 |
| NFR-004 | Productivity | Adjuster hours per claim. | ~30% reduction against measured baseline | Should | SRC-1 |
| NFR-005 | Reliability | No claim lost or stalled. | 0 claims without a terminal state; failures in manual queue within 5 minutes | Must | SRC-1, AS-010 |
| NFR-006 | Resilience | Crash recovery without rework. | 100% of interrupted runs resume from last checkpoint | Must | SRC-4 |
| NFR-007 | Boundedness | Runs stay within caps. | 0 runs exceeding iteration caps or token budgets | Must | SRC-5, AS-005 |
| NFR-008 | Auditability | Every claim fully traced. | 100% of claims with complete traces; retained ≥ 7 years | Must | SRC-1, AS-009 |
| NFR-009 | Compliance | Human approval of outcomes. | 100% of payouts and denials with recorded adjuster approval | Must | SRC-1 |
| NFR-010 | Security & privacy | Claim and personal data protected. | TLS 1.2+ in transit; AES-256 at rest; role-based access to claims | Must | AS-012 |
| NFR-011 | Scalability | Throughput at peak volume. | Peak daily volume (OQ-009) with 2× headroom without breaching NFR-001 | Should | SRC-1 |
| NFR-012 | Fairness | Fraud signals monitored for bias. | Quarterly review of fraud-flag rates by line of business and region | Should | AS-008 |

## 12. Data Requirements

| Entity / Data Item | Description | Source System | Retention / Privacy Classification |
|---|---|---|---|
| Claim record | Claim ID, policy number, insured, loss date, loss type, amounts, documents | Legacy claims system via adapter | Confidential; may include personal data (OQ-011) |
| Claim state | Typed state with keys per step or worker: extraction, coverage, fraud_signals, documents, draft | Checkpointer | Confidential; ≥ 7 years with trace (AS-009) |
| Routing decision | Path, rationale, confidence | Router | Internal |
| Coverage result | Covered / not covered / unclear with cited provisions | Coverage step or worker | Confidential |
| Fraud signals | Indicators with evidence | Fraud-signals worker | Restricted |
| Recommendation | Proposed action, amount, rationale, evidence, draft letter | Draft step or drafting worker | Confidential |
| Adjuster decision | Approve / edit / reject, edited values, reason, adjuster, timestamp | Approval step | Confidential; ≥ 7 years |
| Trace | Steps, handoffs, tool calls, model IDs, prompt versions, tokens, cost | Tracing store | Internal; ≥ 7 years |

## 13. Integrations and Interfaces

| System | Direction | Purpose | Data Exchanged | Source |
|---|---|---|---|---|
| Legacy claims systems (via adapter) | Inbound and outbound | Receive new claims; write back approved outcomes | Claim records; approved decisions | SRC-1, OQ-006 |
| Policy administration / documents | Inbound | Coverage checks | Policy terms and provisions | SRC-1 |
| Claude API | Outbound | Router, workflow steps, orchestrator and workers | Prompts, claim content; outputs, usage | SRC-1 |
| LangGraph checkpointer (durable store) | Both | Save and resume claim state | Typed state per step | SRC-1, SRC-4 |
| Adjuster work queue | Both | Approvals and manual queue | Recommendations, decisions, failed claims | SRC-1 |
| Tracing / observability store | Outbound | End-to-end traces | Trace records | SRC-1 |
| SIU referral process | Outbound | Hand over fraud signals | Indicators and evidence | AS-008 |

## 14. Business Rules

| ID | Rule | Related FR | Source |
|---|---|---|---|
| RL-001 | Route first; only complex claims use the multi-agent path. | FR-002, FR-003, FR-009 | SRC-1 |
| RL-002 | Adjusters own every payout and denial; nothing is released without recorded approval. | FR-014, FR-015 | SRC-1 |
| RL-003 | Uncertain routing defaults to the complex path. | FR-003 | AS-002 |
| RL-004 | Each worker writes only its own state key; the orchestrator merges. | FR-011 | SRC-3 |
| RL-005 | Every handoff states task, inputs and return schema. | FR-010 | SRC-3 |
| RL-006 | Any cap breach or persistent failure sends the claim to the manual queue with its partial work. | FR-018, FR-019, FR-020 | SRC-1, SRC-5 |
| RL-007 | Fraud signals alone never justify a denial recommendation. | FR-012 | AS-008 |
| RL-008 | Validation gates sit between workflow stages. | FR-004, FR-005, FR-013 | SRC-2, SRC-5 |

## 15. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-001 | Complex claims mis-routed to the simple path and under-analysed. | Medium | High | Confidence threshold with complex default; escalation on unclear coverage (FR-003, FR-008) |
| RK-002 | Multi-agent cost overruns. | Medium | Medium | Route first; token budgets; cost reporting (FR-018, FR-022) |
| RK-003 | Compounding errors across steps. | Medium | High | Validation gates and schema checks (FR-004, FR-013) |
| RK-004 | Workers overwrite each other's results. | Low | Medium | One owner per state key (FR-011) |
| RK-005 | Adjusters rubber-stamp recommendations. | Medium | High | Evidence-first approval view; override-rate monitoring (FR-014, FR-022) |
| RK-006 | Fraud signals introduce bias or unfair treatment. | Medium | High | Signals informational only; bias review (FR-012, NFR-012) |
| RK-007 | Legacy system outages stall the pipeline. | Medium | Medium | Retries, checkpoints, manual-queue fallback (FR-017, FR-019) |
| RK-008 | Regulatory claim-handling deadlines missed for claims in the manual queue. | Low | High | Manual-queue monitoring; confirm deadlines (OQ-007) |
| RK-009 | Illustrative outcome figures not achievable for this carrier. | Medium | Medium | Measure baselines first (OQ-008) |

## 16. Traceability Matrix

| Source | Business Req | Functional Req | User Story / AC | NFR |
|---|---|---|---|---|
| SRC-1, SRC-4 | BR-007 | FR-001 | US-001 / AC-001.1, AC-001.2 | NFR-005 |
| SRC-1 | BR-003 | FR-002 | US-001 / AC-002.1 | NFR-002 |
| SRC-1, AS-002, AS-006 | BR-003, BR-004 | FR-003 | US-001 / AC-003.1, AC-003.2 | NFR-002, NFR-003 |
| SRC-1, SRC-2 | BR-001, BR-006 | FR-004 | US-002 / AC-004.1, AC-004.2 | NFR-001 |
| SRC-1, SRC-5 | BR-001, BR-006 | FR-005 | US-002 / AC-005.1 | NFR-001 |
| SRC-1 | BR-005, BR-006 | FR-006 | US-002 / AC-006.1, AC-006.2 | NFR-008 |
| SRC-1, AS-003 | BR-001, BR-002 | FR-007 | US-002 / AC-007.1 | NFR-004 |
| SRC-2, AS-013 | BR-003, BR-008 | FR-008 | US-002 / AC-008.1, AC-008.2 | NFR-005 |
| SRC-1, SRC-3 | BR-001, BR-003 | FR-009 | US-003 / AC-009.1 | NFR-003 |
| SRC-3, SRC-5 | BR-006 | FR-010 | US-003 / AC-010.1, AC-010.2 | NFR-008 |
| SRC-3, SRC-5 | BR-006 | FR-011 | US-003 / AC-011.1 | NFR-008 |
| SRC-1, AS-008 | BR-005, BR-006 | FR-012 | US-003 / AC-012.1, AC-012.2 | NFR-012 |
| SRC-5 | BR-006 | FR-013 | US-003 / AC-013.1 | NFR-008 |
| SRC-1, SRC-4, SRC-5 | BR-005 | FR-014 | US-004 / AC-014.1, AC-014.2 | NFR-009 |
| SRC-1, SRC-5 | BR-005 | FR-015 | US-004 / AC-015.1 | NFR-009 |
| SRC-4 | BR-005, BR-006 | FR-016 | US-004 / AC-016.1 | NFR-006 |
| SRC-1, SRC-4, AS-004 | BR-008 | FR-017 | US-005 / AC-017.1 | NFR-006 |
| SRC-1, SRC-5, AS-005 | BR-004, BR-008 | FR-018 | US-005, US-007 / AC-018.1, AC-018.2 | NFR-007 |
| SRC-5, AS-007 | BR-008 | FR-019 | US-005 / AC-019.1 | NFR-005 |
| SRC-1, SRC-5 | BR-008 | FR-020 | US-005 / AC-020.1 | NFR-005 |
| SRC-1, SRC-5 | BR-004, BR-006 | FR-021 | US-006 / AC-021.1 | NFR-008 |
| SRC-1 | BR-001, BR-002, BR-003, BR-004 | FR-022 | US-007 / AC-022.1 | NFR-001, NFR-002, NFR-003, NFR-004 |

## 17. Open Questions

| ID | Question | Why it matters | Owner | Status |
|---|---|---|---|---|
| OQ-001 | What criteria separate simple from complex claims (line of business, amount, injury, document count, litigation)? | Drives routing accuracy and cost. | Claims ops lead | Open |
| OQ-002 | What exactly does "draft" produce — an internal recommendation, a claimant letter, or both? | Defines draft outputs and approvals. | Claims ops lead | Open |
| OQ-003 | Where should claims the router is unsure about go, and at what confidence threshold? | Trade-off between cost and under-analysis. | Claims ops lead / solution engineer | Open |
| OQ-004 | How are fraud signals handled — SIU referral rules, and may they affect the recommendation? | Regulatory and fairness exposure. | Compliance / SIU | Open |
| OQ-005 | What approval authority limits apply by amount or claim type for adjusters? | Determines who approves which recommendations. | Claims ops manager | Open |
| OQ-006 | What interface does the legacy adapter offer (API, message queue, batch file), and can outcomes be written back? | Intake and write-back design. | Client IT | Open |
| OQ-007 | Which state claim-handling regulations, deadlines and record-retention rules apply? | Compliance targets and retention (AS-009). | Compliance | Open |
| OQ-008 | What are today's triage time and adjuster hours per claim, and is a labelled routing set available? | Needed to measure the illustrative targets. | Claims ops manager | Open |
| OQ-009 | What are average and peak daily claim volumes? | Scalability target (NFR-011). | Claims ops manager | Open |
| OQ-010 | What iteration caps and token budgets per path are acceptable? | Balances completeness and cost. | Solution engineer | Open |
| OQ-011 | Do commercial claims include personal or medical data (e.g. injury claims), and which privacy rules apply? | Privacy and security controls. | Compliance | Open |
| OQ-012 | The source describes an illustrative carrier; is this a training exercise or a real engagement? | Level of compliance detail needed. | Requester | Open |
| OQ-013 | Who approves this requirements document? | Sign-off path. | Client sponsor | Open |
| OQ-014 | Should complex-path workers run as Claude Agent SDK agents inside LangGraph nodes, or as plain model calls? | The module notes both combine; affects tracing and caps. | Solution engineer | Open |

## 18. Glossary

| Term | Definition |
|---|---|
| Triage | Initial assessment of a new claim to decide its path and a recommended action. |
| Router | The step that classifies each claim as simple or complex. |
| Prompt chaining | A fixed sequence of model steps where each output feeds the next, with gates between them. |
| Orchestrator-workers | Pattern where a lead agent splits work at runtime and specialist workers complete it. |
| Handoff | Structured message from orchestrator to worker: task, inputs and return format. |
| Shared state | Typed claim record where each worker owns one key. |
| Checkpointer | Durable store that saves state after every step so runs can pause and resume. |
| interrupt / resume | LangGraph mechanism that pauses a run for human input and resumes on the same thread. |
| Manual queue | Existing human work queue that receives claims automation cannot complete. |
| SIU | Special investigations unit handling suspected fraud. |
| Adjuster | Claims professional who decides payouts and denials. |
