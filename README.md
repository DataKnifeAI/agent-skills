# DataKnifeAI agent skills

![Shared agent skills](docs/assets/agent-skills-hero.jpg)

Shared skills for DataKnifeAI coding agents. Generic instructions live in
repo-root [`AGENTS.md`](AGENTS.md). Org defaults:
[DataKnifeAI/.github/AGENTS.md](https://github.com/DataKnifeAI/.github/blob/main/AGENTS.md).

Do not add vendor-only copies (`CLAUDE.md`, `.cursorrules`, Copilot
instructions, Cursor rule forks) unless a tool cannot read `AGENTS.md`.

## Layout

```text
AGENTS.md
skills/
  <skill-name>/
    SKILL.md
    scripts/          # optional
rules/
  dataknifeai-common.mdc   # optional adapter for tools that only load .mdc
  templates/
```

## Adding a skill

1. Create `skills/<skill-name>/SKILL.md` with YAML frontmatter (`name`, `description`) and clear instructions.
2. Open a PR; keep scope to one new skill or one focused change per PR when possible.

## Shared defaults

Canonical org text is `AGENTS.md` (this repo + org `.github`). Do **not**
vendor `.cursor/rules/dataknifeai-common.mdc` as the org default. The `.mdc`
file in `rules/` is an optional pointer for tools that cannot read `AGENTS.md`.

## Optional install (Cursor / Coder workspaces)

Some workspaces load project skills from `.cursor/skills/<skill-name>/`
(or user skills from `~/.cursor/skills/`). That path is an adapter, not
the source of truth.

### Makefile

From a checkout of this repository:

```bash
make help                 # list targets (default)
make install              # ./.cursor/skills (symlinks)
make install-user
make dry-run
make list                 # skill directory names
make validate             # skills + rules
make clone-install        # optional: CLONE_URL=… CACHE=…
make clean-project        # rm -rf ./.cursor/skills
```

Subset: `make install ONLY=gh-cli,kubectl-cli`.

### Installer script

From a checkout of this repository:

```bash
./scripts/install-skills.sh              # ./.cursor/skills (symlinks)
./scripts/install-skills.sh --user       # ~/.cursor/skills
./scripts/install-skills.sh --only gh-cli,kubectl-cli
./scripts/install-skills.sh --copy       # copy trees instead of symlinks
```

Bootstrap skills from GitHub without cloning the full repo yourself (shallow clone to the cache, then symlink into `./.cursor/skills`):

```bash
bash -c 'curl -fsSL https://raw.githubusercontent.com/DataKnifeAI/agent-skills/main/scripts/install-skills.sh | bash -s -- --clone https://github.com/DataKnifeAI/agent-skills.git'
```

Use `--clone` with an internal mirror URL if your deployment mirrors this repo. Override the cache directory with `--cache DIR`. Run `./scripts/install-skills.sh --help` for all options.

### Manual install

If you prefer not to use the script: clone or submodule this repo, then symlink each `skills/<name>/` directory into `.cursor/skills/<name>/`, or install under `~/.cursor/skills/`.

Ensure `glab`, `gh`, `coder`, `kubectl`, and/or `rancher` are on `PATH` in the workspace image when those skills apply; the skills document CLI usage only.

## License

This repository is licensed under the Apache License 2.0 — see [LICENSE](LICENSE).
