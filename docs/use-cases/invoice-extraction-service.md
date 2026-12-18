# Invoice Extraction Service — Business & Functional Requirements

## 1. Document Control

| Field | Value |
|---|---|
| Document ID | REQ-INVOICE-EXTRACTION |
| Version | 0.1 (Draft) |
| Date | 2026-12-18 |
| Prepared by | Generated draft (requirements-doc-generator) — requires BA / instructor review |
| Status | Draft |
| Reviewers / Approvers | Session instructor; project pair (team of 2) — see OQ-013 |

### Sources

| Source ID | Type | Reference | Notes |
|---|---|---|---|
| SRC-1 | File (PDF) | `claude-code-training/docs/training/fde-session2/FDE_Session_2_-_LLM_Fundamentals_and_Claude_API.pdf`, page 21 "Project: invoice extraction service" | Primary source: input set, 6 build steps, done-when criteria, stretch goals, team/time constraints |
| SRC-2 | File (PDF) | Same deck, pages 17–19 "Getting JSON reliably", "Validate everything", "Defensive parsing checklist" | Tool schema, forced tool call, Pydantic model and totals rules, retry-once and human-review flow, normalisation rules |
| SRC-3 | File (PDF) | Same deck, page 20 "Three levers for cost" | Prompt caching, Batches API, right-sizing; worked example of 50,000 invoices/month |
| SRC-4 | File (PDF) | Same deck, pages 2, 4–7, 9–15 | Session outcome, tokens and context, sampling/temperature, "LLM output is untrusted", model tiers, Messages API request/response, vision |
| SRC-5 | File (PDF) | Same deck, page 22 "Review & next session" | Key takeaways and assignment (add 5 more test invoices) |
| SRC-6 | Prompt | User request, 2026-12-18 | Generate requirements for the page-21 use case; save under docs/usecases |

## 2. Executive Summary

Accounts-payable teams key supplier invoice data by hand, which is slow and error-prone. This service reads supplier invoices delivered as PDFs or scanned images, uses Claude to extract structured invoice data through a forced tool call, and treats that output as untrusted until it passes schema and business-rule validation. An invoice that fails validation gets one retry with the errors fed back; a second failure is routed to a `needs_review` output for a human. Token usage and cost are logged per invoice and summarised per run. The first release is a 70-minute pair-built project over 10 sample invoices (2 with deliberate errors). Success is 8 invoices extracted correctly, 2 flagged for review, and a printed cost summary. Stretch goals extend it toward production scale (FastAPI endpoint, prompt caching, Batches API).

## 3. Business Context and Problem Statement

### 3.1 Background
The project is the hands-on build of FDE Cohort Session 2 (LLM Fundamentals & the Claude API). The session's stated outcome is "a working service that reads a supplier invoice and returns validated, structured data" (SRC-4, p2). The deck uses invoice processing as its running enterprise example, including a 50,000-invoice-per-month cost scenario (SRC-3).

### 3.2 Problem Statement
Invoice data must reach downstream finance systems accurately. LLM output is probabilistic: the same input can produce different outputs, and output that "looks right" may be wrong (SRC-4, p6–7). Extraction must therefore be made reliable through schema enforcement, validation, bounded retry, human review of failures, and cost measurement from day one (SRC-5).

### 3.3 Current State
Not described in the sources. Assumed to be manual keying of invoice fields by accounts-payable staff (AS-012).

### 3.4 Desired Future State
Invoices are dropped into the service; valid ones produce validated structured records automatically; invalid or unreadable ones land in a review queue with the reason and raw model response; every run reports token usage and cost.

## 4. Business Objectives and Success Metrics

| ID | Objective | KPI / Metric | Baseline | Target | Source |
|---|---|---|---|---|---|
| OBJ-001 | Extract valid invoices correctly | Valid invoices whose extracted fields all match the expected values | n/a | 8 of 8 in the sample set | SRC-1 |
| OBJ-002 | Catch erroneous invoices instead of passing them downstream | Seeded-error invoices routed to needs_review | n/a | 2 of 2 (bad totals, missing PO) | SRC-1 |
| OBJ-003 | Make cost visible from day one | Cost summary printed per run; share of model calls with logged token usage | n/a | 1 summary per run; 100% of calls logged | SRC-1, SRC-5 |
| OBJ-004 | Deliver within the session | Working build demoable | n/a | Demo at the 60-minute mark; complete within 70 minutes | SRC-1 |
| OBJ-005 | Generalise beyond the provided samples | Additional team-authored test invoices processed with correct outcome | n/a | 5 more invoices (assignment) | SRC-5 |

