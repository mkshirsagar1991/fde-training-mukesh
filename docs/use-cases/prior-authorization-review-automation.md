# Prior-Authorization Review Automation — Business & Functional Requirements

## 1. Document Control

| Field | Value |
|---|---|
| Document ID | REQ-PRIOR-AUTH-REVIEW |
| Version | 0.1 (Draft) |
| Date | 2026-12-18 |
| Prepared by | Generated draft (requirements-doc-generator) — requires BA, clinical and compliance review |
| Status | Draft |
| Reviewers / Approvers | Client clinical lead, compliance officer, prompt owner — see OQ-014 |

### Sources

| Source ID | Type | Reference | Notes |
|---|---|---|---|
| SRC-1 | File (PDF) | `claude-code-training/docs/training/fde-session3/Prompt_and_Context_Engineering.pdf`, page 16 "Case study: automating prior-authorization review" | Primary source: client context, inputs, orchestrator/subagent design, decision step, clinician sign-off, prompt registry, outcomes, lessons |
| SRC-2 | File (PDF) | Same deck, page 13 "Decision flow: picking techniques for a new use case" | Regulated, long-document, long-session and multi-step triggers and the techniques each requires |
| SRC-3 | File (PDF) | Same deck, page 5 "Reasoning: chain-of-thought and extended thinking" | Thinking budget limits, cost of thinking, where it helps |
| SRC-4 | File (PDF) | Same deck, pages 6 and 8 "The context window is a scarce resource", "Context management: four techniques" | Window budget and headroom; pruning, compaction, memory, subagent isolation |
| SRC-5 | File (PDF) | Same deck, page 9 "Handling long enterprise documents" | Documents first, quote-first, chunk and map-reduce, `<source>` tags, prompt caching |
| SRC-6 | File (PDF) | Same deck, pages 10 and 12 "Prompt versioning & change control", "Common mistakes" | Git, SemVer, regression evals, named reviewer, staged rollout, rollback, version and model logged per response |
| SRC-7 | File (PDF) | Same deck, pages 3, 4 and 7 (prompt anatomy, few-shot and templates, production prompt walkthrough) | System prompt layers, 3–5 varied examples, templates with variables, "use only the document", unsupported-input response |
| SRC-8 | Prompt | User request, 2026-12-18 | Generate requirements for the page-16 use case; save under docs/usecases |

## 2. Executive Summary

A US client (illustrative in the source) reviews prior-authorization (PA) requests against long payer policy documents and patient records. Today decisions are slow and inconsistent, and the process must satisfy audit rules (SRC-1). The target solution prepares a recommendation for each PA request: an orchestrator with a templated system prompt and few-shot cases delegates to two isolated subagents that extract verbatim quotes — one from the cached payer policy, one from each patient-record document. A decision step applies extended thinking only to borderline cases and produces a recommendation with cited quotes, which a clinician must sign off. Prompts live in a Git-based registry with regression tests and an approval gate, and the prompt version is logged with every decision. Target outcomes are about 60% less review time, higher decision consistency and a 100% version audit trail (SRC-1).

## 3. Business Context and Problem Statement

### 3.1 Background
Prior authorization requires a reviewer to check a requested service against the payer's coverage policy using the patient's clinical records. Policies are long documents and case threads can run for several days (SRC-1, SRC-2). The case study is presented as the module's capstone: every prompt- and context-engineering technique appears in this one design (SRC-1).

### 3.2 Problem Statement
Reviewers spend substantial time locating the relevant policy criteria and the clinical evidence for each case, and different reviewers reach different decisions on similar cases. Decisions must be auditable, so any automation must show its evidence and be traceable to the exact prompt version that produced it (SRC-1).

### 3.3 Current State
Manual review of payer policy PDFs and patient records per PA request; inconsistent decisions; audit obligations (SRC-1). Baseline review time and consistency are not quantified in the source (OQ-004).

### 3.4 Desired Future State
For each complete PA request, the reviewer receives a recommendation in which every policy criterion is matched to verbatim quotes from the policy and the records. Borderline cases get deeper reasoning; clear cases do not. A clinician makes and signs off the determination. Every recommendation is logged with prompt versions and model IDs, and no prompt change reaches production without regression tests and approval.

## 4. Business Objectives and Success Metrics

| ID | Objective | KPI / Metric | Baseline | Target | Source |
|---|---|---|---|---|---|
| OBJ-001 | Reduce reviewer effort | Median clinician review time per PA case | To be measured (OQ-004) | About 60% reduction | SRC-1 |
| OBJ-002 | Increase decision consistency | Agreement of recommendations with a gold-labelled case set; rerun stability | To be measured (OQ-004) | Increase over baseline; ≥ 95% rerun stability | SRC-1, AS-008 |
| OBJ-003 | Full auditability of AI involvement | Decisions logged with prompt version(s) and model ID | n/a | 100% | SRC-1 |
| OBJ-004 | Keep clinicians accountable for determinations | Determinations with a recorded clinician sign-off | n/a | 100% | SRC-1 |
| OBJ-005 | Evidence-based recommendations | Recommendations where every criterion assessment cites verbatim quotes | n/a | 100% | SRC-1 |

