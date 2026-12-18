# Requirements Quality Guide

## Contents
- ID conventions
- Writing a good requirement
- Acceptance criteria
- Non-functional requirement categories
- Completeness checklist
- Handling gaps and conflicts
- Worked example

---

## ID conventions

| Prefix | Meaning | Where it is defined |
|---|---|---|
| SRC-n | Input source | Sources table (section 1) |
| OBJ-nnn | Business objective | Section 4 |
| AS-nnn | Assumption | Section 7.1 |
| BR-nnn | Business requirement | Section 8 |
| FR-nnn | Functional requirement | Section 9 |
| AC-nnn.m | Acceptance criterion m of FR-nnn | Section 9.1 |
| US-nnn | User story | Section 10 heading |
| NFR-nnn | Non-functional requirement | Section 11 |
| RL-nnn | Business rule | Section 14 |
| RK-nnn | Risk | Section 15 |
| OQ-nnn | Open question | Section 17 |

IDs are zero-padded to 3 digits, unique, and never reused. A requirement is *defined* once (first table column, or US heading) and may be *referenced* anywhere.

## Writing a good requirement

A good requirement is: **necessary, unambiguous, singular, measurable/verifiable, feasible, traceable** (ISO/IEC/IEEE 29148).

| Weak | Better |
|---|---|
| The system should be fast. | NFR: 95th-percentile search response time ≤ 800 ms at 200 concurrent users. |
| Users can manage their profile and notifications. | Split: FR-010 update profile fields; FR-011 set notification preferences per channel. |
| The system shall support approvals as needed. | The system shall route refunds over 500 USD to a Finance approver before payout. |
| Implement a Kafka topic for orders. | (Solution, not requirement.) The system shall publish order-created events to downstream fulfilment within 5 s. Record Kafka as a constraint only if the source mandates it. |

Words to avoid unless quantified: fast, easy, user-friendly, flexible, robust, efficient, intuitive, etc., as needed, appropriate, minimal, support (alone), and/or.

Business requirements describe the outcome the business needs ("Reduce manual refund handling effort by 50%"). Functional requirements describe observable system behaviour that delivers it.

## Acceptance criteria

- Format: Given (context) / When (action) / Then (observable result).
- Each Must FR: at least one happy path and one negative/edge case (invalid input, permission denied, limit exceeded, timeout, duplicate).
- Results must be observable by a tester — UI state, API response, record created, notification sent, audit entry written.
- Use concrete example values where they make the criterion testable.

## Non-functional requirement categories

Consider each; include those relevant, with a measurable target:

| Category | Typical measure |
|---|---|
| Performance | p95 latency, throughput |
| Availability / Reliability | uptime %, RTO / RPO |
| Scalability | users, transactions, data volume growth |
| Security | authN/authZ model, encryption in transit/at rest, OWASP ASVS level |
| Privacy | PII classification, consent, retention, GDPR/DPDP/HIPAA as applicable |
| Usability & Accessibility | WCAG 2.2 AA, supported devices/browsers, localization |
| Compliance & Audit | audit trail, regulatory references |
| Observability | logs, metrics, alerts, tracing |
| Maintainability / Supportability | configuration over code, admin tooling |
| Interoperability | API standards, data formats |

When the source is silent, propose an industry-typical target and record it as an assumption (`AS-nnn`) with "Owner to confirm".

## Completeness checklist

- Who are the users/personas and their permissions?
- What triggers each workflow, and what are the end states (success, failure, cancel)?
- Which business rules, thresholds and validations apply?
- What data is created, read, updated, deleted; retention; PII?
- Which external systems are involved, in which direction?
- Notifications, reporting, audit needs?
- Error handling and edge cases?
- Migration / rollout / backward compatibility?
- Success metrics and how they are measured?
- Explicit out-of-scope items?

Every "unknown" becomes an open question (`OQ-nnn`) with why it matters.

## Handling gaps and conflicts

- **Missing fact** → placeholder in text + `OQ-nnn`. Don't invent names, numbers, dates or systems.
- **Reasonable inference** → write the requirement, cite `AS-nnn` as its source, and add the assumption with impact if wrong.
- **Conflicting sources** → keep the more authoritative (signed-off Confluence spec > ticket description > comment > chat notes, unless dates show otherwise), note the conflict in an `OQ-nnn`.

## Worked example

**Input (SRC-1, prompt):** "Customers should be able to request a refund from the order page within 30 days. Refunds above $500 need finance approval. Notify the customer by email."

**Extract (abridged):**

| ID | Requirement | Business Req | Priority | Source |
|---|---|---|---|---|
| FR-001 | The system shall display a "Request refund" action on orders delivered within the last 30 days. | BR-001 | Must | SRC-1 |
| FR-002 | The system shall route refund requests above 500 USD to a Finance approver before processing. | BR-002 | Must | SRC-1 |
| FR-003 | The system shall email the customer when a refund request is submitted, approved or rejected. | BR-001 | Must | SRC-1, AS-001 |

#### FR-001
- **AC-001.1** Given an order delivered 10 days ago, When the customer opens the order page, Then "Request refund" is visible and enabled.
- **AC-001.2** Given an order delivered 31 days ago, When the customer opens the order page, Then "Request refund" is not shown and the refund policy is linked.

Open questions: OQ-001 Is the 30 days measured from delivery or purchase? OQ-002 Partial refunds allowed? OQ-003 Currency handling for non-USD orders?
