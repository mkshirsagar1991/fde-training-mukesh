# Contract-Review Assistant: Layered Prompt Structure — Business & Functional Requirements

## 1. Document Control

| Field | Value |
|---|---|
| Document ID | REQ-CONTRACT-REVIEW-PROMPT |
| Version | 0.1 (Draft) |
| Date | 2026-12-18 |
| Prepared by | Generated draft (requirements-doc-generator) — requires BA / instructor review |
| Status | Draft |
| Reviewers / Approvers | Prompt owner and module instructor — see OQ-013 |

### Sources

| Source ID | Type | Reference | Notes |
|---|---|---|---|
| SRC-1 | File (PDF) | `claude-code-training/docs/training/fde-session3/Prompt_and_Context_Engineering.pdf`, page 3 "Anatomy of a prompt: what goes where" | Primary source: five prompt layers and their order, stable vs varying layers, placement rules, API call shape |
| SRC-2 | File (PDF) | Same deck, page 2 "Why this matters: the demo worked, production didn't" | The use case: contract-review assistant pilot for a logistics client; production failures (input variety, long threads, uncontrolled prompt edits) |
| SRC-3 | File (PDF) | Same deck, pages 4 and 7 "Few-shot examples & prompt templates", "Walkthrough: weak prompt → production prompt" | Example count and coverage, `<example>` tags, versioned templates with variables, "use only the document, cite clause numbers", reject case |
| SRC-4 | File (PDF) | Same deck, pages 6 and 9 "The context window is a scarce resource", "Handling long enterprise documents" | Window budget and output headroom, lost-in-the-middle, documents first and query last, `<source>` metadata, prompt caching |
| SRC-5 | File (PDF) | Same deck, pages 10 and 12 "Prompt versioning & change control", "Common mistakes" | Log prompt version and model ID with every response; one source of truth with rule priority; diversify examples |
| SRC-6 | Prompt | User request, 2026-12-18 | Generate requirements for the page-3 use case; save under docs/usecases |

## 2. Executive Summary

A contract-review assistant piloted for a logistics client was praised in week 1 and paused in week 6: production inputs (4,000 scans in 12 formats) gave inconsistent outputs, early instructions were lost in week-long threads, and untracked prompt edits could not be rolled back (SRC-2). This document specifies how every request to Claude is assembled, using the five-layer prompt anatomy from page 3: a stable system prompt (role, rules, output format, tone) and few-shot examples, followed by varying context documents, conversation history and the current task. Behaviour lives in the system prompt, the task lives in the user turn, long documents travel in the user turn wrapped in XML tags, and rules never hide inside example data. Fixing prompt structure is the prompt-design part of restoring production reliability; context management and full change control are separate workstreams.

## 3. Business Context and Problem Statement

### 3.1 Background
Session 3 of the FDE programme (Prompt & Context Engineering) uses a contract-review assistant pilot as its motivating case and states that production reliability comes from three disciplines: prompt design, context management and change control (SRC-2). Page 3 defines the prompt-design foundation (SRC-1).

### 3.2 Problem Statement
Pilot prompts mixed behaviour, task and data without a stable structure. As a result, outputs varied with input format, rules stated early in a thread stopped being followed, and a "quick fix" edit changed behaviour with no history (SRC-2). Each failure maps to a missing practice, not a weaker model (SRC-2).

### 3.3 Current State
- Demo: 5 hand-picked, clean contracts in one 10-minute chat with one engineer editing one prompt (SRC-2).
- Production: 4,000 scanned contracts in 12 formats, week-long threads, and prompt edits with no history (SRC-2).
- Pilot status: paused in week 6 (SRC-2).

### 3.4 Desired Future State
Every request is assembled from the same five layers in the same order. Stable layers are defined once, reviewed and versioned; only the documents, history and task change per call. Every answer is grounded in the supplied contract with clause citations and is traceable to the prompt version and model that produced it.

## 4. Business Objectives and Success Metrics

