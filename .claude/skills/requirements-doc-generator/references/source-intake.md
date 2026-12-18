# Source Intake: Plain Text, Files, JIRA and Confluence

## Contents
- Plain text and files (default)
- Atlassian via MCP (preferred)
- Atlassian via REST script (fallback)
- What to extract from JIRA
- What to extract from Confluence
- Building the source bundle

---

## Plain text and files (default)

- **Prompt text**: treat the whole description as `SRC-1`. If the user pastes several blocks (e.g. notes + an email), give each its own SRC ID.
- **File**: read it. `.md`/`.txt` directly; `.docx` and `.pdf` via the matching document skill or a text-extraction tool if available.
- **Folder**: read every `.md`, `.txt`, `.docx`, `.pdf` file in it (non-recursive unless asked); one SRC ID per file; list skipped files and why.
- If a path doesn't exist, say so and ask for the right one — don't proceed on an empty input.

## Atlassian via MCP (preferred)

Tool names differ between Atlassian MCP servers. Look in your available tools for names containing `jira`/`Jira` and `confluence`/`Confluence`, for example:

| Need | Typical tool names |
|---|---|
| Find site / cloud ID | `getAccessibleAtlassianResources` |
| Get an issue | `getJiraIssue`, `jira_get_issue` |
| Search issues by JQL | `searchJiraIssuesUsingJql`, `jira_search` |
| Get a page | `getConfluencePage`, `confluence_get_page` |
| Search pages by CQL | `searchConfluenceUsingCql`, `confluence_search` |
| Child pages | `getConfluencePageDescendants`, `confluence_get_page_children` |

If the only Atlassian tools are `authenticate` / `complete_authentication`, the server isn't connected yet: call `authenticate` and give the user the sign-in link it returns, then continue once they confirm. Some servers need a `cloudId` first — get it from the accessible-resources tool.

Useful JQL:
- Epic children: `parent = PAY-100 ORDER BY rank` (classic projects may need `"Epic Link" = PAY-100`)
- Sub-tasks: `parent = PAY-142`
- A set: `key in (PAY-142, PAY-150)`
- Sprint/label scope: `project = PAY AND labels = refunds AND statusCategory != Done`

Request only the fields you need (summary, description, issuetype, status, priority, labels, components, fixVersions, parent, subtasks, issuelinks, comment, plus any acceptance-criteria custom field).

## Atlassian via REST script (fallback)

Use when no Atlassian MCP tool is connected. Credentials come from environment variables only — never ask the user to paste a token into the chat.

| Variable | Purpose |
|---|---|
| `ATLASSIAN_BASE_URL` | e.g. `https://yourcompany.atlassian.net` |
| `ATLASSIAN_EMAIL` + `ATLASSIAN_API_TOKEN` | Cloud basic auth |
| `ATLASSIAN_PAT` | Server / Data Center bearer token (alternative) |

```bash
python scripts/fetch_atlassian.py jira PAY-142 --children --out sources/PAY-142.md
python scripts/fetch_atlassian.py jql "parent = PAY-100" --out sources/epic.md
python scripts/fetch_atlassian.py confluence 123456789 --out sources/spec.md
python scripts/fetch_atlassian.py confluence "https://x.atlassian.net/wiki/spaces/PAY/pages/123456789/Refunds" --out sources/spec.md
```

Exit code 2 means missing configuration; the message names the missing variables. On 401/403, ask the user to check the token and their permission on the project/space.

## What to extract from JIRA

| JIRA field | Use in document |
|---|---|
| Summary, Description | Problem, scope, candidate FRs |
| Issue type (Epic/Story/Bug/Task) | Epic → BRs and scope; Story → FR + US; Bug → FR/NFR fix requirement |
| Acceptance criteria (custom field or description section) | AC for the matching FR |
| Priority | Map to MoSCoW (Highest/High → Must, Medium → Should, Low/Lowest → Could) unless the text says otherwise |
| Labels, Components, Fix version | Scope, integrations, release constraints |
| Comments | Clarifications and decisions; newer comments override older ones; flag contradictions as OQ |
| Linked issues (blocks / is blocked by / relates) | Dependencies and risks |
| Status | Done items: note as already delivered context, not new scope, unless the user wants them included |

Cite each ticket as its own source: `SRC-2 | JIRA | PAY-142 | story: refund request`.

## What to extract from Confluence

- Page title, space, last-updated date and author role (for authority and staleness).
- Headings map naturally to sections; tables often hold business rules and data fields.
- Decision logs / meeting notes: decisions become requirements or constraints; action items become open questions.
- Ignore navigation macros, page trees and boilerplate.

## Building the source bundle

For more than one source, consider saving fetched content to `./requirements/sources/` (one Markdown file per source) so reviewers can see exactly what the document was built from. Reference those files in the Sources table.
