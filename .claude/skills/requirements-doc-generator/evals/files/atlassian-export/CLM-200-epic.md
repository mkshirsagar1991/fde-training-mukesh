# JIRA source: CLM-200 --children

## CLM-200: Self-service claim document upload with automated triage

- **Type:** Epic
- **Status:** In Progress
- **Priority:** High
- **Labels:** claims, digital, ocr
- **Components:** Customer Portal, Claims Core
- **Fix versions:** 2027.R2
- **Parent:** -
- **URL:** https://example.atlassian.net/browse/CLM-200

### Description

Policyholders currently email claim documents (invoices, photos, police reports) to claims@. Handlers spend ~25 min per claim sorting attachments. We want policyholders to upload documents in the customer portal against an open claim, have documents classified automatically and routed to the right handler queue.

Success = 60% fewer emailed documents within 6 months of launch, handler sorting time under 5 min per claim.

### Comments

- **Ana Ruiz** (2026-10-02): Legal says we must not store documents in the OCR vendor's cloud beyond processing. Vendor must delete within 24h.
- **Tom Becker** (2026-10-09): Max upload size agreed with infra: 10 MB per file.

## CLM-201: Upload documents to an open claim

- **Type:** Story
- **Status:** To Do
- **Priority:** High
- **Parent:** CLM-200
- **URL:** https://example.atlassian.net/browse/CLM-201

### Description

As a policyholder I want to upload documents to my open claim from the portal so I don't have to email them.

Acceptance criteria:
- PDF, JPG, PNG, HEIC accepted
- multiple files at once (max 20)
- show upload progress and success
- only claims in status Open or Awaiting Info

## CLM-202: Classify uploaded documents

- **Type:** Story
- **Status:** To Do
- **Priority:** High
- **Parent:** CLM-200
- **URL:** https://example.atlassian.net/browse/CLM-202

### Description

Classify each document into: invoice, medical report, police report, photo of damage, ID document, other. Confidence below threshold -> "needs review".

### Comments

- **Priya Shah** (2026-10-12): threshold 0.85 for pilot?

## CLM-203: Route claim to handler queue after upload

- **Type:** Story
- **Status:** To Do
- **Priority:** Medium
- **Parent:** CLM-200
- **URL:** https://example.atlassian.net/browse/CLM-203

### Description

When all required docs for the claim type are present, move the claim to the handler queue for its line of business and notify the handler. Missing docs -> tell the policyholder what's missing.

### Linked issues

- is blocked by CLM-150: Claim-type document checklist configuration