## 5. Scope

### 5.1 In Scope
- Ingesting supplier invoices as PDFs and scanned images (SRC-1).
- Extraction of header fields and line items via a forced tool call (SRC-1, SRC-2).
- Schema and business-rule validation with Pydantic (SRC-1, SRC-2).
- One retry with validation-error feedback; routing of second failures to `needs_review` (SRC-1, SRC-2).
- Per-invoice token and cost logging and a run-level cost summary (SRC-1).
- Stretch (Could): FastAPI endpoint, prompt caching of the system prompt, Batches API processing (SRC-1, SRC-3).

### 5.2 Out of Scope
- Posting to an ERP, approving or paying invoices; payments require a human in the loop (SRC-4, p7).
- Matching invoices against purchase-order or receipt data (three-way match); the deck positions PO-vs-invoice reasoning as a separate task (SRC-4, p11).
- Contract interpretation (SRC-4, p11).
- A reviewer user interface for the `needs_review` queue; output files are sufficient for this release (AS-005).
- Streaming responses and extended thinking (batch job; SRC-4, p15).
- Production deployment, authentication and multi-tenant operation of the stretch API (AS-013).
- Supplier-invoice exception-handling prompt improvement — that is the next session's exercise (SRC-5).

## 6. Stakeholders and User Personas

| Stakeholder / Persona | Role | Needs / Goals | Involvement |
|---|---|---|---|
| Accounts-payable clerk | Consumer of extracted data | Accurate structured invoice data without manual keying | End user (persona) |
| Accounts-payable reviewer | Handles exceptions | Clear reason and raw response for each flagged invoice | End user of needs_review output |
| Finance / platform owner | Budget owner | Cost per invoice and projected cost at volume | Reviews cost summary |
| FDE trainee pair | Builders | Clear, testable build steps achievable in 70 minutes | Implements and demos |
| Session instructor | Assessor | Objective done-when criteria to evaluate demos | Approver of this document |
| Integration developer | Downstream consumer (stretch) | Stable API contract for invoice extraction | Uses FastAPI endpoint |

## 7. Assumptions, Constraints and Dependencies

### 7.1 Assumptions

| ID | Assumption | Impact if wrong | Owner to confirm |
|---|---|---|---|
| AS-001 | The service runs as a batch command over a local input folder containing the 10 sample invoices. | Ingestion design changes (e.g. upload or queue). | Instructor |
| AS-002 | Scans are PNG or JPEG images; PDFs may be text-based or scanned. | Additional formats (TIFF, HEIC) need conversion. | Instructor |
| AS-003 | A missing PO number is a business-rule failure (routes to review), although the extraction schema allows `po_number` to be null. | The "missing PO" sample would pass, breaking OBJ-002. | Instructor (OQ-001) |
| AS-004 | Totals tolerance is 0.01 in the invoice currency. | False flags or missed errors on rounding. | Instructor (OQ-002) |
| AS-005 | Outputs are JSON files: one per valid invoice in `output/extracted/`, one per failure in `output/needs_review/` containing raw response and errors. | Downstream consumers expect another format. | Instructor (OQ-004) |
| AS-006 | Token prices are configured per million tokens (input, output, cache read, cache write) in USD from docs.claude.com. | Cost figures wrong or in the wrong currency. | Finance owner (OQ-006) |
| AS-007 | Processing time target is p95 ≤ 60 s per invoice including one retry, so 10 invoices finish well inside the session. | Demo at 60 minutes at risk. | Instructor |
| AS-008 | Logs and raw responses are stored locally for the duration of the exercise only. | Retention or privacy obligations unmet. | Instructor (OQ-010) |
| AS-009 | Ambiguous dates (e.g. 03/04/2025) without a determinable locale fail validation rather than being guessed. | Valid invoices may be flagged unnecessarily. | Instructor (OQ-007) |
| AS-010 | The single retry applies to validation failures; transient API errors (rate limit, 5xx) are retried separately by the SDK and do not consume it. | Retry budget semantics differ. | Instructor (OQ-009) |
| AS-011 | Each invoice has one currency and one tax total. | Schema cannot represent multi-rate tax. | Instructor (OQ-011) |
| AS-012 | Current state is manual keying by AP staff. | Business case framing changes. | Finance owner |
| AS-013 | The stretch FastAPI endpoint is a local demo without authentication. | Security requirements needed before any shared use. | Instructor |
| AS-014 | Correctness is judged against an expected-values answer key for the sample invoices. | OBJ-001 cannot be measured objectively. | Instructor (OQ-003) |