## 5. Scope

### 5.1 In Scope
- Intake of a PA case: the PA request, the patient records and the applicable payer policy PDFs (SRC-1).
- Orchestration with a templated system prompt, few-shot cases and compaction for long case threads (SRC-1).
- Quote-first evidence extraction from the policy (cached) and from each patient-record document, in isolated subagents (SRC-1, SRC-4, SRC-5).
- A decision step that uses extended thinking only on borderline cases (SRC-1, SRC-3).
- A recommendation with cited quotes, routed for clinician sign-off (SRC-1).
- A prompt registry: Git versions, regression tests, approval gate, prompt version logged per decision (SRC-1, SRC-6).
- Measurement of review time, consistency and audit coverage (SRC-1).

### 5.2 Out of Scope
- Autonomous determinations: the system never approves or denies a request on its own (SRC-1).
- Provider-facing PA submission portals and electronic PA intake standards (AS-014).
- Communicating determinations to providers or members; the existing utilization-management system does this after sign-off (AS-014).
- Appeals and grievances handling.
- Claims adjudication and payment.
- Authoring or changing payer coverage policies.
- OCR of scanned faxes and records; text extraction happens upstream (AS-006).

## 6. Stakeholders and User Personas

| Stakeholder / Persona | Role | Needs / Goals | Involvement |
|---|---|---|---|
| Clinician reviewer (e.g. UM nurse) | Reviews PA cases and signs off determinations | A recommendation with exact evidence, so decisions are faster and consistent | Primary user |
| Physician reviewer / medical director | Reviews adverse or complex cases | Clear rationale and evidence for borderline and adverse recommendations | User; sign-off authority to confirm (OQ-002) |
| Compliance / audit officer | Ensures regulatory and audit compliance | Reconstruct any decision: inputs, quotes, prompt versions, sign-off | Approver of audit requirements |
| Prompt owner (FDE / AI engineer) | Owns prompts and evals | Safe, gated, reversible prompt changes | Maintains the prompt registry |
| UM operations manager | Runs the review team | Throughput, review time and consistency metrics | Consumer of metrics |
| Client sponsor | Business owner | Outcomes in section 4 | Accepts the solution |

## 7. Assumptions, Constraints and Dependencies

### 7.1 Assumptions

| ID | Assumption | Impact if wrong | Owner to confirm |
|---|---|---|---|
| AS-001 | Although the source calls the client "illustrative", requirements are written for a real implementation. | Over-specification for a training exercise. | Requester (OQ-013) |
| AS-002 | Recommendation outcomes are: recommend approve, recommend deny, or pend for more information. | Outcome set and examples change. | Clinical lead (OQ-001) |
| AS-003 | A clinician signs off every case, and adverse recommendations additionally need a physician reviewer. | Sign-off workflow differs. | Clinical lead (OQ-002) |
| AS-004 | HIPAA applies; PHI is processed only under a business associate agreement with the model provider and hosting vendors. | Legal basis for processing missing. | Compliance (OQ-008) |
| AS-005 | The applicable policy is selected by payer plan, service code and date of service supplied with the PA request. | Wrong policy applied. | Clinical lead (OQ-005) |
| AS-006 | Records and policies arrive as text-extractable documents; scans and faxes are OCR'd upstream. | Evidence extraction fails on images. | Client IT (OQ-006) |
| AS-007 | A case is borderline when any criterion is "insufficient evidence", evidence conflicts, or the decision step flags low confidence. | Thinking used too often or too rarely. | Prompt owner (OQ-003) |
| AS-008 | Consistency: the same case gives the same recommendation in ≥ 95% of 5 reruns. | Consistency target mis-set. | Clinical lead (OQ-004) |
| AS-009 | A recommendation is ready within 10 minutes p95 of a complete case being received. | Review-time target at risk. | Operations manager (OQ-007) |
| AS-010 | Audit records are retained for at least 6 years. | Retention non-compliant. | Compliance (OQ-009) |
| AS-011 | The few-shot set holds 3–5 cases covering approve, deny and pend outcomes, including at least one borderline case. | Examples bias outcomes. | Prompt owner |
| AS-012 | Quotes are verified by exact text match against the source document before display. | Fabricated quotes reach reviewers. | Prompt owner |
| AS-013 | Availability target is 99.5% during UM operating hours. | Operational expectations mismatched. | Operations manager |
| AS-014 | PA intake and determination notifications stay in the client's existing UM system. | Integration scope grows. | Client IT |

### 7.2 Constraints
- Architecture mandated by the case design: an orchestrator with a templated system prompt and few-shot cases; a policy subagent (quote-first, cached document); a records subagent (quote-first per document); a decision step; clinician sign-off (SRC-1).
- Extended thinking only for borderline cases; `budget_tokens` at least 1,024 and below `max_tokens`; thinking tokens are billed as output (SRC-1, SRC-3).
- Regulated use case: versioned prompts, eval gates, approvals and an audit log are required (SRC-2).
- Prompts are managed as code in Git with one owner per prompt and SemVer versioning (SRC-6).
- The context window is finite; headroom must be reserved for output and thinking tokens (SRC-4).