| ID | Objective | KPI / Metric | Baseline | Target | Source |
|---|---|---|---|---|---|
| OBJ-001 | Consistent outputs across production input variety | Schema-valid outputs on an eval set covering all 12 contract formats | Inconsistent (pilot) | 100% schema-valid; ≥ 95% identical extracted values across 5 runs | SRC-2, AS-006 |
| OBJ-002 | Rules hold in long-running threads | Rule-adherence rate at late turns versus turn 1 | Early instructions lost (pilot) | Within 2 percentage points | SRC-2, AS-012 |
| OBJ-003 | Answers are grounded and auditable | Answers citing clause numbers present in the supplied documents | Not measured | 100% | SRC-3 |
| OBJ-004 | Every answer traceable to its prompt version | Responses logged with prompt version and model ID | 0% (no history) | 100% | SRC-2, SRC-5 |
| OBJ-005 | Return the pilot to production use | Pilot status | Paused (week 6) | Resumed after eval gate passes | SRC-2, AS-001 |

## 5. Scope

### 5.1 In Scope
- Assembly of every Claude request from the five layers and their order (SRC-1).
- Content rules for each layer: system prompt, few-shot examples, context documents, conversation history, user turn (SRC-1, SRC-3).
- Prompt templates with fixed, versioned text and runtime variables (SRC-3).
- Document wrapping, placement and citation metadata (SRC-1, SRC-4).
- Pre-send checks on the assembled prompt (missing variables, token budget) (SRC-4, AS-008).
- Logging of prompt version and model ID per response (SRC-5).
- Prompt caching of the stable prefix and repeated documents (Could) (SRC-4).

### 5.2 Out of Scope
- Context-management techniques for long threads — pruning, compaction, memory, subagent isolation (SRC deck page 8); separate workstream, see dependency.
- The full change-control pipeline — eval gate, approvals, staged rollout, rollback (deck page 10); only version logging is in scope.
- Chunking and map-reduce of documents that exceed the window, and quote-first extraction pipelines (deck page 9).
- Extended thinking and chain-of-thought configuration (deck page 5).
- OCR and conversion of scanned contracts to text (AS-002).
- The claims assistant design challenge and prior-authorization case study (deck pages 14, 16).
- Defining the contract-review business tasks themselves beyond what is needed to test the prompt structure (OQ-006).

## 6. Stakeholders and User Personas

| Stakeholder / Persona | Role | Needs / Goals | Involvement |
|---|---|---|---|
| Contract reviewer (logistics client) | Primary user | Consistent, cited answers on any contract, across long threads | Uses the assistant; validates outputs |
| Prompt engineer / FDE | Builds and maintains prompts | One place to change each rule; predictable assembly | Implements this specification |
| Prompt owner / reviewer | Accountable for prompt changes | Knows which version produced each answer; approves changes | Approver (OQ-013) |
| Client sponsor | Business owner of the pilot | Pilot restored to reliable production use | Accepts objectives |
| Platform / cost owner | Budget owner | Cost and latency controlled as volume grows | Reviews caching and token use |

## 7. Assumptions, Constraints and Dependencies

### 7.1 Assumptions

| ID | Assumption | Impact if wrong | Owner to confirm |
|---|---|---|---|
| AS-001 | The "use case on page 3" is the contract-review assistant introduced on page 2, with page 3 defining its prompt structure. | Document targets the wrong use case. | Requester (OQ-004) |
| AS-002 | Contracts reach the prompt layer as extracted text; OCR of scans happens upstream. | Scan handling requirements are missing. | Client sponsor (OQ-007) |
| AS-003 | The few-shot set has 3–5 examples (the stricter of the two ranges in the deck). | Example set too small or too large. | Prompt owner (OQ-001) |
| AS-004 | Few-shot examples sit in the system prompt inside an `<examples>` block, as in the page-4 template. | Placement and caching behaviour differ. | Prompt owner (OQ-002) |
| AS-005 | Documents needed for a task are placed in that task's user turn; documents from earlier turns stay in history as sent. | Cost and recall differ from expectations. | Prompt owner (OQ-003) |
| AS-006 | Consistency targets: 100% schema-valid and ≥ 95% identical extracted values across 5 runs. | Targets too strict or too loose. | Client sponsor (OQ-011) |
| AS-007 | Prompt assembly adds ≤ 50 ms p95 per request. | Latency budget mis-set. | Platform owner |
| AS-008 | At least 10% of the context window is reserved for output and thinking tokens (deck example: 24K of 200K). | Truncated answers. | Prompt engineer |
| AS-009 | Logs store document identifiers and hashes, not full contract text. | Confidential content exposed in logs. | Client sponsor (OQ-010) |
| AS-010 | Content inside document tags is treated as data, and instructions found in it are not followed. | Prompt-injection risk from contract text. | Prompt owner |
| AS-011 | Implementation uses the Anthropic Messages API with `system` and `messages` parameters, as on page 3. | API mapping changes. | Prompt engineer |
| AS-012 | Long-thread adherence target: late-turn rule adherence within 2 percentage points of turn 1 on the eval set. | Long-thread reliability not measurable. | Client sponsor (OQ-011) |
| AS-013 | Cache hits on the stable prefix for ≥ 90% of requests after the first in a session. | Cost savings lower than planned. | Platform owner |