### 7.2 Constraints
- Built by teams of 2 within 70 minutes; two pairs demo at the 60-minute mark (SRC-1).
- Uses the Claude Messages API with vision for scans and a forced tool call for structured output (SRC-1, SRC-2).
- Validation uses Pydantic plus business rules (SRC-1, SRC-2); implies a Python implementation.
- Model ID comes from configuration, not hard-coded; current models and pricing are checked at docs.claude.com (SRC-4, p9, p13).
- The API key is read from the `ANTHROPIC_API_KEY` environment variable (SRC-4, p13).

### 7.3 Dependencies
- Anthropic API access and a valid API key.
- The 10-invoice sample set (8 valid, 2 seeded errors) and its expected values, provided by the session (SRC-1).
- Current per-token prices from docs.claude.com for the cost calculation (SRC-3).

## 8. Business Requirements

| ID | Requirement | Rationale | Priority | Source |
|---|---|---|---|---|
| BR-001 | The business needs supplier invoice data (PDF and scanned) captured as structured records without manual keying. | Core purpose of the service. | Must | SRC-1, SRC-4 |
| BR-002 | Only validated invoice data may be released downstream; model output is treated as untrusted input. | LLM output is probabilistic and can look right while being wrong. | Must | SRC-2, SRC-4, SRC-5 |
| BR-003 | Invoices that cannot be validated must be routed to a human for review with the reason, never silently dropped or passed. | Financial data errors are costly; humans handle exceptions. | Must | SRC-1, SRC-2 |
| BR-004 | Token usage and cost must be measurable per invoice and per run from day one. | Cost is driven by tokens; it must be known before scaling. | Must | SRC-1, SRC-5 |
| BR-005 | The solution should be operable cost-efficiently at enterprise volume (order of 50,000 invoices per month). | Repeated system prompt is a large share of input tokens at volume. | Could | SRC-3 |
| BR-006 | Extraction should be consumable by other systems through an API. | Enables integration into AP workflows. | Could | SRC-1 |

## 9. Functional Requirements

| ID | Requirement | Business Req | Priority | Source |
|---|---|---|---|---|
| FR-001 | The system shall process every PDF, PNG and JPEG file in the configured input folder, one invoice per file. | BR-001 | Must | SRC-1, AS-001, AS-002 |
| FR-002 | The system shall send PDFs to Claude as document content blocks and scanned images as base64 image content blocks, with the extraction instructions in the same message. | BR-001 | Must | SRC-1, SRC-4 |
| FR-003 | The system shall obtain extraction output only through a forced tool call (`tool_choice` set to the `record_invoice` tool) and read the result from the `tool_use` block's input, selecting blocks by type rather than position. | BR-001, BR-002 | Must | SRC-1, SRC-2, SRC-4 |
| FR-004 | The `record_invoice` tool schema shall define vendor_name, invoice_number, invoice_date, po_number, currency, subtotal, tax, total and line_items (description, quantity, unit_price, amount), with vendor_name, invoice_number and total required. | BR-001 | Must | SRC-2 |
| FR-005 | The system shall instruct the model to return null for any field not present on the invoice and never to infer a value. | BR-002 | Must | SRC-2 |
| FR-006 | The system shall validate every tool result against a Pydantic model mirroring the tool schema, including types (date, decimal amounts). | BR-002 | Must | SRC-1, SRC-2 |
| FR-007 | The system shall reject an invoice where the sum of line-item amounts differs from subtotal, or subtotal plus tax differs from total, by more than the configured tolerance. | BR-002 | Must | SRC-2, AS-004 |
| FR-008 | The system shall reject an invoice whose po_number is null or empty. | BR-002, BR-003 | Must | SRC-1, AS-003 |
| FR-009 | The system shall normalise invoice_date to ISO 8601 and currency to an ISO 4217 code, and reject values that cannot be normalised unambiguously. | BR-002 | Must | SRC-2, AS-009 |
| FR-010 | On the first validation failure, the system shall retry exactly once, returning the validation errors to the model as a tool_result with is_error set to true. | BR-002 | Must | SRC-1, SRC-2 |
| FR-011 | After a second validation failure, the system shall write the invoice to the needs_review output with the file name, validation errors, raw model response and request IDs. | BR-003 | Must | SRC-1, SRC-2, AS-005 |
| FR-012 | The system shall write each validated invoice as a JSON record to the extracted output. | BR-001 | Must | SRC-1, AS-005 |
| FR-013 | The system shall treat a response with stop_reason max_tokens as a failed attempt (truncated output) subject to the same retry and review flow. | BR-002, BR-003 | Should | SRC-4 |
| FR-014 | The system shall log for every model call the invoice file, attempt number, model ID, request ID, stop_reason, input_tokens, output_tokens and cache token counts. | BR-004 | Must | SRC-1, SRC-2, SRC-4 |
| FR-015 | The system shall compute the cost of each invoice from its logged token usage and the configured per-million-token prices. | BR-004 | Must | SRC-1, SRC-3, AS-006 |
| FR-016 | At the end of each run the system shall print a cost summary: invoices processed, extracted count, needs_review count, total input and output tokens, total cost and average cost per invoice. | BR-004 | Must | SRC-1 |
| FR-017 | The system shall read the model ID, token prices, totals tolerance, input folder and output folders from configuration. | BR-004, BR-005 | Must | SRC-4, AS-004, AS-006 |
| FR-018 | The system shall call the model with the lowest-variability sampling settings the chosen model supports for extraction. | BR-002 | Should | SRC-4 |
| FR-019 | The system shall mark the system prompt for prompt caching and report cache read and write tokens separately in the cost summary. | BR-005 | Could | SRC-1, SRC-3 |
| FR-020 | The system shall offer a mode that submits all invoices through the Message Batches API and applies the same validation, retry and review flow to the results. | BR-005 | Could | SRC-1, SRC-3 |
| FR-021 | The system shall expose a FastAPI endpoint that accepts one invoice file and returns either the validated invoice record or a needs_review result with errors. | BR-006 | Could | SRC-1, AS-013 |

