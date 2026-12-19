# Agent instructions

Shared skills for DataKnifeAI coding agents. The generic entry for every
product repo is a root `AGENTS.md` — see
[DataKnifeAI/.github/AGENTS.md](https://github.com/DataKnifeAI/.github/blob/main/AGENTS.md).

Do not add vendor-only instruction files (`CLAUDE.md`, `.cursorrules`, Copilot
instruction copies, Cursor rule forks) unless a tool cannot read `AGENTS.md`.

## This repository

Reusable skills (`skills/<name>/SKILL.md`). Prefer adding or extending a skill
here over a one-off copy in a product repo.

Optional Cursor/Coder install paths (Makefile, `scripts/install-skills.sh`)
are adapters. They are not the source of truth.

## Defaults

Follow org `AGENTS.md`. Do not vendor `.cursor/rules/dataknifeai-common.mdc`
as the org default. If a tool only loads `.mdc` rules, keep a thin pointer at
the product `AGENTS.md` — do not fork the org text into a vendor file.

## Images

- Do not use Bitnami images. Broadcom locked public Docker Hub pulls.
- Do not pick Broadcom-owned catalogs as CI or runtime bases.
- Prefer Docker official library images through Harbor (`harbor.dataknife.net/dockerhub/library/...`).
- GitLab kubectl jobs: pin `harbor.dataknife.net/dockerhub/alpine/k8s:<k8s-minor>`. Do not use `rancher/kubectl` as the job image. Do not pin `:latest` for deploy tooling.