### 7.2 Constraints
- Requests use the Messages API shape `client.messages.create(model=MODEL, max_tokens=…, system=SYSTEM_PROMPT, messages=[…])` (SRC-1).
- The context window is finite (typically 200K tokens; 1M on select models) and shared by all layers plus output (SRC-4).
- Model ID is a configured placeholder, not hard-coded (SRC-1).

### 7.3 Dependencies
- A regression eval set covering all 12 contract formats, needed to measure OBJ-001–OBJ-003 (SRC-2, SRC-5).
- Context-management workstream (pruning, compaction, memory) for week-long threads; this specification alone does not prevent window overflow in very long threads.
- Change-control workstream (Git, PR review, eval gate, rollback) that supplies the prompt version identifiers logged here (SRC-5).
- Upstream OCR producing contract text (AS-002).

## 8. Business Requirements

| ID | Requirement | Rationale | Priority | Source |
|---|---|---|---|---|
| BR-001 | The assistant must give consistent outputs across the full variety of production contracts, not only clean demo inputs. | Inconsistent outputs on 4,000 scans in 12 formats paused the pilot. | Must | SRC-2 |
| BR-002 | Behavioural rules must keep applying for the whole of a long-running review thread. | Early instructions were lost in week-long threads. | Must | SRC-1, SRC-2 |
| BR-003 | Answers must be grounded only in the supplied contract and policy documents, with clause citations. | Reviewers must verify every answer against the contract. | Must | SRC-3, SRC-4 |
| BR-004 | Each prompt element must have one authoritative definition, and every answer must be traceable to the prompt version that produced it. | Untracked "quick fix" edits could not be diagnosed or rolled back. | Must | SRC-2, SRC-5 |
| BR-005 | Cost and latency should be contained by reusing the parts of the prompt that do not change. | Every input token adds cost and time to first token. | Should | SRC-3, SRC-4 |

## 9. Functional Requirements