### 9.1 Acceptance Criteria

#### FR-001
- **AC-001.1** Given an input folder with 6 PDFs and 4 PNG/JPEG scans, When the run starts, Then all 10 files are processed and each appears exactly once in extracted or needs_review.
- **AC-001.2** (edge) Given the input folder also contains `notes.txt`, When the run starts, Then that file is skipped and listed as skipped in the run log.

#### FR-002
- **AC-002.1** Given a scanned JPEG invoice, When it is sent, Then the request contains one image content block and one text block with the instructions.
- **AC-002.2** (negative) Given a corrupt PDF that cannot be read, When it is processed, Then no model call is made and the file is written to needs_review with the error "unreadable file".

#### FR-003
- **AC-003.1** Given any invoice, When the request is sent, Then tool_choice names `record_invoice` and the extracted data is taken from the content block of type tool_use.
- **AC-003.2** (edge) Given a response whose first content block is not tool_use, When it is parsed, Then the parser still finds the tool_use block by type.

#### FR-004
- **AC-004.1** Given the tool definition, When inspected, Then it contains all listed fields and `required` equals vendor_name, invoice_number, total.
- **AC-004.2** (negative) Given a tool result without invoice_number, When validated, Then validation fails with a missing-field error.

#### FR-005
- **AC-005.1** Given an invoice with no invoice date printed, When extracted, Then invoice_date is null rather than an invented date.
- **AC-005.2** (negative) Given the system prompt, When reviewed, Then it explicitly instructs "return null if not found; never guess".

#### FR-006
- **AC-006.1** Given a tool result with total "1,250.00 EUR" as text, When validated, Then a type error is raised and the attempt counts as failed.
- **AC-006.2** Given a tool result where every field has the correct type, When validated, Then a typed Invoice object is produced.

#### FR-007
- **AC-007.1** Given line amounts 100.00 + 50.00, subtotal 150.00, tax 30.00, total 180.00, When validated, Then the totals rules pass.
- **AC-007.2** (negative) Given the seeded "bad totals" invoice where subtotal + tax ≠ total, When validated twice, Then it is routed to needs_review with the error "subtotal + tax does not equal total".
- **AC-007.3** (edge) Given a 0.004 rounding difference and tolerance 0.01, When validated, Then the rule passes.

#### FR-008
- **AC-008.1** Given the seeded "missing PO" invoice, When validated after the retry, Then it is in needs_review with a "po_number missing" error.
- **AC-008.2** Given an invoice with PO-4471, When validated, Then the PO rule passes.

#### FR-009
- **AC-009.1** Given an invoice dated "18 Dec 2026" in euros, When normalised, Then invoice_date is 2026-12-18 and currency is EUR.
- **AC-009.2** (negative) Given a date "03/04/2025" with no determinable locale, When normalised, Then validation fails with an "ambiguous date" error.

