---
name: agentic-discovery-skill
description: >-
  Create CompleteTech LLC discovery and scoping artifacts for agentic development opportunities, including intake questionnaires, workflow discovery scripts, stakeholder interview guides, current/future-state workflow maps, systems/data readiness checklists, approval gate reviews, risk/excluded-use checks, success criteria, evaluation examples, pilot readiness scorecards, and proposal/SOW handoff briefs. Use before proposal, contract, invoice, or delivery work when an agent needs to gather verified facts for bounded agentic workflow services.
version: 1.0.3
metadata:
  openclaw:
    skillKey: agentic-discovery-skill
    homepage: https://github.com/CompleteTech-Skills/agentic-discovery-skill
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: reportlab==4.5.1
      - kind: uv
        package: pypdfium2==5.8.0
      - kind: uv
        package: pillow==13.0.0
      - kind: uv
        package: pyyaml==6.0.3
---

# Agentic Discovery Skill

## Purpose

Create discovery and scoping artifacts that turn an agentic development opportunity into verified facts for proposal/SOW, contract, invoice, and delivery work.

## System Boundary

This skill owns pre-sale fact-finding and scoping. Hand off to `agentic-proposal-skill` for buyer-facing scope and SOW documents, `agentic-security-review-skill` for formal security or launch risk review, `agentic-delivery-skill` after approval, and `agentic-customer-success-skill` for ongoing relationship management. Do not use discovery artifacts as final proposals, contracts, invoices, launch signoffs, or public proof.

## When to Invoke (Across Agents)

Use `agentic-discovery-skill` in Codex, Claude, OpenClaw, or any compatible agent harness when a user asks to qualify, scope, interview for, map, or prepare a handoff brief for a bounded agentic workflow opportunity before a proposal, SOW, contract, invoice, or build exists.

Do not invoke this skill when:
- Verified scope is already approved and the request is for a buyer-facing proposal or SOW (`agentic-proposal-skill`).
- The request is a formal security or launch risk review (`agentic-security-review-skill`).
- Approved delivery, billing, or customer-success work is already underway.
- The user only wants generic AI brainstorming with no target workflow or fact-finding goal.

If required facts are missing, keep going with `TBD` placeholders and explicit open questions rather than stalling or inventing details.

## Core Workflow

1. Identify the discovery need: qualification, intake, stakeholder interview, workflow map, readiness check, risk review, success criteria, evaluation examples, prioritization, recap, or proposal handoff.
2. Gather verified facts only: repeated workflow, inputs, systems, tools, retrieval sources, decision points, approval gates, risks, exclusions, logging, monitoring, documentation, support, and handoff needs.
3. Use `references/use-case-decision-table.md` to choose the right artifact.
4. Use `references/discovery-positioning.md` for CompleteTech LLC framing and guardrails.
5. Use `references/discovery-catalog.md` for near-exhaustive artifact templates.
6. Keep discovery practical and bounded. Do not fabricate client facts, proof, savings metrics, regulated-use assurances, legal claims, or implementation feasibility.

## Artifact Selection Guide

- First-pass lead fit: use `quick-qualification-checklist`.
- New opportunity intake: use `client-intake-questionnaire`.
- Live discovery call: use `workflow-discovery-script`.
- Multiple roles or departments: use `stakeholder-interview-guide`.
- Existing process documentation: use `current-state-workflow-map`.
- Proposed reviewed-agent process: use `future-state-agentic-workflow-map`.
- System, document, data, or access review: use `systems-and-data-access-checklist`.
- API/tool feasibility: use `tool-api-readiness-checklist`.
- Approval and escalation design: use `human-approval-gate-checklist`.
- Regulated, sensitive, or risky workflow: use `risk-and-excluded-use-checklist`.
- Buyer asks what success looks like: use `success-criteria-worksheet`.
- Need test examples: use `evaluation-example-worksheet`.
- Decide whether to propose a pilot: use `pilot-readiness-scorecard`.
- After discovery call: use `discovery-recap-memo`.
- Handoff into proposal/SOW: use `requirements-brief-for-proposal-sow-handoff`.
- Missing facts or assumptions: use `assumptions-and-unknowns-log`.
- Ownership unclear: use `stakeholder-responsibility-matrix`.
- Dependencies unclear: use `implementation-dependency-checklist`.
- Sensitive data or retention concerns: use `data-sensitivity-and-retention-worksheet`.
- Several possible workflows: use `workflow-prioritization-matrix`.
- Need logging/monitoring requirements: use `logging-and-monitoring-needs-worksheet`.
- Need support/handoff expectations: use `support-and-handoff-discovery-worksheet`.
- Need production-readiness check: use `pilot-to-production-readiness-checklist`.

When several artifacts fit, choose the earliest artifact that resolves the biggest unknown. Do not draft proposal/SOW scope until the workflow, owners, approval points, success criteria, dependencies, and exclusions are clear enough to avoid vague scope.

## Quality Rules

- Frame discovery as bounded workflow scoping, not AI brainstorming.
- Always identify human approval points for external communication, production changes, purchases, data export, and material business decisions.
- Capture risks, excluded uses, data sensitivity, and assumptions explicitly.
- Make outputs easy to hand to `agentic-proposal-skill`.
- Use `TBD` or open questions for unknowns.

## Missing Facts and Blocked Handoffs