### 7.3 Dependencies
- Access to payer policy documents with their effective dates (SRC-1).
- Access to patient records for the case, via the client's clinical systems (OQ-006).
- Existing UM system for intake, sign-off recording and notifications (AS-014).
- A gold-labelled set of historical PA cases for regression testing and consistency measurement (SRC-6).
- Legal agreements (BAA) and security approval for PHI processing (AS-004).

## 8. Business Requirements

| ID | Requirement | Rationale | Priority | Source |
|---|---|---|---|---|
| BR-001 | The business needs PA review time reduced by about 60% without lowering decision quality. | Stated outcome of the case. | Must | SRC-1 |
| BR-002 | Similar PA cases must receive consistent recommendations regardless of which reviewer handles them. | Inconsistent decisions are a stated problem. | Must | SRC-1 |
| BR-003 | Every recommendation must be backed by verbatim, cited evidence from the payer policy and the patient records. | Quote-first turns decisions into auditable evidence. | Must | SRC-1, SRC-5 |
| BR-004 | A clinician must make and sign off every determination; the AI only recommends. | Clinical accountability and patient safety. | Must | SRC-1 |
| BR-005 | Every AI-assisted decision must be traceable to the prompt versions and models that produced it. | Audit rules; 100% version audit trail outcome. | Must | SRC-1, SRC-2 |
| BR-006 | Prompt changes must be governed like regulated code: tested, approved and reversible. | Regulated domain; prevents silent behaviour changes. | Must | SRC-1, SRC-6 |
| BR-007 | Reasoning cost should be spent only where it improves decisions (borderline cases). | Thinking adds cost and latency with little gain on clear cases. | Should | SRC-1, SRC-3 |
| BR-008 | Multi-day case threads should keep earlier decisions and context without degrading quality. | Long case threads are part of the workload. | Should | SRC-1, SRC-4 |

## 9. Functional Requirements

| ID | Requirement | Business Req | Priority | Source |
|---|---|---|---|---|
| FR-001 | The system shall accept a PA case consisting of the PA request, one or more patient-record documents and the applicable payer policy documents. | BR-001 | Must | SRC-1 |
| FR-002 | The system shall associate each PA request with the payer policy version effective for its plan, service and date of service, and record that version on the case. | BR-003, BR-005 | Must | SRC-1, AS-005 |
| FR-003 | The system shall return a structured "incomplete case" result listing missing inputs when the PA request, records or policy are absent, instead of producing a recommendation. | BR-003 | Must | SRC-7 |
| FR-004 | The orchestrator shall use a templated, versioned system prompt containing role, rules, output schema, citation format and escalation triggers, with per-case values supplied only through template variables. | BR-002, BR-006 | Must | SRC-1, SRC-7 |
| FR-005 | The orchestrator prompt shall include 3–5 few-shot cases covering approve, deny and pend outcomes, wrapped in example tags, containing no rules and marked as illustrative. | BR-002 | Must | SRC-1, SRC-7, AS-011 |
| FR-006 | A policy subagent running in its own context shall extract verbatim quotes of the coverage criteria relevant to the requested service, each with document name and section, before any assessment. | BR-003 | Must | SRC-1, SRC-4, SRC-5 |
| FR-007 | The system shall cache each payer policy document so that later cases using the same policy version reuse it. | BR-001, BR-007 | Should | SRC-1, SRC-5 |
| FR-008 | A records subagent shall process each patient-record document in turn and extract verbatim quotes relevant to each policy criterion, each with document name and location. | BR-003 | Must | SRC-1 |
| FR-009 | Subagents shall return only their extracted quotes, citations and short findings to the orchestrator, not the full documents. | BR-001, BR-008 | Must | SRC-1, SRC-4 |
| FR-010 | In every document-reading prompt, documents shall be placed first, wrapped in document tags with source metadata, and the question placed last. | BR-003 | Must | SRC-5, SRC-7 |
| FR-011 | For documents that do not fit the context budget, the system shall chunk them by section, extract quotes per chunk and merge the results, removing duplicates and flagging conflicts. | BR-003 | Should | SRC-2, SRC-5 |
| FR-012 | The system shall verify every extracted quote by exact text match against its source document and discard or flag any quote that does not match. | BR-003 | Must | AS-012 |
| FR-013 | The decision step shall assess each policy criterion as met, not met or insufficient evidence, citing the supporting quotes for each assessment. | BR-002, BR-003 | Must | SRC-1 |
| FR-014 | The system shall mark a criterion as insufficient evidence when no supporting quote exists and shall not infer facts absent from the records. | BR-003 | Must | SRC-1, SRC-5, SRC-7 |
| FR-015 | The system shall classify each case as clear or borderline using the configured borderline rule and record the classification. | BR-007 | Must | SRC-1, AS-007 |
| FR-016 | The decision step shall use extended thinking only for borderline cases, with a configured thinking budget of at least 1,024 tokens and below max_tokens. | BR-007 | Must | SRC-1, SRC-3 |
| FR-017 | The system shall produce a recommendation (approve, deny or pend for more information) with a short rationale and the cited quotes for every criterion. | BR-001, BR-003 | Must | SRC-1, AS-002 |
| FR-018 | The system shall route every recommendation to a clinician for sign-off and shall not release any determination before sign-off is recorded. | BR-004 | Must | SRC-1 |
| FR-019 | The system shall record the clinician's determination, whether it agrees with or overrides the recommendation, and the reason for any override. | BR-002, BR-004, BR-005 | Must | SRC-1 |
| FR-020 | The system shall route deny recommendations to a physician reviewer for sign-off. | BR-004 | Should | AS-003 |
| FR-021 | For case threads approaching the context limit, the orchestrator shall summarise older turns, keep the most recent turns verbatim, and persist key case decisions outside the context window for later recall. | BR-008 | Should | SRC-1, SRC-4 |
| FR-022 | The system shall log with every recommendation the prompt versions of the orchestrator and both subagents, model IDs, policy version, quotes used, borderline flag, whether thinking was used, token usage and the clinician sign-off. | BR-005 | Must | SRC-1, SRC-6 |
| FR-023 | Prompts shall be stored in a Git-based registry with SemVer versions, one named owner per prompt and a changelog. | BR-006 | Must | SRC-1, SRC-6 |
| FR-024 | No prompt version shall be deployed unless it has passed the regression test set and been approved by a named reviewer. | BR-006 | Must | SRC-1, SRC-6 |
| FR-025 | The system shall support staged rollout of a new prompt version (5% → 50% → 100% of cases) and rollback to the last approved version. | BR-006 | Should | SRC-6 |
| FR-026 | The system shall record per case the time from case ready to clinician sign-off, and report median review time, override rate and rerun consistency. | BR-001, BR-002 | Should | SRC-1 |