#### FR-010
- **AC-010.1** Given a first attempt that fails validation, When retried, Then exactly one further model call is made, containing a tool_result with is_error true and the error text.
- **AC-010.2** (edge) Given a first attempt that fails and a retry that passes, When the run completes, Then the invoice is in extracted and the log shows 2 attempts.

#### FR-011
- **AC-011.1** Given an invoice failing both attempts, When processing ends, Then its needs_review record contains the file name, all validation errors, the raw response of each attempt and the request IDs.
- **AC-011.2** (negative) Given an invoice failing both attempts, When processing ends, Then no record for it exists in extracted and no third model call was made.

#### FR-012
- **AC-012.1** Given a valid invoice, When processing ends, Then a JSON file named after the source file exists in extracted and re-validates against the Pydantic model.

#### FR-013
- **AC-013.1** Given a response with stop_reason max_tokens, When handled, Then it counts as a failed attempt and triggers the retry flow.

#### FR-014
- **AC-014.1** Given a run of 10 invoices, When the log is inspected, Then every model call has a log entry with input_tokens and output_tokens.
- **AC-014.2** (negative) Given a model call that raises an API error, When logged, Then the entry records the error and request ID without token counts and is not silently omitted.

#### FR-015
- **AC-015.1** Given 4,000 input and 500 output tokens and prices P_in and P_out per million, When cost is computed, Then cost = 4,000 × P_in / 1,000,000 + 500 × P_out / 1,000,000.

#### FR-016
- **AC-016.1** Given a completed run of the sample set, When the run ends, Then exactly one summary is printed showing 10 processed, 8 extracted, 2 needs_review, total tokens and total and average cost.

#### FR-017
- **AC-017.1** Given the model ID is changed in configuration, When the run starts, Then requests use the new model without any code change.
- **AC-017.2** (negative) Given the model ID is missing from configuration, When the run starts, Then it stops with a clear configuration error before any file is processed.

#### FR-018
- **AC-018.1** Given the extraction request, When inspected, Then sampling settings are the configured low-variability values.

#### FR-019
- **AC-019.1** Given prompt caching is enabled and two invoices are processed in sequence, When the second request completes, Then usage shows cache-read tokens greater than zero and the summary reports them separately.

#### FR-020
- **AC-020.1** Given batch mode, When all 10 invoices are processed, Then one batch is submitted, results are validated, and failures follow the retry and needs_review flow.

#### FR-021
- **AC-021.1** Given a valid invoice PDF posted to the endpoint, When processed, Then the response is HTTP 200 with the validated invoice JSON.
- **AC-021.2** (negative) Given the seeded bad-totals invoice, When posted, Then the response marks it needs_review and lists the validation errors.

## 10. User Stories

### US-001: Automatic invoice capture
**As an** accounts-payable clerk **I want** supplier invoices turned into validated structured records **so that** I no longer key them manually.
**Related:** FR-001, FR-002, FR-003, FR-004, FR-006, FR-012 · **Priority:** Must · **Source:** SRC-1

```gherkin
Scenario: Valid scanned invoice is extracted
  Given a legible scanned invoice with consistent totals and a PO number
  When the service processes the input folder
  Then a validated JSON record for it appears in the extracted output
```

### US-002: Review queue for problem invoices
**As an** accounts-payable reviewer **I want** invoices that fail validation delivered to me with the reasons and raw output **so that** I can correct them quickly and nothing wrong reaches finance systems.
**Related:** FR-007, FR-008, FR-010, FR-011 · **Priority:** Must · **Source:** SRC-1, SRC-2

```gherkin
Scenario: Invoice with bad totals is flagged
  Given an invoice where subtotal plus tax does not equal total
  When extraction and the single retry both fail validation
  Then the invoice appears in needs_review with the totals error and raw responses
```

### US-003: Cost visibility
**As a** finance / platform owner **I want** tokens and cost per invoice and per run **so that** I can judge the cost of running this at volume.
**Related:** FR-014, FR-015, FR-016, FR-019 · **Priority:** Must · **Source:** SRC-1, SRC-3

```gherkin
Scenario: Cost summary after a run
  Given the 10-invoice sample set has been processed
  When the run finishes
  Then a cost summary shows totals and average cost per invoice
```

### US-004: Diagnose failures
**As an** FDE operating the service **I want** every model call logged with request ID, stop reason and tokens **so that** I can debug failures and reproduce issues.
**Related:** FR-013, FR-014, FR-017 · **Priority:** Should · **Source:** SRC-2, SRC-4

