# Optional `.mdc` adapter

Org-wide agent defaults live in [`AGENTS.md`](../AGENTS.md) and
[DataKnifeAI/.github/AGENTS.md](https://github.com/DataKnifeAI/.github/blob/main/AGENTS.md).

Do **not** vendor this directory into product repos as the org default.
Product repos get a short root `AGENTS.md`. Keep a thin `.mdc` only when a
tool cannot read `AGENTS.md`.

## Layout

```text
rules/
  dataknifeai-common.mdc    # pointer, not a second copy of org text
  templates/
    project-override.mdc.example
```

## If a tool only loads `.mdc`

1. Copy [`dataknifeai-common.mdc`](dataknifeai-common.mdc) into the product repo at `.cursor/rules/dataknifeai-common.mdc` — it must stay a pointer at `AGENTS.md`.
2. Add stack-specific constraints in the product `AGENTS.md`, not a forked common rule.
3. When the org baseline changes, refresh the pointer file only if its text changed.

## Per-project overrides

Prefer product `AGENTS.md`. The example `.mdc` template is leftover for tools
that still need glob-scoped files.