### 9.1 Acceptance Criteria

#### FR-001
- **AC-001.1** Given a PA request, 4 record documents and 1 policy PDF, When the case is submitted, Then all 6 inputs are registered on the case.
- **AC-001.2** (edge) Given a case with 12 record documents, When submitted, Then all 12 are registered and queued for the records subagent.

#### FR-002
- **AC-002.1** Given a PA request with plan P, service code S and date of service 2026-11-03, When the policy is resolved, Then the policy version effective on that date is attached and recorded.
- **AC-002.2** (negative) Given no policy version is effective on the date of service, When resolved, Then the case is marked incomplete and no recommendation is produced.

#### FR-003
- **AC-003.1** Given a case without patient records, When processed, Then an "incomplete case" result lists "patient records" as missing.
- **AC-003.2** (negative) Given an uploaded document that is not a PA request, When processed, Then the result is "unsupported input" and no model reasoning is run.

#### FR-004
- **AC-004.1** Given the orchestrator template, When inspected, Then it contains role, rules, output schema, citation format and escalation-trigger sections.
- **AC-004.2** (negative) Given two cases, When their assembled system prompts are compared, Then they differ only in declared template variables.

#### FR-005
- **AC-005.1** Given the example set, When reviewed, Then it has 3–5 cases including approve, deny and pend outcomes and at least one borderline case.
- **AC-005.2** (negative) Given an example containing an instruction ("always deny if…"), When the prompt is validated, Then validation fails.

#### FR-006
- **AC-006.1** Given a 120-page policy and service code S, When the policy subagent runs, Then it returns quotes of the coverage criteria for S, each with document name and section.
- **AC-006.2** (negative) Given a policy that does not cover service S, When the subagent runs, Then it returns "no applicable criteria found" rather than unrelated quotes.

#### FR-007
- **AC-007.1** Given two consecutive cases using the same policy version, When the second case runs, Then token usage shows cache reads for the policy document.

#### FR-008
- **AC-008.1** Given 4 record documents, When the records subagent runs, Then each document is processed and each returned quote names its document and location.
- **AC-008.2** (edge) Given a record document with no relevant content, When processed, Then it returns no quotes and is listed as reviewed.

#### FR-009
- **AC-009.1** Given subagent results, When the orchestrator context is inspected, Then it contains the quotes and findings but not the full policy or record text.

#### FR-010
- **AC-010.1** Given any document-reading request, When the payload is inspected, Then document blocks with source metadata precede the question.

#### FR-011
- **AC-011.1** Given a policy exceeding the context budget, When processed, Then it is split by section, quotes are extracted per chunk, and duplicates are merged into one list.
- **AC-011.2** (edge) Given two chunks yielding contradictory criteria, When merged, Then the conflict is flagged on the case.

#### FR-012
- **AC-012.1** Given a returned quote that exactly matches the source text, When verified, Then it is accepted.
- **AC-012.2** (negative) Given a returned quote with one altered word, When verified, Then it is rejected and flagged for review.