```gherkin
Scenario: Truncated response is traceable
  Given a response that stopped at max_tokens
  When I inspect the log
  Then I see the request ID, stop_reason max_tokens and the retry that followed
```

### US-005: Extraction over an API
**As an** integration developer **I want** an HTTP endpoint for invoice extraction **so that** other systems can call the service.
**Related:** FR-021 · **Priority:** Could · **Source:** SRC-1

```gherkin
Scenario: Post an invoice to the endpoint
  Given the service is running locally
  When I post a valid invoice PDF
  Then I receive the validated invoice JSON
```

### US-006: Run cost-efficiently at volume
**As a** finance / platform owner **I want** prompt caching and batch processing available **so that** monthly cost at 50,000 invoices is minimised.
**Related:** FR-019, FR-020 · **Priority:** Could · **Source:** SRC-3

```gherkin
Scenario: Batch run with caching
  Given batch mode and prompt caching are enabled
  When all invoices are processed
  Then results match the synchronous run and the summary shows cache tokens
```

## 11. Non-Functional Requirements

| ID | Category | Requirement | Measure / Target | Priority | Source |
|---|---|---|---|---|---|
| NFR-001 | Accuracy | Valid sample invoices are extracted with every field matching the expected values. | 8 of 8 valid sample invoices | Must | SRC-1, AS-014 |
| NFR-002 | Accuracy | Seeded-error invoices are detected and no valid invoice is wrongly flagged. | 2 of 2 flagged; 0 of 8 valid invoices in needs_review | Must | SRC-1 |
| NFR-003 | Reliability | Model calls per invoice are bounded. | Maximum 2 extraction calls per invoice | Must | SRC-1, SRC-2 |
| NFR-004 | Observability | Every model call is logged with token usage and request ID. | 100% of calls | Must | SRC-1, SRC-4 |
| NFR-005 | Auditability | Every needs_review record retains the raw response and errors of each attempt. | 100% of needs_review records | Must | SRC-2 |
| NFR-006 | Performance | Per-invoice processing time, including one retry. | p95 ≤ 60 s per invoice; full sample set ≤ 10 minutes | Should | AS-007 |
| NFR-007 | Security | The API key is read only from the environment and never written to code, config files in source control, logs or outputs. | 0 occurrences of the key in repository, logs or outputs | Must | SRC-4 |
| NFR-008 | Privacy | Invoice content (supplier bank details, addresses) in logs and raw responses is kept locally and only for the exercise. | Logs stored only under the local output folder; deleted after 30 days | Should | AS-008 |
| NFR-009 | Maintainability | Model ID, prices, tolerance and folders change through configuration only. | 0 code changes to switch model tier or prices | Should | SRC-4 |
| NFR-010 | Cost | Cost per invoice is reported with enough precision to compare model tiers and caching. | Cost to 4 decimal places in USD per invoice and per run | Must | SRC-1, AS-006 |
| NFR-011 | Scalability | The design supports enterprise volume via batching and caching without changing validation logic. | 50,000 invoices per month (about 200M input and 25M output tokens) | Could | SRC-3 |
| NFR-012 | Consistency | Repeated runs on the same invoice produce the same validated record. | 3 of 3 identical validated outputs for each valid sample invoice | Could | SRC-4 |

## 12. Data Requirements

| Entity / Data Item | Description | Source System | Retention / Privacy Classification |
|---|---|---|---|
| Invoice file | Supplier invoice as PDF or PNG/JPEG scan | Input folder | Confidential (supplier commercial data); exercise duration (AS-008) |
| Invoice record | vendor_name, invoice_number, invoice_date (ISO 8601), po_number, currency (ISO 4217), subtotal, tax, total (decimal) | Extraction output | Confidential |
| Line item | description, quantity, unit_price, amount | Part of invoice record | Confidential |
| needs_review record | file name, validation errors per attempt, raw responses, request IDs | Review output | Confidential; may contain bank details |
| Call log entry | file, attempt, model ID, request ID, stop_reason, token counts, error | Run log | Internal |
| Cost summary | counts, token totals, total and average cost | Console / run log | Internal |

## 13. Integrations and Interfaces

| System | Direction | Purpose | Data Exchanged | Source |
|---|---|---|---|---|
| Claude Messages API | Outbound | Vision input and forced tool-call extraction | Invoice content blocks, system prompt, tool schema; tool_use result, usage | SRC-1, SRC-2, SRC-4 |
| Claude Message Batches API (stretch) | Outbound | Asynchronous, lower-price bulk processing | Batched extraction requests and results | SRC-1, SRC-3 |
| FastAPI endpoint (stretch) | Inbound | Expose extraction to other systems | Invoice file in; invoice JSON or needs_review result out | SRC-1 |
| Local file system | Both | Input invoices; extracted, needs_review and log outputs | Files and JSON records | SRC-1, AS-001, AS-005 |
| ERP / AP workflow | None in this release | Future consumer of validated records | Out of scope | SRC-4 |

