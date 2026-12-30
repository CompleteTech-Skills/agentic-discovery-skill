<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="agentic-discovery-skill by CompleteTech LLC" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)
<!-- showcase:nav:end -->

<div align="center">

# Agentic Discovery Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-1E3A8A)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-005ADD)
![License MIT](https://img.shields.io/badge/license-MIT-64748B)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
<!-- showcase:tagline:generated sha256=4213dd85df5349a1d8d315bda13ba6aaf985b3d55395f479016d5860541a3bb0 -->
**Create branded CompleteTech LLC discovery and scoping PDFs (intake, workflow maps, readiness, requirements briefs) for agentic development.**
<!-- showcase:tagline:end -->

</div>

---

A CompleteTech LLC Codex skill for creating discovery and scoping artifacts before proposal/SOW creation for agentic development opportunities.

## About

Part of the CompleteTech LLC agentic services skill library. This skill turns early workflow opportunities into verified facts, readiness checks, risk boundaries, success criteria, and proposal handoff material.

## OpenClaw / ClawHub Metadata

- Skill key: `agentic-discovery-skill`
- Version: `1.0.3`
- Homepage: https://github.com/CompleteTech-Skills/agentic-discovery-skill
- README: https://github.com/CompleteTech-Skills/agentic-discovery-skill#readme
- Runtime binaries: `python3`
- Python packages: `reportlab==4.5.1`, `pyyaml==6.0.3` (optional PNG preview: `pypdfium2==5.8.0`, `pillow==13.0.0`)
- Intended registry/discovery tags: `latest`, `completetech`, `codex-skill`, `agentic-development`, `agentic-workflows`, `discovery`, `scoping`, `requirements`, `pdf`, `pdf-generator`
- ClawHub: the repository is prepared for ClawHub publishing. Publishing needs explicit approval (see `CLAW_HUB_PUBLISHING.md`).
- License: code, templates, and documentation use MIT (see `LICENSE`). ClawHub publishes the text bundle under MIT-0 (see `CLAW_HUB_PUBLISHING.md`).
- Brand assets: CompleteTech LLC names, logos, seals, and brand assets are reserved; see `BRAND_ASSETS.md`.

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).


```mermaid
flowchart LR
  A[Lead or workflow idea] --> B[Qualification]
  B --> C[Workflow discovery]
  C --> D[Readiness, risk, and approvals]
  D --> E[Success criteria and examples]
  E --> F{Pilot-ready?}
  F -->|No| G[Assumptions and unknowns]
  F -->|Yes| H[Proposal/SOW handoff brief]
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef gate fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  class A,B,C,D,E source;
  class F gate;
  class G,H output;
```

## What It Does

- Selects the right discovery artifact by situation.
- Drafts intake questionnaires, discovery scripts, interview guides, workflow maps, readiness checklists, approval-gate reviews, risk checks, success criteria, evaluation worksheets, scorecards, recaps, and proposal handoff briefs.
- Helps gather verified facts for the existing agentic email, proposal, contract, invoice, and certificate skills.
- Keeps discovery focused on practical, bounded workflow scoping with human approvals, evaluation, logging, monitoring, documentation, support, and handoff.

## Contents

- `SKILL.md` - operating instructions and artifact-selection guide.
- `ONBOARDING.md` - installation, first-run, and troubleshooting steps.
- `references/discovery-catalog.md` - reusable discovery/scoping artifact templates.
- `references/use-case-decision-table.md` - quick guide for choosing the right artifact.
- `references/discovery-lifecycle.md` - flow from qualification through proposal handoff.
- `references/discovery-positioning.md` - CompleteTech LLC discovery language and guardrails.
- `scripts/render_discovery.py` - deterministic template listing and rendering helper.
- `scripts/render_pdf.py` - branded CompleteTech PDF generator (Markdown -> PDF + optional PNG preview).
- `scripts/validate_package.py` - read-only, standard-library check of a full checkout.
- `scripts/validate_quality.py` - lint, parser, diagram, smoke-test, and ClawHub bundle gates (see `QUALITY.md`).
- `tests/test_package_contract.py` - synthetic regression tests for the package validator.
- `references/template-index.json` - template IDs and metadata used by the renderer.
- `assets/diagrams/workflow.mmd` - workflow source diagram.
- `assets/examples/` - example Markdown, PDF, DOCX, and PNG files.
- `requirements.txt` - pinned Python dependencies for PDF rendering and optional PNG previews.

## Quick Start

```bash
pip install -r requirements.txt
python3 scripts/render_discovery.py --list
python3 scripts/render_discovery.py \
  --template client-intake-questionnaire \
  --var client_name=Acme \
  --var workflow="support triage"
```

`reportlab` is required for PDF output; `pypdfium2` and `pillow` are only needed for a PNG preview. Each render prints the Markdown. Unless you pass `--no-pdf`, it also writes a PDF to `output/<template>.pdf`, or to the path given with `--out`. Without `reportlab`, the PDF step is skipped with a message, and the Markdown is still printed. For a full checkout with a virtual environment, see `ONBOARDING.md`.