#### FR-013
- **AC-013.1** Given a policy with 3 criteria, When the decision step runs, Then each criterion has a status of met, not met or insufficient evidence, with its quotes.

#### FR-014
- **AC-014.1** Given records with no mention of prior conservative therapy required by a criterion, When assessed, Then that criterion is "insufficient evidence" with no inferred finding.

#### FR-015
- **AC-015.1** Given all criteria met with clear quotes, When classified, Then the case is "clear".
- **AC-015.2** Given one criterion with insufficient evidence, When classified, Then the case is "borderline".

#### FR-016
- **AC-016.1** Given a clear case, When the decision step runs, Then no thinking block is requested.
- **AC-016.2** Given a borderline case and max_tokens 16,000, When the decision step runs, Then thinking is enabled with a budget between 1,024 and 15,999 tokens.
- **AC-016.3** (negative) Given a configured thinking budget of 512, When the service starts, Then it fails configuration validation.

#### FR-017
- **AC-017.1** Given a completed assessment, When the recommendation is produced, Then it contains an outcome, a rationale and quotes for every criterion.
- **AC-017.2** (negative) Given a recommendation missing quotes for any criterion, When validated, Then it is not shown to the reviewer and the case is flagged.

#### FR-018
- **AC-018.1** Given a recommendation, When produced, Then it appears in the clinician's queue with status "awaiting sign-off".
- **AC-018.2** (negative) Given no sign-off is recorded, When any release of the determination is attempted, Then it is blocked.

#### FR-019
- **AC-019.1** Given a clinician overrides "recommend approve" with "deny", When saving, Then a reason is required and stored with the case.

#### FR-020
- **AC-020.1** Given a "recommend deny" outcome, When routed, Then it goes to a physician reviewer's queue.

#### FR-021
- **AC-021.1** Given a case thread nearing the configured context limit, When the next turn is sent, Then older turns are replaced by a summary and the last N turns remain verbatim.
- **AC-021.2** Given a decision recorded on day 1 of a thread, When asked about it on day 3, Then the orchestrator recalls it from persisted case memory.

#### FR-022
- **AC-022.1** Given any recommendation, When its audit record is opened, Then it shows prompt versions for all three prompts, model IDs, policy version, quotes, borderline flag, thinking use, tokens and sign-off.

#### FR-023
- **AC-023.1** Given the prompt registry, When inspected, Then each prompt has a named owner, a SemVer tag and a changelog entry per version.

#### FR-024
- **AC-024.1** Given a new prompt version that fails one regression case, When deployment is attempted, Then it is blocked.
- **AC-024.2** (negative) Given a passing version without reviewer approval, When deployment is attempted, Then it is blocked.

#### FR-025
- **AC-025.1** Given a new approved version, When rolled out, Then it serves 5%, then 50%, then 100% of cases, with each step gated on monitored metrics.
- **AC-025.2** Given a regression detected at 50%, When rollback is triggered, Then all cases return to the last approved version.

#### FR-026
- **AC-026.1** Given a month of signed-off cases, When the report runs, Then it shows median review time, override rate and rerun consistency.

## 10. User Stories

### US-001: Decide faster with evidence in front of me
**As a** clinician reviewer **I want** each PA case to arrive with a recommendation and the exact policy and record quotes for each criterion **so that** I can decide quickly and confidently.
**Related:** FR-006, FR-008, FR-012, FR-013, FR-017 · **Priority:** Must · **Source:** SRC-1

```gherkin
Scenario: Clear case with full evidence
  Given a PA case where every criterion is met in the records
  When I open the case
  Then I see "recommend approve" with quotes for each criterion and their sources
```

### US-002: Stay accountable for the determination
**As a** clinician reviewer **I want** to accept or override the recommendation with a reason **so that** the determination is mine and documented.
**Related:** FR-018, FR-019, FR-020 · **Priority:** Must · **Source:** SRC-1

```gherkin
Scenario: Override a recommendation
  Given a "recommend deny" case
  When I override it to approve and enter my reason
  Then the determination and reason are recorded with my sign-off
```

### US-003: Reconstruct any decision
**As a** compliance officer **I want** to see the inputs, quotes, prompt versions, models and sign-off for any case **so that** I can answer audits completely.
**Related:** FR-002, FR-022, FR-023 · **Priority:** Must · **Source:** SRC-1, SRC-2

```gherkin
Scenario: Audit a past case
  Given a case signed off three months ago
  When I open its audit record
  Then I see the policy version, prompt versions, model IDs, quotes and sign-off
```

### US-004: Change prompts safely
**As a** prompt owner **I want** every prompt change to pass regression tests and approval, roll out in stages, and be reversible **so that** behaviour never changes silently.
**Related:** FR-023, FR-024, FR-025 · **Priority:** Must · **Source:** SRC-1, SRC-6

```gherkin
Scenario: Blocked change
  Given a new prompt version that fails a regression case
  When I try to deploy it
  Then deployment is blocked and the failing case is reported
```