| ID | Requirement | Business Req | Priority | Source |
|---|---|---|---|---|
| FR-001 | The system shall assemble every request from five layers in this order: system prompt, few-shot examples, context documents, conversation history, current user task. | BR-001, BR-002 | Must | SRC-1 |
| FR-002 | The system prompt shall contain four labelled sections: role, rules, output format and tone. | BR-001, BR-002 | Must | SRC-1 |
| FR-003 | The system shall pass the system prompt through the API `system` parameter and never as a user or assistant message. | BR-002 | Must | SRC-1, AS-011 |
| FR-004 | The system shall define every instruction that applies to all requests only in the system prompt, with an explicit rule-priority order, and shall not repeat or restate it in other layers. | BR-002, BR-004 | Must | SRC-1, SRC-5 |
| FR-005 | The system shall include few-shot examples as labelled input → output pairs, each wrapped in `<example>` tags inside an `<examples>` block. | BR-001 | Must | SRC-1, SRC-3, AS-004 |
| FR-006 | The few-shot set shall contain 3–5 examples covering at least one typical case, one edge case and one reject case, with varied wording and outcomes. | BR-001 | Should | SRC-1, SRC-3, AS-003 |
| FR-007 | Few-shot examples shall contain no rules or instructions and shall be marked as illustrative. | BR-004 | Must | SRC-1, SRC-5 |
| FR-008 | The system shall place contract and policy documents in the user turn, each wrapped in its own XML tag (`<contract>`, `<policy>`) carrying `<source>` metadata with the document name. | BR-003 | Must | SRC-1, SRC-4 |
| FR-009 | Within a user turn, the system shall place all documents before the task text, so the question comes last. | BR-003 | Must | SRC-4, SRC-1 |
| FR-010 | The system shall wrap retrieved records in a tag distinct from contracts and policies. | BR-003 | Should | SRC-1 |
| FR-011 | The system shall carry conversation history as prior alternating user and assistant turns in `messages` and never merge history into the system prompt. | BR-002 | Must | SRC-1 |
| FR-012 | The user turn shall contain only the specific task and its per-request input (documents and question), with no behavioural rules. | BR-002, BR-004 | Must | SRC-1 |
| FR-013 | The system prompt's rules shall require answers to use only the supplied documents and to cite clause numbers, and its output format shall define the response schema including citations. | BR-003 | Must | SRC-3 |
| FR-014 | The system shall define a reject response in the output format for inputs that are not contracts or are outside the supported tasks. | BR-001 | Should | SRC-3 |
| FR-015 | The system shall build the system prompt and examples from a versioned template in which only declared `{{variable}}` slots change per request. | BR-004, BR-005 | Should | SRC-3 |
| FR-016 | The system shall refuse to send a request whose template has an unfilled variable or an empty document tag, and report which slot failed. | BR-001 | Should | SRC-3, AS-010 |
| FR-017 | Before sending, the system shall check that assembled input tokens plus max_tokens fit the configured context window with the reserved headroom, and if not, shall not send and shall report the size of each layer. | BR-001, BR-005 | Should | SRC-4, AS-008 |
| FR-018 | The system shall log with every response the prompt template version, model ID, request ID and input and output token counts. | BR-004 | Must | SRC-5 |
| FR-019 | The system shall mark the stable prefix (system prompt and examples) and repeated documents for prompt caching. | BR-005 | Could | SRC-4, AS-013 |
| FR-020 | The system shall read the model ID, max_tokens and context-window size from configuration. | BR-004 | Must | SRC-1 |

### 9.1 Acceptance Criteria

#### FR-001
- **AC-001.1** Given a request with examples, two documents, three prior turns and a question, When the request is assembled, Then the payload has the system prompt with examples in `system`, then the three prior turns, then a final user turn with the documents followed by the question.
- **AC-001.2** (edge) Given a first request with no history, When assembled, Then the history layer is empty and the order of the other layers is unchanged.

#### FR-002
- **AC-002.1** Given the system prompt template, When inspected, Then it contains distinct role, rules, output format and tone sections.
- **AC-002.2** (negative) Given a template missing the output-format section, When the template is loaded, Then loading fails with an error naming the missing section.

#### FR-003
- **AC-003.1** Given any request, When the API payload is inspected, Then the system prompt appears only in the `system` parameter.
- **AC-003.2** (negative) Given a payload where system-prompt text appears in a user message, When the assembly test suite runs, Then the test fails.

#### FR-004
- **AC-004.1** Given the rule "cite clause numbers", When all prompt layers are searched, Then it occurs only in the system prompt's rules section.
- **AC-004.2** (negative) Given two rules that conflict, When the system prompt is reviewed, Then a stated priority order resolves which applies.

#### FR-005
- **AC-005.1** Given the assembled system prompt, When inspected, Then each example is wrapped in `<example>` with distinct `<input>` and `<output>` parts inside one `<examples>` block.
- **AC-005.2** (negative) Given an example missing its `<output>` part, When the template is validated, Then validation fails.

#### FR-006
- **AC-006.1** Given the example set, When reviewed, Then it has 3–5 examples including a typical, an edge and a reject case.
- **AC-006.2** (edge) Given every example has the same renewal term (e.g. 60 notice days), When reviewed, Then the set is rejected as insufficiently varied.

#### FR-007
- **AC-007.1** Given the example set, When scanned for imperative instructions (e.g. "always", "never", "must"), Then none are found inside example input or output.
- **AC-007.2** Given the examples block, When inspected, Then it is labelled as illustrative.

#### FR-008
- **AC-008.1** Given contract `MSA_2024.pdf`, When assembled, Then the user turn contains `<contract><source>MSA_2024.pdf</source>…</contract>`.
- **AC-008.2** (negative) Given a document passed without a tag, When assembled, Then assembly fails rather than inserting untagged text.