Rendered artifacts are drafts. Replace placeholders with verified client, workflow, systems, approval, risk, and success criteria details before use. Use `--var key=value` to fill template fields. All options are listed under [Inputs](#inputs).

## Example

[Requirements Brief — Proposal / SOW Handoff preview (PNG)](assets/examples/example.png)

Example files: [Markdown](assets/examples/example.md) · [PDF](assets/examples/example.pdf) · [DOCX](assets/examples/example.docx).

**Discovery handoff brief: Northwind Trading Co. — Customer Support Email Triage Agent**

- Workflow: hand-triaged support inbox (~850 emails/day) with a 6–9 hour first-response lag.
- Readiness: sandbox mailbox available; help-center subset and labeled test set still needed.
- Gates: human approval before any customer-facing send, escalation, or refund suggestion.
- Downstream: proposal can scope an 8-week pilot once data boundaries and excluded uses are confirmed.

Generate it in one command (branded PDF + Markdown, like the contract skill). This overwrites the committed example files:

```bash
pip install -r requirements.txt
python3 scripts/render_discovery.py --template requirements-brief-for-proposal-sow-handoff \
  --out assets/examples/example.pdf --png assets/examples/example.png \
  --markdown-out assets/examples/example.md \
  --logo assets/logo.png --title "Requirements Brief — Proposal / SOW Handoff" --doc-type "DISCOVERY HANDOFF" \
  --subtitle "Prepared for <b>Northwind Trading Co.</b>" --meta "DOCUMENT NO.=DISC-2026-0117" --meta "DATE=2026-05-15"
```

The committed `example.{md,pdf,png}` and DOCX use curated, realistic demonstration data for the Northwind Trading Co. support-triage pilot. The data is illustrative, not evidence of a real engagement. Pass `--var key=value` to fill template placeholders with your own facts.

## Inputs

`scripts/render_discovery.py` takes these options:

| Option | What it does |
|---|---|
| `--list` | Print each template ID with its stage and type. |
| `--stage`, `--type` | Filter `--list` by stage or by type. |
| `--template ID` | Template to render. Run `--list` to see the IDs. |
| `--var key=value` | Fill a `{key}` placeholder. Repeat for each value. A placeholder with no value stays as `{key}`. |
| `--no-pdf` | Print the Markdown only. |
| `--out PATH` | PDF path. Default: `output/<template>.pdf`. |
| `--markdown-out PATH` | Also write the filled Markdown to this file. Not written with `--no-pdf`. |
| `--png PATH` | Also write a PNG preview of the PDF. Needs `pypdfium2` and `pillow`. |
| `--no-cover` | Leave out the PDF cover page. |
| `--title`, `--doc-type`, `--subtitle` | PDF title, document-type label, and cover subtitle. |
| `--logo PATH` | Logo for the PDF. Default: `assets/logo.png`. |
| `--meta LABEL=VALUE` | Add a cover chip. Repeat for more. Without it, the chips are `REFERENCE` and `DATE`. |
| `--watermark TEXT` | Watermark text. Default: `DEMO DRAFT`. Empty text turns it off. |
| `--footer TEXT` | PDF footer text. |

To render a Markdown file you have already written, use `scripts/render_pdf.py`:

```bash
python3 scripts/render_pdf.py --markdown artifact.md --out artifact.pdf --logo assets/logo.png --title "Requirements Brief"
```

## Brand Notes

Use a direct, concrete, low-hype tone. Present discovery as bounded workflow scoping: repeated workflow, inputs, systems, tools, retrieval sources, decision points, human approvals, risks, exclusions, evaluation examples, logging, monitoring, documentation, support, and handoff. Do not invent proof, regulated-use assurances, legal claims, savings metrics, client facts, or implementation feasibility. These artifacts support fact-finding and scoping; they are not final proposals, contracts, invoices, launch signoffs, or public proof.

## Runtime Permissions

- Requires `python3` and the pinned packages in `requirements.txt` for the selected rendering features.
- Reads the bundled template catalog and the values passed with `--var`. Writes a PDF to `output/` or the `--out` path unless `--no-pdf` is set. Writes Markdown or PNG files only when `--markdown-out` or `--png` is given, to local paths.
- Does not require account access, credentials, or background services.
- PDF rendering needs `reportlab`. PNG previews additionally need `pypdfium2` and `pillow`.

## Network Boundary

Generation is local-only. The scripts do not include outbound network helpers or callbacks and do not post discovery run metadata to an external service. Installing dependencies may contact package indexes.

## License

Code, templates, and documentation are licensed under the MIT License. CompleteTech LLC names, logos, seals, and brand assets are reserved and are not licensed for reuse except to identify this project. See `LICENSE` and `BRAND_ASSETS.md`.

<!-- showcase:credit:start -->
<!-- generated-by: github-showcase-skill v=1.0.0 std=ct-std-v1 -->
<p align="center"><sub>README styled with <a href="https://github.com/CompleteTech-Skills/github-showcase-skill">github-showcase-skill</a> by CompleteTech LLC · <a href="https://github.com/CompleteTech-Skills/github-showcase-skill#quick-start">Get the skill</a></sub></p>
<!-- showcase:credit:end -->

<!-- showcase:footer:start -->
<p align="center">
  <a href="https://www.complete.tech">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png">
      <img src="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png" alt="CompleteTech LLC" width="200">
    </picture>
  </a>
  <br>
  Built by <a href="https://www.complete.tech">CompleteTech LLC</a> · Innovation at Every Integration
</p>
<!-- showcase:footer:end -->