### US-005: Reasoning where it matters
**As a** UM operations manager **I want** deeper reasoning used only on borderline cases **so that** cost and turnaround stay low on routine cases.
**Related:** FR-015, FR-016, FR-007 · **Priority:** Should · **Source:** SRC-1, SRC-3

```gherkin
Scenario: Borderline case gets extended thinking
  Given a case with one criterion lacking evidence
  When the decision step runs
  Then extended thinking is used and the case is marked borderline
```

### US-006: Multi-day case threads
**As a** clinician reviewer working a case over several days **I want** earlier findings and decisions remembered **so that** I do not repeat work.
**Related:** FR-021, FR-009 · **Priority:** Should · **Source:** SRC-1, SRC-4

```gherkin
Scenario: Resume a case on day 3
  Given I requested more records on day 1
  When I return to the case on day 3
  Then the assistant recalls the request and the findings so far
```

### US-007: Track outcomes
**As a** client sponsor **I want** review time, override rate and consistency reported **so that** I can confirm the ~60% time saving and consistency gains.
**Related:** FR-026 · **Priority:** Should · **Source:** SRC-1

```gherkin
Scenario: Monthly outcome report
  Given a month of signed-off cases
  When I open the report
  Then I see median review time versus baseline, override rate and consistency
```

## 11. Non-Functional Requirements

| ID | Category | Requirement | Measure / Target | Priority | Source |
|---|---|---|---|---|---|
| NFR-001 | Efficiency | Clinician review time per case falls against the measured baseline. | About 60% lower median review time | Must | SRC-1 |
| NFR-002 | Consistency | Reruns of the same case produce the same recommendation. | ≥ 95% identical outcomes across 5 reruns on the regression set | Must | SRC-1, AS-008 |
| NFR-003 | Grounding | Every displayed quote exactly matches its source document. | 100% of displayed quotes verified; 0 unverified quotes shown | Must | SRC-1, AS-012 |
| NFR-004 | Auditability | Every recommendation has a complete audit record. | 100% with prompt versions, model IDs, policy version and sign-off | Must | SRC-1 |
| NFR-005 | Compliance | PHI is protected under HIPAA (encryption in transit and at rest, minimum necessary data sent to the model, BAA in place). | 0 PHI processed without BAA; TLS 1.2+ and AES-256 at rest | Must | AS-004 |
| NFR-006 | Security | Only authorised clinicians can sign off; all access is role-based and logged. | 100% of sign-offs by users in an authorised clinical role | Must | SRC-1, AS-003 |
| NFR-007 | Performance | Recommendation turnaround for a complete case. | p95 ≤ 10 minutes from case ready to recommendation | Should | AS-009 |
| NFR-008 | Cost | Thinking used only for borderline cases; policy documents served from cache. | Thinking on ≤ the share of cases classified borderline; cache reads on repeat policy versions | Should | SRC-1, SRC-3, SRC-5 |
| NFR-009 | Capacity | Each context keeps headroom for output and thinking. | ≥ 10% of the window reserved in every orchestrator and subagent call | Should | SRC-4 |
| NFR-010 | Change control | No unapproved or untested prompt reaches production. | 0 production prompt versions without passing regression and named approval | Must | SRC-1, SRC-6 |
| NFR-011 | Retention | Audit records are kept for the required period. | ≥ 6 years, immutable | Must | AS-010 |
| NFR-012 | Availability | Service available during UM operating hours. | 99.5% | Could | AS-013 |
| NFR-013 | Safety monitoring | Override and deny-recommendation rates are monitored by service type to detect drift or bias. | Monthly report; alert when override rate shifts more than 10 percentage points month on month | Should | SRC-6 |

## 12. Data Requirements

| Entity / Data Item | Description | Source System | Retention / Privacy Classification |
|---|---|---|---|
| PA request | Member, plan, requested service code, date of service, requesting provider | Existing UM system | PHI; ≥ 6 years (AS-010) |
| Patient record document | Clinical notes, labs, imaging reports relevant to the request | Client clinical systems (OQ-006) | PHI; minimum necessary |
| Payer policy document | Coverage policy with version and effective dates | Payer policy library | Internal / public policy text |
| Evidence quote | Verbatim text, source document, section or location, verification status | Subagent output | PHI (record quotes) |
| Criterion assessment | Criterion, status (met / not met / insufficient evidence), linked quotes | Decision step | PHI |
| Recommendation | Outcome, rationale, borderline flag, thinking used | Decision step | PHI |
| Clinician determination | Final decision, agree/override, reason, reviewer, timestamp | UM system | PHI; ≥ 6 years |
| Audit record | Prompt versions, model IDs, policy version, tokens, timestamps | Audit log | PHI-linked; immutable, ≥ 6 years |
| Case memory | Key decisions persisted across a multi-day thread | Memory store | PHI; retained for case lifetime (OQ-011) |

## 13. Integrations and Interfaces

