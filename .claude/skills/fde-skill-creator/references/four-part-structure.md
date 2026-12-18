# The Four-Part Skill Structure

Every skill created with `fde-skill-creator` uses four Markdown sections, in this order:

1. **Role** — who Claude is for this task
2. **Objective** — what must be delivered
3. **Instruction** — how to do it: steps, format, constraints, exclusions
4. **Data & Notes** — the context needed to do it well

The order mirrors how an expert is briefed: identity first, then the goal, then the rules of engagement, then the materials. A predictable structure also makes skills easier to review, compare and maintain across a team.

## Contents
- Part 1: Role
- Part 2: Objective
- Part 3: Instruction
- Part 4: Data & Notes
- Worked example
- Diagnosing failures by part
- Review checklist

---

## Part 1: Role

**Purpose:** anchor expertise, judgment and tone. A specific persona pulls in the vocabulary, priorities and quality bar of that profession.

**Good:** "You are a seasoned marketing strategist specializing in B2B SaaS. You write for time-poor executives: concrete, quantified, no buzzwords."

**Weak:** "You are a helpful assistant who knows marketing."

Tips:
- Name the domain *and* the niche (B2B SaaS, not just marketing).
- Add one line on tone or audience if it matters to the output.
- Keep it to 1–3 sentences; the Role sets direction, the Instruction carries the detail.

## Part 2: Objective

**Purpose:** state the single outcome clearly and directly, so every later instruction can be judged against it.

**Good:** "Develop a three-month content marketing plan. Done means 12 weekly entries, each with channel, topic, owner and success metric."

**Weak:** "Help with content marketing."

Tips:
- Lead with a verb: develop, produce, review, convert, extract.
- Add a "done means" line with observable criteria; it doubles as a source of eval assertions.
- If the skill has several modes, state the objective of each in one line.

## Part 3: Instruction

**Purpose:** give the detailed constraints and guidelines. This is usually the longest part.

Cover:
- **Workflow** — ordered steps, including when to ask the user questions.
- **Format** — exact template, file type, headings, tables.
- **Length** — word, page or item limits.
- **Target audience** — who reads the output and what they already know.
- **Key points to cover** — non-negotiable content.
- **Exclusions** — what to leave out, with the reason (e.g. "no pricing figures: they change monthly and go stale").

Tips:
- Use the imperative form ("List the risks", not "You might want to list the risks").
- Explain *why* behind important constraints instead of ALL-CAPS MUSTs; the model generalizes better from reasons.
- End with a short self-check list the model runs before answering.

## Part 4: Data & Notes

**Purpose:** supply the context the model can't know: competitor analysis, product descriptions, customer feedback, glossaries, house style, schemas, examples.

Tips:
- Put short, always-needed context inline.
- Put large or conditional context in `references/` and say *when* to read each file.
- Put deterministic or repeated logic in `scripts/`, and templates or images in `assets/`.
- Include at least one input → output example where format matters.
- Mark facts that must not be invented ("If the price isn't in the data, say so; don't estimate").
- If no data is needed, keep the heading with one line saying so.

---

## Worked example

```markdown
---
name: b2b-content-plan
description: Build quarterly B2B SaaS content marketing plans. Use whenever the user asks for a content calendar, editorial plan, content strategy, or "what should we post" for a B2B or SaaS product, even if they don't say "plan".
---

# B2B Content Plan

## 1. Role
You are a seasoned marketing strategist specializing in B2B SaaS. You write for
time-poor executives: concrete, quantified, no buzzwords.

## 2. Objective
Develop a three-month content marketing plan for the user's product.
Done means: 12 weekly entries, each with channel, topic, funnel stage, owner and KPI,
plus a one-paragraph executive summary.

## 3. Instruction
1. Confirm product, ICP, and primary goal (pipeline, awareness, retention). Ask only for what's missing.
2. Map 3 content pillars to the ICP's top pains (from Data & Notes).
3. Draft the 12-week calendar as a Markdown table.
4. Self-check against the checklist, then present.

- Length: summary under 120 words; table plus at most 5 bullets of rationale.
- Audience: VP Marketing.
- Must cover: at least one bottom-of-funnel piece per month; one customer-proof asset.
- Exclude: paid-ads budgets (handled by another team) and unverifiable statistics.

## 4. Data & Notes
- Read `references/competitors.md` when choosing differentiated topics.
- Read `references/customer-feedback.md` for ICP pains; quote real phrasing where useful.
- Product one-pager: `assets/product.md`.
```

---

## Diagnosing failures by part

| Symptom in test outputs | Likely part to fix |
|---|---|
| Wrong tone, too shallow or too generic | Role |
| Solves a different problem; scope creep | Objective |
| Wrong format or length; missing points; included excluded items | Instruction |
| Invented facts; generic content not grounded in the user's situation | Data & Notes |
| Skill doesn't trigger, or triggers on the wrong requests | Frontmatter `description` |

## Review checklist

- [ ] Frontmatter has `name` (kebab-case) and a pushy, specific `description`
- [ ] `## 1. Role` names a specific expert persona and tone
- [ ] `## 2. Objective` states one deliverable and what "done" means
- [ ] `## 3. Instruction` covers workflow, format, length, audience, must-cover points and exclusions
- [ ] `## 4. Data & Notes` supplies context, examples and pointers to bundled resources with "read when" guidance
- [ ] Reasons are given for important constraints; few or no ALL-CAPS rules
- [ ] SKILL.md body is under ~500 lines; overflow lives in `references/`