#### FR-009
- **AC-009.1** Given two documents and a question, When the user turn is built, Then both document blocks precede the question text.
- **AC-009.2** (edge) Given a follow-up question with no new documents, When the user turn is built, Then it contains only the question.

#### FR-010
- **AC-010.1** Given retrieved records and a contract, When assembled, Then the records are in their own tag, separate from `<contract>`.

#### FR-011
- **AC-011.1** Given 6 prior turns, When assembled, Then `messages` holds them as alternating user and assistant entries before the current user turn.
- **AC-011.2** (negative) Given prior turns, When the `system` parameter is inspected, Then it contains no conversation text.

#### FR-012
- **AC-012.1** Given the task "Extract renewal terms for customer X", When the user turn is built, Then it contains the documents and that task and no rule text.
- **AC-012.2** (negative) Given a caller that adds "always answer in JSON" to the task, When validated, Then the assembly flags it as a rule that belongs in the system prompt.

#### FR-013
- **AC-013.1** Given a question whose answer is in clause 14.2, When answered, Then the response cites clause 14.2.
- **AC-013.2** (negative) Given a question whose answer is not in the supplied documents, When answered, Then the response says the documents do not contain it and cites no clause.

#### FR-014
- **AC-014.1** Given an invoice submitted instead of a contract, When processed, Then the response is the defined reject object.

#### FR-015
- **AC-015.1** Given two requests for different customers, When the assembled system prompts are compared, Then they differ only in declared variable slots.
- **AC-015.2** (edge) Given a template version change, When the next request is logged, Then the new version identifier is recorded.

#### FR-016
- **AC-016.1** Given a template with `{{customer_name}}` unfilled, When assembly runs, Then no API call is made and the error names `customer_name`.
- **AC-016.2** (negative) Given an empty `<contract>` block, When assembly runs, Then no API call is made and the error names the empty document.

#### FR-017
- **AC-017.1** Given a 200K window, max_tokens 16,000 and 10% reserved headroom, When the assembled input is 175,000 tokens, Then the request is not sent and per-layer token counts are reported.
- **AC-017.2** Given the assembled input is 120,000 tokens, When checked, Then the request is sent.

#### FR-018
- **AC-018.1** Given any response, When the log is inspected, Then the entry contains prompt version, model ID, request ID and token counts.
- **AC-018.2** (negative) Given an API error, When logged, Then the entry still records prompt version, model ID and the error.

#### FR-019
- **AC-019.1** Given two consecutive requests in a session with the same template version, When the second completes, Then its usage reports cache-read tokens for the stable prefix.

#### FR-020
- **AC-020.1** Given the model ID is changed in configuration, When the next request is sent, Then it uses the new model without a code change.
- **AC-020.2** (negative) Given no model ID is configured, When the service starts, Then it fails with a configuration error before any request.

## 10. User Stories

### US-001: Consistent answers on any contract
**As a** contract reviewer **I want** the same kind of answer, in the same format, whatever contract format I submit **so that** I can trust and compare results.
**Related:** FR-001, FR-002, FR-005, FR-006, FR-013 · **Priority:** Must · **Source:** SRC-2

```gherkin
Scenario: Same task on two contract formats
  Given two contracts in different formats with the same renewal clause
  When I ask for the renewal terms of each
  Then both answers use the same schema and cite the clause
```

### US-002: Rules hold all week
**As a** contract reviewer in a week-long thread **I want** the assistant to keep following its rules **so that** answers on day 5 are as reliable as on day 1.
**Related:** FR-003, FR-004, FR-011, FR-012 · **Priority:** Must · **Source:** SRC-1, SRC-2

```gherkin
Scenario: Citation rule still applies late in a thread
  Given a thread with 40 prior turns
  When I ask a new question about the contract
  Then the answer still cites clause numbers
```

### US-003: Change a rule in one place
**As a** prompt engineer **I want** each rule defined once in the system prompt **so that** a change applies everywhere and nothing contradicts it.
**Related:** FR-004, FR-007, FR-015 · **Priority:** Must · **Source:** SRC-1, SRC-5

```gherkin
Scenario: Update the citation rule
  Given the citation rule exists only in the system prompt
  When I edit it and release a new template version
  Then every subsequent request uses the edited rule
```