| System | Direction | Purpose | Data Exchanged | Source |
|---|---|---|---|---|
| Existing UM system | Both | Case intake, clinician queue, sign-off, determination release | PA request in; recommendation out; determination back | AS-014 |
| Client clinical systems / EHR | Inbound | Patient records for the case | Record documents | SRC-1, OQ-006 |
| Payer policy library | Inbound | Policy documents and effective dates | Policy PDFs and metadata | SRC-1 |
| Claude Messages API | Outbound | Orchestrator, subagents, decision step | Prompts, documents, quotes; responses, thinking, usage | SRC-1 |
| Prompt registry (Git) | Inbound | Approved, versioned prompts | Prompt files, SemVer tags | SRC-1, SRC-6 |
| Audit log store | Outbound | Immutable per-decision records | Audit records | SRC-1 |
| Memory store | Both | Persist case decisions across sessions | Case memory entries | SRC-4 |

## 14. Business Rules

| ID | Rule | Related FR | Source |
|---|---|---|---|
| RL-001 | The AI produces recommendations only; a clinician makes every determination. | FR-018, FR-019 | SRC-1 |
| RL-002 | Every criterion assessment cites verbatim quotes from the policy and records. | FR-013, FR-017 | SRC-1 |
| RL-003 | No supporting quote means "insufficient evidence"; facts are never inferred. | FR-014 | SRC-1, SRC-5 |
| RL-004 | Extended thinking is used only on borderline cases. | FR-015, FR-016 | SRC-1 |
| RL-005 | No prompt version is deployed without passing regression tests and named approval. | FR-024 | SRC-1, SRC-6 |
| RL-006 | Prompt versions and model IDs are logged with every decision. | FR-022 | SRC-1 |
| RL-007 | The policy version effective on the date of service applies. | FR-002 | AS-005 |
| RL-008 | Deny recommendations require physician sign-off. | FR-020 | AS-003 |
| RL-009 | Rules live in the system prompt, never inside example cases. | FR-005 | SRC-7 |

## 15. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-001 | Fabricated or altered quotes mislead reviewers. | Medium | High | Exact-match verification (FR-012); unverified quotes never shown |
| RK-002 | Automation bias: clinicians accept recommendations without review. | Medium | High | Evidence-first display, override tracking, sampling audits (NFR-013) |
| RK-003 | Wrong policy version applied to a case. | Low | High | Date-of-service policy resolution and logging (FR-002) |
| RK-004 | Relevant criteria in the middle of 100+ page policies are missed. | Medium | High | Documents first, quote-first, chunk and merge (FR-010, FR-011) |
| RK-005 | Compaction drops a detail needed later in a long case thread. | Medium | Medium | Persist key decisions in case memory (FR-021) |
| RK-006 | PHI exposure through logs, caches or vendors. | Low | High | BAA, minimum necessary, encryption, access control (NFR-005, NFR-006) |
| RK-007 | Recommendations drift or show bias across service types or populations. | Medium | High | Regression gate, monitoring of override and deny rates (FR-024, NFR-013) |
| RK-008 | Borderline rule mis-set: too many cases use thinking (cost) or too few (quality). | Medium | Medium | Tune with eval results; report thinking share (NFR-008) |
| RK-009 | Regulatory turnaround deadlines are missed. | Low | High | Turnaround monitoring; confirm deadlines (OQ-007) |

## 16. Traceability Matrix

| Source | Business Req | Functional Req | User Story / AC | NFR |
|---|---|---|---|---|
| SRC-1 | BR-001 | FR-001 | US-001 / AC-001.1, AC-001.2 | NFR-001 |
| SRC-1, AS-005 | BR-003, BR-005 | FR-002 | US-003 / AC-002.1, AC-002.2 | NFR-004 |
| SRC-7 | BR-003 | FR-003 | US-001 / AC-003.1, AC-003.2 | NFR-003 |
| SRC-1, SRC-7 | BR-002, BR-006 | FR-004 | US-004 / AC-004.1, AC-004.2 | NFR-002 |
| SRC-1, SRC-7, AS-011 | BR-002 | FR-005 | US-004 / AC-005.1, AC-005.2 | NFR-002 |
| SRC-1, SRC-4, SRC-5 | BR-003 | FR-006 | US-001 / AC-006.1, AC-006.2 | NFR-003 |
| SRC-1, SRC-5 | BR-001, BR-007 | FR-007 | US-005 / AC-007.1 | NFR-008 |
| SRC-1 | BR-003 | FR-008 | US-001 / AC-008.1, AC-008.2 | NFR-003 |
| SRC-1, SRC-4 | BR-001, BR-008 | FR-009 | US-006 / AC-009.1 | NFR-009 |
| SRC-5, SRC-7 | BR-003 | FR-010 | US-001 / AC-010.1 | NFR-003 |
| SRC-2, SRC-5 | BR-003 | FR-011 | US-001 / AC-011.1, AC-011.2 | NFR-003 |
| AS-012 | BR-003 | FR-012 | US-001 / AC-012.1, AC-012.2 | NFR-003 |
| SRC-1 | BR-002, BR-003 | FR-013 | US-001 / AC-013.1 | NFR-002 |
| SRC-1, SRC-5, SRC-7 | BR-003 | FR-014 | US-001 / AC-014.1 | NFR-003 |
| SRC-1, AS-007 | BR-007 | FR-015 | US-005 / AC-015.1, AC-015.2 | NFR-008 |
| SRC-1, SRC-3 | BR-007 | FR-016 | US-005 / AC-016.1–AC-016.3 | NFR-008 |
| SRC-1, AS-002 | BR-001, BR-003 | FR-017 | US-001 / AC-017.1, AC-017.2 | NFR-001, NFR-007 |
| SRC-1 | BR-004 | FR-018 | US-002 / AC-018.1, AC-018.2 | NFR-006 |
| SRC-1 | BR-002, BR-004, BR-005 | FR-019 | US-002 / AC-019.1 | NFR-013 |
| AS-003 | BR-004 | FR-020 | US-002 / AC-020.1 | NFR-006 |
| SRC-1, SRC-4 | BR-008 | FR-021 | US-006 / AC-021.1, AC-021.2 | NFR-009 |
| SRC-1, SRC-6 | BR-005 | FR-022 | US-003 / AC-022.1 | NFR-004, NFR-011 |
| SRC-1, SRC-6 | BR-006 | FR-023 | US-004 / AC-023.1 | NFR-010 |
| SRC-1, SRC-6 | BR-006 | FR-024 | US-004 / AC-024.1, AC-024.2 | NFR-010 |
| SRC-6 | BR-006 | FR-025 | US-004 / AC-025.1, AC-025.2 | NFR-010 |
| SRC-1 | BR-001, BR-002 | FR-026 | US-007 / AC-026.1 | NFR-001, NFR-002, NFR-013 |
| SRC-2 | BR-005, BR-006 | FR-022, FR-024 | US-003, US-004 | NFR-005, NFR-012 |

