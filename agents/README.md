# Agent Invocation Policy

`agents/openai.yaml` configures how Codex invokes `agentic-discovery-skill`. Its settings are intentional and should remain unchanged unless the repository owner decides to change the invocation policy.

## Intentional Codex Policy

In [openai.yaml](openai.yaml), `policy.allow_implicit_invocation: false` disables automatic (implicit) invocation in Codex. Users must explicitly name the skill when they want discovery or scoping artifacts drafted, keeping pre-sale scoping opt-in and preventing the skill from triggering unexpectedly during unrelated work.

The `interface` metadata fields (`display_name`, `short_description`, and `default_prompt`) and the explicit activation key (`$agentic-discovery-skill`) are preserved as declared in [openai.yaml](openai.yaml).

### Synthetic Example in Codex

```text
Use $agentic-discovery-skill to choose and draft the right discovery artifact for Northwind Trading Co.'s customer support ticket triage workflow.
```

The activation key (`$agentic-discovery-skill`) matches `interface.default_prompt` in [openai.yaml](openai.yaml). Replace the synthetic client and workflow details with verified facts during real discovery.

## Other Harnesses

`policy.allow_implicit_invocation: false` is a Codex-specific setting in `agents/openai.yaml`. The other six harnesses referenced in issue #8—`claude-code`, `copilot-cli`, `hermes`, `openclaw`, `opencode`, and `pi`—cannot be assumed to read or enforce this setting.

This repository does not claim that those harnesses enforce `agents/openai.yaml` or share a single invocation syntax. If you use any of those harnesses, explicitly select `agentic-discovery-skill` through your harness's supported mechanism and follow [SKILL.md](../SKILL.md) for scope, templates, local-only execution, and workflow rules.

## Selection Is Not Action Approval

Explicitly selecting or invoking this skill only allows Codex or another harness to help scope an opportunity and draft local discovery artifacts. It does not grant permission to:

- send external communications or messages,
- publish or share artifacts,
- execute production changes, purchases, or data exports, or
- treat a draft as an approved proposal, contract, invoice, or launch signoff.

Keep all human approval gates documented in [SKILL.md](../SKILL.md) in place before acting on any draft.