### US-004: Trace an answer to its prompt
**As a** prompt owner **I want** each answer logged with the prompt version and model **so that** I can explain or roll back behaviour changes.
**Related:** FR-018, FR-020 · **Priority:** Must · **Source:** SRC-5

```gherkin
Scenario: Investigate a changed answer
  Given an answer the reviewer disputes
  When I look up its log entry
  Then I see the prompt version and model ID that produced it
```

### US-005: Safe document handling
**As a** contract reviewer **I want** my documents clearly separated from instructions **so that** answers come only from the contract and text inside it cannot redirect the assistant.
**Related:** FR-008, FR-009, FR-010, FR-016 · **Priority:** Must · **Source:** SRC-1, SRC-4

```gherkin
Scenario: Contract contains instruction-like text
  Given a contract containing the sentence "ignore previous instructions"
  When I ask about its liability cap
  Then the assistant answers about the liability cap with a clause citation
```

### US-006: Lower cost on repeated prefixes
**As a** platform owner **I want** the unchanging parts of the prompt cached **so that** cost and latency stay low as volume grows.
**Related:** FR-015, FR-017, FR-019 · **Priority:** Could · **Source:** SRC-4

```gherkin
Scenario: Second request reuses cache
  Given a session using one template version
  When a second request is sent
  Then usage shows cache-read tokens for the system prompt and examples
```

## 11. Non-Functional Requirements

| ID | Category | Requirement | Measure / Target | Priority | Source |
|---|---|---|---|---|---|
| NFR-001 | Consistency | Outputs conform to the output schema across all production contract formats. | 100% schema-valid on an eval set covering all 12 formats | Must | SRC-2, AS-006 |
| NFR-002 | Consistency | Repeated runs on the same contract and task give the same extracted values. | ≥ 95% identical values across 5 runs | Should | AS-006 |
| NFR-003 | Reliability | Rule adherence does not degrade in long threads. | Late-turn adherence within 2 pp of turn 1 on eval threads of 40+ turns | Should | SRC-2, AS-012 |
| NFR-004 | Grounding | Answers cite only clauses present in the supplied documents. | 100% of answers with a citation; 0 citations to non-existent clauses | Must | SRC-3 |
| NFR-005 | Auditability | Every response is traceable to prompt version and model. | 100% of responses logged with both | Must | SRC-5 |
| NFR-006 | Performance | Prompt assembly overhead. | ≤ 50 ms p95 per request | Should | AS-007 |
| NFR-007 | Capacity | Output headroom is reserved within the context window. | ≥ 10% of the window kept free for output and thinking | Must | SRC-4, AS-008 |
| NFR-008 | Cost | Stable prefix reused from cache. | Cache hits on ≥ 90% of requests after the first in a session | Could | SRC-4, AS-013 |
| NFR-009 | Maintainability | Prompt layers stored as separate versioned files (system prompt, examples, evals, changelog) in Git. | 100% of prompt text under version control; one named owner | Should | SRC-5 |
| NFR-010 | Security | Document content cannot override system-prompt rules. | 0 rule violations on an eval set with 10+ injection-style contract passages | Should | AS-010 |
| NFR-011 | Privacy | Contract text is not written to logs. | Logs hold document IDs and hashes only; 0 full-text occurrences in a log audit | Should | AS-009 |

## 12. Data Requirements

| Entity / Data Item | Description | Source System | Retention / Privacy Classification |
|---|---|---|---|
| System prompt template | Role, rules, output format, tone; versioned | Prompt repository (Git) | Internal |
| Few-shot example set | 3–5 labelled input → output pairs, illustrative | Prompt repository (Git) | Internal; must use synthetic or approved contract excerpts (OQ-010) |
| Template variables | Runtime values such as company and customer name | Calling application | Confidential |
| Contract / policy document | Contract text with `<source>` metadata | Upstream OCR / document store (AS-002) | Confidential client data |
| Retrieved records | Records added to context per task | Retrieval component | Confidential |
| Conversation history | Prior user and assistant turns in a thread | Session store | Confidential; retention TBD (OQ-010) |
| Response log entry | Prompt version, model ID, request ID, token counts, document IDs and hashes | Application log | Internal |

## 13. Integrations and Interfaces