## 14. Business Rules

| ID | Rule | Related FR | Source |
|---|---|---|---|
| RL-001 | Sum of line-item amounts must equal subtotal within tolerance. | FR-007 | SRC-2 |
| RL-002 | Subtotal plus tax must equal total within tolerance. | FR-007 | SRC-2 |
| RL-003 | vendor_name, invoice_number and total are mandatory. | FR-004 | SRC-2 |
| RL-004 | A PO number is mandatory for an invoice to be accepted. | FR-008 | SRC-1, AS-003 |
| RL-005 | Fields not on the invoice are null; values are never guessed. | FR-005 | SRC-2 |
| RL-006 | Dates are ISO 8601 and currencies ISO 4217; ambiguous values are rejected. | FR-009 | SRC-2, AS-009 |
| RL-007 | At most one retry per invoice; a second failure goes to human review. | FR-010, FR-011 | SRC-1, SRC-2 |
| RL-008 | No invoice data is released downstream without passing validation. | FR-006, FR-012 | SRC-4, SRC-5 |

## 15. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-001 | Plausible but wrong values (e.g. misread digit) pass schema and totals checks. | Medium | High | Compare against expected values; null-not-guess instruction; low-variability sampling; human review for high-stakes use |
| RK-002 | Poor scan quality causes repeated extraction failures. | Medium | Medium | Route to needs_review after one retry; record which files are scans |
| RK-003 | Ambiguous date formats are normalised incorrectly. | Medium | Medium | Reject ambiguous dates (AS-009); resolve locale (OQ-007) |
| RK-004 | Cost grows sharply at volume because the system prompt repeats on every call. | High at scale | Medium | Prompt caching, Batches API, smaller model tier (SRC-3) |
| RK-005 | Model IDs or prices change, breaking config or skewing cost figures. | Medium | Low | Config-driven model and prices; check docs.claude.com before runs |
| RK-006 | Sensitive supplier data (bank details) leaks through logs. | Low | High | Local storage only, retention limit, no sharing of raw logs (NFR-008) |
| RK-007 | Seeded "missing PO" invoice passes because the schema allows null PO. | High if unaddressed | High | Explicit PO business rule (FR-008, RL-004); confirm (OQ-001) |
| RK-008 | The 70-minute timebox is not enough to finish the core flow. | Medium | Medium | Build steps 1–6 before any stretch goal |

## 16. Traceability Matrix

| Source | Business Req | Functional Req | User Story / AC | NFR |
|---|---|---|---|---|
| SRC-1, AS-001, AS-002 | BR-001 | FR-001 | US-001 / AC-001.1, AC-001.2 | NFR-001 |
| SRC-1, SRC-4 | BR-001 | FR-002 | US-001 / AC-002.1, AC-002.2 | NFR-001 |
| SRC-1, SRC-2, SRC-4 | BR-001, BR-002 | FR-003 | US-001 / AC-003.1, AC-003.2 | NFR-001 |
| SRC-2 | BR-001 | FR-004 | US-001 / AC-004.1, AC-004.2 | NFR-001 |
| SRC-2 | BR-002 | FR-005 | US-001 / AC-005.1, AC-005.2 | NFR-001, NFR-012 |
| SRC-1, SRC-2 | BR-002 | FR-006 | US-001 / AC-006.1, AC-006.2 | NFR-002 |
| SRC-2, AS-004 | BR-002 | FR-007 | US-002 / AC-007.1–AC-007.3 | NFR-002 |
| SRC-1, AS-003 | BR-002, BR-003 | FR-008 | US-002 / AC-008.1, AC-008.2 | NFR-002 |
| SRC-2, AS-009 | BR-002 | FR-009 | US-002 / AC-009.1, AC-009.2 | NFR-002 |
| SRC-1, SRC-2 | BR-002 | FR-010 | US-002 / AC-010.1, AC-010.2 | NFR-003 |
| SRC-1, SRC-2, AS-005 | BR-003 | FR-011 | US-002 / AC-011.1, AC-011.2 | NFR-005 |
| SRC-1, AS-005 | BR-001 | FR-012 | US-001 / AC-012.1 | NFR-001 |
| SRC-4 | BR-002, BR-003 | FR-013 | US-004 / AC-013.1 | NFR-003 |
| SRC-1, SRC-2, SRC-4 | BR-004 | FR-014 | US-004 / AC-014.1, AC-014.2 | NFR-004 |
| SRC-1, SRC-3, AS-006 | BR-004 | FR-015 | US-003 / AC-015.1 | NFR-010 |
| SRC-1 | BR-004 | FR-016 | US-003 / AC-016.1 | NFR-010 |
| SRC-4, AS-004, AS-006 | BR-004, BR-005 | FR-017 | US-004 / AC-017.1, AC-017.2 | NFR-009, NFR-007 |
| SRC-4 | BR-002 | FR-018 | US-001 / AC-018.1 | NFR-012 |
| SRC-1, SRC-3 | BR-005 | FR-019 | US-006 / AC-019.1 | NFR-011 |
| SRC-1, SRC-3 | BR-005 | FR-020 | US-006 / AC-020.1 | NFR-011 |
| SRC-1, AS-013 | BR-006 | FR-021 | US-005 / AC-021.1, AC-021.2 | NFR-006 |
| SRC-5 | BR-001 | FR-001, FR-012 | OBJ-005 (5 additional test invoices) | NFR-001 |