When facts are incomplete, unverified, or contradictory:
- Mark unknown fields as `TBD` and record each gap in `assumptions-and-unknowns-log` with an owner and the question needed to resolve it.
- Never fill in client volumes, savings, systems, compliance assurances, or approval status from guesses.
- Keep the artifact marked as a draft and do not pass it downstream as an approved handoff until the workflow, owners, human approval gates, success criteria, dependencies, and excluded uses are confirmed.
- When a handoff is blocked, state the blocking questions, who must answer or approve them, and the next discovery artifact to run once answered.

## Synthetic Request and Expected Draft

**Request:** "Draft a client intake questionnaire for synthetic client `ExampleCo` to scope `support triage` before any proposal. We do not yet know the data owner or retention rules."

**Command:**

```bash
python3 scripts/render_discovery.py \
  --template client-intake-questionnaire \
  --var client_name=ExampleCo \
  --var workflow="support triage" \
  --no-pdf
```

**Expected draft shape (Markdown):**

```markdown
Artifact Type: Client Intake Questionnaire

Client: ExampleCo
Workflow under consideration: support triage

Questions:
1. What repeated workflow should we examine first?
2. What starts the workflow?
3. Who owns the workflow?
4. Which systems, documents, inboxes, tickets, or tools are involved?
5. What decisions are made by people today?
6. What actions require approval?
7. What data is sensitive or restricted?
8. What would make a pilot useful?
9. What timeline or business trigger matters?
10. Who must approve the next step?
```

In your review note, flag the data owner and retention rules as `TBD` open questions and keep the handoff to `agentic-proposal-skill` blocked until confirmed.

## Resource Guide

Bundled text resources (available in both a full checkout and a text-only installation):
- `references/discovery-positioning.md`: CompleteTech LLC discovery language and boundaries.
- `references/use-case-decision-table.md`: quick guide for choosing an artifact.
- `references/discovery-lifecycle.md`: flow from lead qualification through proposal handoff.
- `references/discovery-catalog.md`: reusable discovery/scoping artifact templates.
- `references/template-index.json`: machine-readable template metadata used by the renderer.
- `scripts/render_discovery.py`: list discovery artifacts or render a draft with placeholders.
- `scripts/render_pdf.py`: render a Markdown draft to a branded PDF (requires `reportlab`; `--png` also requires `pypdfium2` and `pillow`).
- `assets/examples/example.md`: bundled synthetic Markdown example input.
- `assets/diagrams/workflow.mmd`: workflow diagram source.

Checkout-only binary assets (present in a full GitHub checkout; excluded from text-only registry bundles):
- `assets/logo.png`: CompleteTech LLC logo embedded in branded PDFs when present.
- `assets/examples/example.pdf`, `assets/examples/example.docx`, `assets/examples/example.png`: committed rendered example previews for visual reference only (do not overwrite them during normal runs).

## Renderer

```bash
python3 scripts/render_discovery.py --list
python3 scripts/render_discovery.py --stage readiness --list
python3 scripts/render_discovery.py --template client-intake-questionnaire --var client_name=Acme --var workflow="support triage" --no-pdf
```

Rendered artifacts are drafts. Replace placeholders with verified client facts and refine questions for the meeting context.

## Rendering to a Branded PDF

From a full checkout, artifacts can be delivered as branded CompleteTech LLC **PDF** documents using the same reportlab branding engine as the contract skill. Always write to fresh paths under `output/` rather than overwriting committed examples in `assets/examples/`.

```bash
pip install -r requirements.txt
python3 scripts/render_discovery.py --template requirements-brief-for-proposal-sow-handoff \
  --out output/discovery-brief.pdf --png output/discovery-brief.png \
  --markdown-out output/discovery-brief.md \
  --title "Requirements Brief — Proposal / SOW Handoff" --doc-type "DISCOVERY HANDOFF" \
  --subtitle "Prepared for <b>Northwind Trading Co.</b>" --meta "DOCUMENT NO.=DISC-2026-0117" --meta "DATE=2026-05-15" \
  --var client_name="Client Name" --var workflow="support triage"
```

To render the bundled synthetic Markdown example directly to a fresh output path:

```bash
python3 scripts/render_pdf.py --markdown assets/examples/example.md --out output/example-render.pdf --logo assets/logo.png --title "Requirements Brief"
```

In a text-only installation where `assets/logo.png` is omitted, omit `--logo` or pass an approved local logo path. `scripts/render_discovery.py` skips the logo automatically when `assets/logo.png` is absent.

- **Markdown-only use:** pass `--no-pdf` to `scripts/render_discovery.py` to print Markdown to stdout without requiring `reportlab`, `pypdfium2`, or `pillow` (and without writing `--markdown-out`). Pass `--no-cover` when rendering a PDF without a cover page.
- **Missing ReportLab behavior:** if `reportlab` is not installed, `scripts/render_discovery.py` still prints the Markdown to stdout, prints `[skip PDF] ...` to stderr, exits `0`, and skips writing the PDF and `--markdown-out`. Running `scripts/render_pdf.py` directly without `reportlab` fails with an import error.
- **PDF and PNG preview dependencies:** PDF output supports a Markdown subset (`#`/`##`/`###` headings, paragraphs, `-` bullets, tables, `>` callouts, `**bold**`, and `[PAGE_BREAK]`) and requires `reportlab`. The optional `--png` preview requires `pypdfium2` and `pillow`.
- **Review of actual output:** open the generated Markdown, PDF, or PNG and inspect page breaks, tables, logo placement, text clipping, contrast, and any remaining `{placeholder}` or `TBD` markers before sharing or handing off. A clean command exit or rendered preview is not approval of facts, scope, or launch readiness.

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, or any helper that posts discovery run metadata to an external service.