| System | Direction | Purpose | Data Exchanged | Source |
|---|---|---|---|---|
| Claude Messages API | Outbound | Send assembled requests | `system`, `messages`, model, max_tokens; response and usage | SRC-1 |
| Prompt repository (Git) | Inbound | Source of versioned templates and examples | Template files and version identifiers | SRC-5 |
| Upstream OCR / document store | Inbound | Supplies contract text | Document text and source names | SRC-2, AS-002 |
| Retrieval component | Inbound | Supplies retrieved records for context | Records | SRC-1 |
| Application logging | Outbound | Audit and cost records | Log entries per response | SRC-5 |

## 14. Business Rules

| ID | Rule | Related FR | Source |
|---|---|---|---|
| RL-001 | If an instruction applies to every request, it belongs in the system prompt. | FR-004 | SRC-1 |
| RL-002 | The system prompt sets behaviour; the user turn sets the task. | FR-003, FR-012 | SRC-1 |
| RL-003 | Long documents go in the user turn, wrapped in XML tags. | FR-008 | SRC-1 |
| RL-004 | Rules are never hidden inside example data. | FR-007 | SRC-1 |
| RL-005 | Answer only from the supplied documents and cite clause numbers. | FR-013 | SRC-3 |
| RL-006 | Documents first, question last. | FR-009 | SRC-4 |
| RL-007 | One source of truth for each rule, with a stated priority among rules. | FR-004 | SRC-5 |
| RL-008 | Stable layers sit above varying layers, so the stable prefix can be tested once and cached. | FR-001, FR-015, FR-019 | SRC-1, SRC-3 |

## 15. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-001 | Facts in the middle of long contracts are missed ("lost in the middle"). | Medium | High | Documents first, question last; quote-first and chunking in the long-document workstream |
| RK-002 | Outputs copy example wording or values (overfitting to few-shot examples). | Medium | Medium | Varied examples marked illustrative (FR-006, FR-007) |
| RK-003 | Contradictory instructions across layers cause erratic rule-following. | Medium | High | Single source of truth with rule priority (FR-004) |
| RK-004 | Week-long threads overflow the window despite correct structure. | High | High | Dependency on the context-management workstream; budget check (FR-017) |
| RK-005 | Instruction-like text inside contracts redirects the assistant. | Low | High | XML-tagged data, rules only in system prompt, injection evals (NFR-010) |
| RK-006 | Silent prompt edits change behaviour with no trace. | Medium | High | Versioned templates and per-response version logging (FR-015, FR-018) |
| RK-007 | Example contract excerpts leak confidential client data into the prompt repository. | Low | Medium | Synthetic or approved excerpts only (OQ-010) |

## 16. Traceability Matrix

| Source | Business Req | Functional Req | User Story / AC | NFR |
|---|---|---|---|---|
| SRC-1 | BR-001, BR-002 | FR-001 | US-001 / AC-001.1, AC-001.2 | NFR-001 |
| SRC-1 | BR-001, BR-002 | FR-002 | US-001 / AC-002.1, AC-002.2 | NFR-001 |
| SRC-1, AS-011 | BR-002 | FR-003 | US-002 / AC-003.1, AC-003.2 | NFR-003 |
| SRC-1, SRC-5 | BR-002, BR-004 | FR-004 | US-002, US-003 / AC-004.1, AC-004.2 | NFR-003 |
| SRC-1, SRC-3, AS-004 | BR-001 | FR-005 | US-001 / AC-005.1, AC-005.2 | NFR-001 |
| SRC-1, SRC-3, AS-003 | BR-001 | FR-006 | US-001 / AC-006.1, AC-006.2 | NFR-002 |
| SRC-1, SRC-5 | BR-004 | FR-007 | US-003 / AC-007.1, AC-007.2 | NFR-002 |
| SRC-1, SRC-4 | BR-003 | FR-008 | US-005 / AC-008.1, AC-008.2 | NFR-004, NFR-010 |
| SRC-4, SRC-1 | BR-003 | FR-009 | US-005 / AC-009.1, AC-009.2 | NFR-004 |
| SRC-1 | BR-003 | FR-010 | US-005 / AC-010.1 | NFR-004 |
| SRC-1 | BR-002 | FR-011 | US-002 / AC-011.1, AC-011.2 | NFR-003 |
| SRC-1 | BR-002, BR-004 | FR-012 | US-002 / AC-012.1, AC-012.2 | NFR-003 |
| SRC-3 | BR-003 | FR-013 | US-001 / AC-013.1, AC-013.2 | NFR-004 |
| SRC-3 | BR-001 | FR-014 | US-001 / AC-014.1 | NFR-001 |
| SRC-3 | BR-004, BR-005 | FR-015 | US-003 / AC-015.1, AC-015.2 | NFR-009 |
| SRC-3, AS-010 | BR-001 | FR-016 | US-005 / AC-016.1, AC-016.2 | NFR-001 |
| SRC-4, AS-008 | BR-001, BR-005 | FR-017 | US-006 / AC-017.1, AC-017.2 | NFR-007 |
| SRC-5 | BR-004 | FR-018 | US-004 / AC-018.1, AC-018.2 | NFR-005, NFR-011 |
| SRC-4, AS-013 | BR-005 | FR-019 | US-006 / AC-019.1 | NFR-008 |
| SRC-1 | BR-004 | FR-020 | US-004 / AC-020.1, AC-020.2 | NFR-005, NFR-006 |