## 17. Open Questions

| ID | Question | Why it matters | Owner | Status |
|---|---|---|---|---|
| OQ-001 | Is a missing PO number a validation failure? The brief expects the "missing PO" invoice to be flagged, but the deck's schema and Pydantic model allow po_number to be null. | Without an explicit rule the seeded invoice passes and OBJ-002 fails. | Instructor | Open |
| OQ-002 | What totals tolerance (TOL) should be used — 0.01 in invoice currency, or a percentage? | Determines false flags versus missed errors. | Instructor | Open |
| OQ-003 | Is an answer key of expected field values provided for the 10 sample invoices, and which fields must match exactly? | "Extracted correctly" cannot be measured otherwise. | Instructor | Open |
| OQ-004 | What output format and location are expected for extracted and needs_review results (JSON per file, JSONL, console)? | Affects demo and any downstream consumer. | Instructor | Open |
| OQ-005 | Which model tier should be used? The deck recommends starting with the Sonnet tier and moving to Haiku for field extraction if quality holds. | Drives accuracy, latency and cost. | Project pair | Open |
| OQ-006 | Which prices (and currency) are used for the cost summary, and are cache write costs included? | Cost figures must be comparable across teams. | Finance owner / instructor | Open |
| OQ-007 | Which date locale applies to the sample invoices (e.g. day-first)? | Ambiguous dates are otherwise rejected (AS-009). | Instructor | Open |
| OQ-008 | Can a file contain multiple invoices, or an invoice span multiple files? | FR-001 assumes one invoice per file. | Instructor | Open |
| OQ-009 | Does the single retry also cover API errors (rate limits, 5xx), or only validation failures? | Affects the call bound in NFR-003. | Instructor | Open |
| OQ-010 | What retention applies to logs and raw responses containing supplier data? | Privacy obligations (NFR-008). | Instructor | Open |
| OQ-011 | Can invoices carry multiple tax rates or currencies? | Single tax/currency schema may be insufficient. | Instructor | Open |
| OQ-012 | Is there a target cost per invoice for moving to 50,000 invoices per month? | Needed to decide on caching, batching and model tier. | Finance owner | Open |
| OQ-013 | Who formally approves this requirements document? | Sign-off path is not stated. | Instructor | Open |

## 18. Glossary

| Term | Definition |
|---|---|
| AP | Accounts payable — the finance function that processes supplier invoices. |
| PO | Purchase order; its number is expected on supplier invoices. |
| Forced tool call | A Messages API request with `tool_choice` naming one tool, so Claude must answer with that tool's structured input. |
| record_invoice | The tool whose input_schema defines the invoice fields to extract. |
| Pydantic | Python library used to validate extracted data against a typed model with custom validators. |
| needs_review | Output for invoices that failed validation twice and require a human. |
| TOL | Numeric tolerance used when comparing totals. |
| stop_reason | Why a response ended: end_turn, max_tokens (truncated) or tool_use. |
| Prompt caching | Reusing a cached prompt prefix (e.g. the system prompt) at lower cost and latency. |
| Message Batches API | Asynchronous bulk processing of requests at a lower price. |
| ISO 8601 / ISO 4217 | Standards for date format (YYYY-MM-DD) and currency codes (EUR, USD). |
