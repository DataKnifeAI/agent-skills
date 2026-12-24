# DataKnife org GitHub Projects

Use when creating or updating an **organization** Project v2 (Open PRs board),
or adding a **scheduled** job that writes that board. Product-repo CI stays in
`references/ci-catalog.md`.

## Home

Org-wide Actions that are not a language/Harbor catalog live in
`DataKnifeAI/.github` (profile, community files, board sync, lockdown CI).
Do not create a new repo and do not hang the schedule on a product peel. Work
from a scratch worktree of fetched `origin/main`. Lockdown audit/apply is
`references/org-lockdown.md` (same tests-only PR job split; apply uses a PAT,
not the app).

## Auth

`GITHUB_TOKEN` cannot write organization Project v2 (`projects: write` on a
repo token is not enough).

1. Mint an **installation** token in Actions with
   `actions/create-github-app-token@v2` (same live pin as `sayagaki-review`)
   and `owner: DataKnifeAI`.
2. Reuse org `vars.SAYAGAKI_GH_APP_ID` + `secrets.SAYAGAKI_GH_APP_PRIVATE_KEY`
   (dkai-sayagaki). Do not register a second app, do not mint a PAT, and do not
   copy a private key from another checkout, cluster secret, or sibling `.env`.
3. Grant **Organization permissions → Projects: Read and write** on the app,
   then **Accept** on the org installation. The registration form is not the
   grant; GraphQL returns `INSUFFICIENT` / `Resource not accessible by
   integration` until Accept.
4. Split jobs: `pull_request` / `push` run unit tests only. Mint the app token
   only on `schedule` and `workflow_dispatch`.

`.github` has `sayagaki-review.yml`. Spawn `merge-on-sayagaki.sh` after
dkai-sayagaki APPROVE on HEAD.

## Sync procedure

1. GraphQL `organization.repositories.pullRequests` for **open** PRs (skip
   archived and forks). `gh search prs --json` has no `reviewDecision`.
2. GraphQL `organization.projectV2(number:)` for item ids, `isArchived`, and
   single-select field/option ids (Status, Family).
3. Add missing URLs (`gh project item-add --url --format json`). Unarchive if
   the PR reopened. Archive items whose PR is no longer open. Do not delete.
4. Set Status/Family from node IDs (see CLI below). Sync **all** open PRs;
   board **views** filter Dependabot/lockfile noise — do not omit those PRs in
   the writer.
5. Print a JSON summary (`open_prs`, `added`, `updated`, `archived`). Keep
   lane/family helpers unit-tested with no network.

### Lanes

Order: Changes requested → Conflicts → Checks failing → Ready → else In review.
`statusCheckRollup` `ERROR` is Checks failing, same as `FAILURE`.

### Family

`high-command*` → High Command; `*-mcp` → MCP; `bolster` / `agent-*` → Fleet;
else Org.

## CLI in Actions vs laptop

Laptop `gh` may accept `item-edit <number> --owner --url --field --value`.
GitHub-hosted runner `gh` may not. In the scheduled job always pass GraphQL
node IDs:

```bash
gh project item-edit --id "$ITEM_ID" --project-id "$PROJECT_ID" \
  --field-id "$FIELD_ID" --single-select-option-id "$OPTION_ID"
```

A missing option name is a setup error (`exit 2`), not a skip.

## Prove after merge

The `sync` job is `if: schedule || workflow_dispatch`. A `push` to `main` after squash is tests-only (`sync` SKIPPED) — do not treat that green run as a board write. Prove with:

```bash
gh workflow run sync-open-prs-board.yml -R DataKnifeAI/.github --ref main
gh run watch <id> -R DataKnifeAI/.github --exit-status
```

Then read the Sync board log for the JSON summary (`open_prs`, `added`, `updated`, `archived`).

## Board vs open PRs

`gh project item-list` can still show a CLOSED PR until the next sync archives it. GraphQL open `pullRequests` is the inventory; the board lags. After closing PRs, dispatch the workflow, wait for that summary, then re-list — do not wait for the hourly cron.

```bash
gh project item-list 1 --owner DataKnifeAI --format json --limit 200 \
  --jq '.items[] | [.status, .family, .content.repository, (.content.number|tostring), .title] | join("\t")'
```

## Close leftover

When asked to drop what we do not need: close overlapping Dependabot lockfile trains that are all CI-red (do not pick a winner; comment that Dependabot can open a fresh grouped bump) and stale Dependabot with failing checks. Do not `@dependabot ignore` unless the user asked to stop that dependency.

Keep product PRs whose files are still absent from default (`gh pr diff --name-only` vs `gh api repos/.../contents`). Keep OPEN org work with `CHANGES_REQUESTED` — that is not leftover.

Verify each close with `gh pr view N -R owner/repo --json state`, then dispatch sync and re-list the board.