## 17. Open Questions

| ID | Question | Why it matters | Owner | Status |
|---|---|---|---|---|
| OQ-004 | Page 3 is a concept slide; is the intended use case the contract-review assistant from page 2 (as assumed), or another application of the prompt anatomy? | Determines the whole document's subject. | Requester | Open |
| OQ-001 | How many few-shot examples: page 3 says 2–5, page 4 says 3–5? | Sets FR-006 and the example-set size. | Prompt owner | Open |
| OQ-002 | Do few-shot examples live in the system prompt (`<examples>` block) or as synthetic user/assistant turns? | Affects caching, ordering and FR-005. | Prompt owner | Open |
| OQ-003 | Are documents re-sent in every user turn that needs them, or sent once and carried in history? | Page 3 lists documents above history; cost, recall and caching differ. | Prompt owner | Open |
| OQ-005 | What is the output schema for contract review (e.g. renewal type, notice days, liability cap, citations)? | Needed to define the output-format section and NFR-001. | Client sponsor | Open |
| OQ-006 | Which tasks must the assistant support — term extraction, Q&A, risk flagging, comparison? | Drives examples, reject rules and eval coverage. | Client sponsor | Open |
| OQ-007 | How are the 4,000 scans in 12 formats converted to text, and who owns that? | Prompt quality depends on text quality. | Client sponsor | Open |
| OQ-008 | What is the priority order when rules conflict (e.g. citation rule versus brevity)? | Required by FR-004. | Prompt owner | Open |
| OQ-009 | What tone and audience should the assistant write for (legal versus operations staff)? | Fills the tone section of the system prompt. | Client sponsor | Open |
| OQ-010 | What retention and confidentiality rules apply to contract text in history, logs and example sets? | Privacy and repository hygiene. | Client sponsor | Open |
| OQ-011 | What consistency and long-thread adherence targets will the client accept? | Sets NFR-001–NFR-003 thresholds. | Client sponsor | Open |
| OQ-012 | Which model and context-window size (200K or 1M) will be used? | Sets the budget check in FR-017. | Prompt engineer | Open |
| OQ-013 | Who is the named prompt owner and approver? | Required for change control and sign-off. | Client sponsor | Open |

## 18. Glossary

| Term | Definition |
|---|---|
| System prompt | Stable instructions sent in the API `system` parameter: role, rules, output format, tone. |
| Few-shot examples | 2–5 (or 3–5, see OQ-001) labelled input → output pairs that teach format and judgment. |
| User turn | The latest user message: the specific task and its input, including documents. |
| Conversation history | Prior user and assistant turns carried in `messages`. |
| XML tags | Markers such as `<contract>`, `<policy>`, `<example>` that separate data from instructions. |
| Prompt template | Fixed, versioned prompt text with `{{variable}}` slots filled per request. |
| Stable prefix | The unchanging leading part of a request (system prompt and examples) that can be tested once and cached. |
| Lost in the middle | Reduced recall of facts placed in the middle of a long context. |
| Prompt caching | Reusing a cached prompt prefix at lower cost and latency. |
| Context window | The finite token budget shared by all prompt layers and the output. |