## 17. Open Questions

| ID | Question | Why it matters | Owner | Status |
|---|---|---|---|---|
| OQ-001 | Which recommendation outcomes are allowed — may the AI recommend deny, or only approve and pend? | Shapes outcomes, examples and risk profile. | Clinical lead | Open |
| OQ-002 | Who may sign off which outcomes — any clinician, or a physician / medical director for adverse determinations? | Sets sign-off routing (FR-018, FR-020). | Clinical lead / compliance | Open |
| OQ-003 | What exactly makes a case borderline? | Drives when thinking is used and its cost. | Prompt owner / clinical lead | Open |
| OQ-004 | What are today's baseline review time and consistency, and how are they measured? | Needed to prove the ~60% and consistency outcomes. | Operations manager | Open |
| OQ-005 | How is the applicable payer policy and version selected for a request? | Wrong policy invalidates the recommendation. | Clinical lead | Open |
| OQ-006 | In what formats do patient records arrive (FHIR, CDA, PDF, fax), and from which systems? | Determines intake and OCR scope. | Client IT | Open |
| OQ-007 | Which regulatory decision timeframes apply (e.g. expedited versus standard requests)? | Sets turnaround targets (NFR-007). | Compliance | Open |
| OQ-008 | Is a BAA in place with the model provider and hosting vendors, and are there data-residency requirements? | Legal basis for PHI processing. | Compliance | Open |
| OQ-009 | What is the required retention period for audit records? | NFR-011 target. | Compliance | Open |
| OQ-010 | What does the regression set contain (cases, outcomes, edge cases), and what pass threshold gates approval? | Defines FR-024's gate. | Prompt owner / clinical lead | Open |
| OQ-011 | What must case memory retain across days, where is it stored, and for how long? | Privacy and recall behaviour (FR-021). | Prompt owner / compliance | Open |
| OQ-012 | What is the expected case volume per day? | Affects cost, caching and model choice. | Operations manager | Open |
| OQ-013 | The source describes an illustrative client; is this document for a training exercise or a real engagement? | Determines how much compliance detail is required. | Requester | Open |
| OQ-014 | Who approves this requirements document and owns the prompt registry? | Sign-off and change-control ownership. | Client sponsor | Open |

## 18. Glossary

| Term | Definition |
|---|---|
| Prior authorization (PA) | Payer approval required before a service is provided, decided against coverage policy criteria. |
| Payer policy | The insurer's coverage document stating criteria a service must meet. |
| UM | Utilization management — the function that reviews PA requests. |
| Orchestrator | The coordinating prompt that receives the case, delegates to subagents and assembles the recommendation. |
| Subagent | A model call with its own fresh context that performs one subtask and returns only its results. |
| Quote-first | Extract verbatim evidence before drawing any conclusion, so conclusions are traceable. |
| Borderline case | A case with missing, conflicting or low-confidence evidence on at least one criterion. |
| Extended thinking | Native reasoning blocks produced before the final answer, capped by budget_tokens. |
| Compaction | Summarising older conversation turns while keeping recent turns verbatim. |
| Prompt registry | Git repository of versioned prompts with regression tests and an approval gate. |
| PHI | Protected health information. |
| BAA | Business associate agreement required for vendors handling PHI under HIPAA. |
