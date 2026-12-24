---
name: github
description: "GitHub via gh CLI: PRs, issues, reviews, repos, auth."
version: 2.2.0
author: Ben Barclay (benbarclay), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [github, gh, git, pull-requests, issues, code-review, repos, auth, ci]
    category: software-development
    related_skills: [codebase-inspection, requesting-code-review]
---

# GitHub

Work GitHub end to end with the `gh` CLI (REST fallback where noted): auth,
issues, the PR lifecycle, issue-to-PR delivery, code review, and repo
management. This skill consolidates six former skills; each workflow lives
complete in its reference file — ALWAYS read the matching reference before
starting that workflow, the body below only routes.

## Routing

| Task | Read first |
|---|---|
| Auth broken / new machine / token or SSH setup / gh login | `references/auth.md` |
| Create, triage, label, assign, close issues | `references/issues.md` |
| Branch, commit, open PR, watch CI, merge | `references/pr-workflow.md` |
| Rebase a fork feature onto parent upstream (stale `origin/main`); do not PR the parent until the user approves | `references/pr-workflow.md` §8 (long-lived fork) |
| Carry an ISSUE to a verified PR (full delivery loop) | `references/issue-to-pr.md` |
| Review someone's PR: diffs, inline comments, verdict | `references/code-review.md` |
| Clone/create/fork repos, remotes, releases | `references/repo-management.md` |
| CI failed / idle GitLab steps / GitLab mirror auth | `references/ci-troubleshooting.md` |
| DataKnife reusable CI catalog (`sunobe`; short names, GitHub vs GitLab split, wait_for titles, GitHub-first SemVer tags) | `references/ci-catalog.md` |
| Org GitHub Project v2 / scheduled Open PRs board / close leftover board PRs (home is `DataKnifeAI/.github`, not a product repo) | `references/org-projects.md` |
| Org lockdown audit/apply CI in `DataKnifeAI/.github` (PR tests only; PAT apply on schedule) | `references/org-lockdown.md` |
| DataKnife org portfolio (`dataknife.ai` featured work / catalog) | `references/org-site.md`; mock first (`ui-mock`) |
| DataKnife GitLab subgroups, project transfer, EOL GitLab inventory | load `dataknife-gitlab` |
| Live OpenRouter / which models a DataKnife service uses | `references/openrouter-models.md` |

Supporting assets: `scripts/gh-env.sh` + `scripts/git-credential-token.py`
(auth helpers), `scripts/merge-on-sayagaki.sh` (squash-merge on `dkai-sayagaki`
APPROVE — spawn when the PR opens; notify-started turns cannot `gh pr merge`),
`templates/` (PR bodies, bug report, feature request),
`references/ci-troubleshooting.md`, `references/conventional-commits.md`,
`references/github-api-cheatsheet.md`, `references/org-projects.md` (org Project
v2 + scheduled board sync), `references/org-lockdown.md` (org lockdown CI), `references/org-site.md` (org portfolio), `references/review-output-template.md`,
`references/openrouter-models.md` (live OpenRouter pins vs git defaults).

## Core discipline (applies to every workflow)

- Preflight once per session: `gh auth status` — if it fails, go to
  `references/auth.md` before anything else.
- Prefer `gh` over raw REST; drop to `gh api` only for endpoints the
  porcelain lacks (the cheatsheet lists them).
- GitHub Actions expressions need `${{ }}`. `${ vars.X }` / `${ secrets.X }` is a literal string (jobs queue on a label that does not exist, secrets never inject). Match family YAML that already uses `${{ }}` before blaming runners.
- Never report CI green without checking `gh pr checks` yourself; never
  claim merged without verifying `state,mergedAt`.
- Pass `-R owner/repo` (or run from that clone) on every `gh pr` call —
  porcelain uses the cwd remote, so a number that exists in a sibling repo returns that sibling (MERGED or open) instead of the product PR, or "Could not resolve to a PullRequest". Always pin `-R DataKnifeAI/<product>` when cwd is not that clone. `owner/repo` is `git remote get-url origin` (strip `.git`), never the clone or worktree directory name — a folder `kith` can track `DataKnifeAI/nojutsu`, and `-R DataKnifeAI/kith` 404s. `gh event listen --resource` must use that same origin slug (`https://github.com/<origin-slug>/pull/N`); a listen on the clone folder waits on the wrong repo. `gh pr view -R owner/repo` without `<number|url|branch>` errors `argument required when using the --repo
  flag` — pass the PR number or the branch as a positional (`gh pr view ci/topic -R owner/repo`). `--head owner:branch` is for `gh pr create` / `gh pr list`, not `view`.
- DataKnife agent instructions: repo-root `AGENTS.md` only (org text in
  `DataKnifeAI/.github`, skills in `DataKnifeAI/agent-skills`). Do not add
  `CLAUDE.md`, `.cursorrules`, Copilot instruction copies, Cursor rule forks,
  a `rules/` tree, or vendored `.mdc`. A thin `.mdc` pointer is still a second
  instruction home — drop it; stack-specific lines go in that product
  `AGENTS.md`. Cursor/Coder `install-skills.sh` into `.cursor/skills` is an
  adapter, not the instruction source. `make validate` on agent-skills checks
  `skills/*/SKILL.md` only — do not restore a `rules/*.mdc` gate. Strip leftover `.cursor/rules/dataknifeai-common.mdc` when that product is already in scope; do not bulk-delete across the org. Close leftover “vendor dataknifeai-common” PRs — they add the files this alignment deletes; do not merge them. Fold origin `AGENTS.md` guardrails in full (not the first sentence) and at least one local no-secrets bullet when dropping the alwaysApply `.mdc` — a URL-only pointer stamps as lost security. Omit empty `## This repository`. Product docs named `COPILOT_*` / `CURSOR_*` are not instruction files; leave them. Skip non-org forks (push 403 to upstream) — that is not a default-branch miss. If `write_file` of `AGENTS.md` is permission-blocked, stop and wait — do not retry the same write via `terminal`, `patch`, or a script, and do not ship links to a file that is not on the branch. User **retry approval** after that timeout is the grant. After a grant, `read_file` the live file in full before overwrite — a write without that read is `stale_write_blocked`. Org-meta `agent-skills` has no Sayagaki workflow — squash-merge only when the user asked to land that alignment. `DataKnifeAI/.github` has catalog `ci.yml` + `sayagaki-review.yml`; spawn `merge-on-sayagaki.sh` after APPROVE on HEAD. Product repos with no `review.yml` / `sayagaki-review.yml`, and catalogs whose Actions stay frozen (0 checks despite workflow files), never produce `dkai-sayagaki` — list them and wait. Do not re-spawn `merge-on-sayagaki.sh` 15m waiters on that leftover: they exit 3 (`timeout waiting for dkai-sayagaki`) with no stamp. Exit 2 `head moved: want … have …` after a follow-up push is expected; spawn the replacement waiter after that push (a notify turn that already has the local fix may push). The same exit with `want` a prefix of `have` is an abbreviated SHA, not a moved HEAD — re-spawn with the 40-hex `headRefOid` immediately; do not treat it as a new push. A user-authored **go** or **proceed** after that list is merge-without-stamp for the remaining docs PRs you named (still cap 5 then pause). Do not treat a batch **go**/**proceed** as landing a frozen reusable catalog unless the user named that repo. After a 5-loop pause, **go** or **proceed** starts a new 5-count and is convert of the next unstamped product family (one PR, wait GitHub Sayagaki) plus any named 0-check org-meta. After local no-secrets bullets exist and the empty `## This repository` is gone, a later GitHub round that restamps “lost security” citing the org-URL line is leftover (`@sayagaki approve`); do not restore `.mdc` or duplicate the bullets. Depth: `references/repo-management.md` (Agent instructions).
-  After a sibling train lands, rebase the still-open PR onto the new main
  (do not merge-commit the base in). Force-push only with
  `--force-with-lease=refs/heads/<branch>:<last-known-remote-sha>` after
  local tests; see `references/pr-workflow.md` §8. Squash+delete-branch
  drops the PR head: `gh pr view` on that number stays MERGED; a later
  push of the same branch name is a new ref — open a new PR from
  `origin/main`, do not keep committing on the merged feature branch.
  A follow-up commit still local when squash landed is not in `origin/main` —
  cherry-pick that tip onto a new branch from fetched `origin/main` immediately;
  do not push more onto the merged feature branch even if the remote name still
  exists.
  If a merge waiter is already watching HEAD and the open product ask is still
  larger than that SHA, stop the waiter before it squash-merges — skip-only can
  land while apply-when-stopped is still local. Remaining work is a new PR from
  `origin/main` after the incomplete squash, not more commits on the merged head.
  After a push meant to update a PR, `gh pr view --json state,headRefOid`
  and compare `headRefOid` to `git rev-parse HEAD`. Re-read until they
  match before `gh event listen` — porcelain can still report the previous
  SHA for a few seconds after a successful push, and a listen that starts
  then can return the old review. `state: MERGED` or a stale SHA that
  never catches up means the push did not attach — fetch `origin/main`,
  rebase, force-with-lease, `gh pr create`. A successful `git push` is not
  proof the open PR moved.
  A clone whose `remote.origin.fetch` is only `main` will not create
  `origin/<feature>` on `git fetch origin <branch>` — that object is
  FETCH_HEAD. Fetch
  `+refs/heads/<branch>:refs/remotes/origin/<branch>` (or `pull/N/head`)
  before `worktree add origin/<branch>`.
  Do not `git rebase origin/main` a PR whose history is the initial
  commit replayed onto a rewritten main — abort and cherry-pick the **tip**
  (last commit that is the actual change) onto fetched `origin/main`.
  Overlapping lockfile PRs are a queue: merge one, then cherry-pick the
  next tip onto the new main and wait CI + `dkai-sayagaki` on **that** SHA.
  GitHub MERGEABLE on two lockfile heads against the same parent is not
  independence. Closing overlapping Dependabot groups is not picking a
  months-old winner; let Dependabot open one fresh bump and do not merge
  those new PRs unless the user asked for the fresh group.
  Pin Actions `uses:` to a live ref (`@main` or a tag) when callers
  already track the default branch — do not invent a SHA pin. If a SHA
  is unavoidable, it must be `git ls-remote origin refs/heads/<live-ref>`
  (full 40 hex), never the last local feature commit.
- `mergeable: UNKNOWN` right after a push **or a sibling squash**, and `CONFLICTING` plus a stale `headRefOid` right after a rebase force-with-lease, is GitHub still computing — re-read until `headRefOid` equals `git rev-parse HEAD` before reporting CONFLICTING. If files do not
  overlap and checks + `dkai-sayagaki` already match this SHA,
  `gh pr merge --squash --match-head-commit` can still land; verify
  `state,mergedAt`. If they share a lockfile, replay the next tip first.
- GitHub `reviewDecision: CHANGES_REQUESTED` from CodeRabbit is not a Sayagaki stamp. Resolving threads does not clear it; admin-merge or a new approving review does. For DataKnife product PRs, appraise with `sayagaki`, not Bugbot or CodeRabbit. For `dkai-sayagaki`, the latest review on **this** `headRefOid` is the stamp — `reviewDecision` can stay empty or CHANGES_REQUESTED because GitHub keeps an older request next to a later APPROVE.
- `issue_comment` and `pull_request_review_comment` workflows load from the **default branch**, not the PR head. A command comment (`@bot approve`) on a PR whose workflow file is not yet on `main` posts and starts no run. Prove with `gh run list --event issue_comment` whose `createdAt` is after the comment before waiting or claiming the command ran — an older skipped run can look newest for a few seconds. DataKnife re-review after the two-round stop or per-PR hour cap is a whole-line `@sayagaki review` (load `sayagaki`), not `gh run rerun` and not `again:` keyed to a PR number on the product caller. Asking to enable that workflow so review/commands run is merge of the caller PRs onto default; verify `state,mergedAt` and the file on `origin/main`. git refuses a second worktree of a branch already checked out — commit in that checkout, or worktree a branch that is not in use. If the clone is on an unrelated product branch, `git worktree add -B ci/<topic> <scratch>/wt-<repo> origin/main` for CI/caller work; do not fold it into the feature checkout.
- Read full context before writing: `gh issue view --comments` /
  `gh pr view --comments` — decisions live in threads, not titles.
- An APPROVE review does not resolve conversation threads. List `reviewThreads` and `resolveReviewThread` with the user `gh` token; REST has no equivalent, and Actions `GITHUB_TOKEN` is often `FORBIDDEN`. A GitHub App token needs Contents write as well as Pull requests write for that mutation — read live installation `permissions` after install; the registration form is not the grant, and the org must Accept new permissions.
- Sweep for duplicates before creating anything:
  `gh pr list --search` / `gh issue list --search`.
  Org-wide open-PR inventory: `gh search prs --json` has no `reviewDecision`
  field — use GraphQL `organization.repositories.pullRequests`. `gh project list
  --owner` needs `read:project`; if that scope is missing, dump PRs via GraphQL
  and do not refresh token scopes unless the user asked. Scheduled **writes** to
  an org Project v2 live in `DataKnifeAI/.github` (not a product repo, not a new
  slug): mint a dkai-sayagaki installation token (`create-github-app-token@v2`,
  `owner: DataKnifeAI`); `GITHUB_TOKEN` cannot write org projects. Grant then
  Accept Organization Projects write on that app. Mint the token only on
  `schedule` / `workflow_dispatch`. In Actions, `gh project item-edit` must use
  node IDs (`--id` / `--project-id` / `--field-id` / `--single-select-option-id`)
  — laptop `--url --field --value` is not guaranteed on hosted runners. Depth:
  `references/org-projects.md`.
-  When the work is complete and the agent is confident, create the commit and
  pull request without asking. This applies to every project, not only
  DataKnife. Do not wait for a "commit/PR" prompt. After `gh pr create` (or a push that updates HEAD), spawn
   `scripts/merge-on-sayagaki.sh owner/repo N <40-hex>` background with
   `persist_on_release` + `notify` on exit. The third arg is `git rev-parse HEAD`
   or `gh pr view --json headRefOid` (full 40 hex) — the script exact-compares
   to GitHub `headRefOid`; a short SHA from `git log --oneline` exits 2
   `want <prefix> have <full>` even when HEAD did not move. That shell
   squash-merges when `dkai-sayagaki` APPROVE lands on this SHA — do not wait
   for a follow-up chat message. Agent notify-started turns still cannot `gh pr merge` (including a
   merge-script notify with exit 2). A local product fix on that turn is
   committed, `git push`'d, and the waiter re-spawned on the new 40-hex SHA
   — do not wait for a user-authored go. Do not push secrets, `.env`, or
   unrelated dirt. After a whole-line `@sayagaki approve`, do not spawn the waiter
   until `reviews[]` has `APPROVED` on this `headRefOid` — `gh event listen`
   can return the previous `CHANGES_REQUESTED` while the issue_comment job is
   still running, and the script then exits 2 on that old stamp. Pass `workdir`
   or `git -C` on every peel `git push`/`commit`: a session cwd in the archived
   mono 403s even when the worktree `origin` is the peel. Unattended commits
   whose message mentions `docker rm` / `rm -f` can be blocked as container
   destruction — describe the reuse without those tokens in the subject. On those
  turns do not `python3 -c` / `bash -c` / `zsh -c` — unattended mode flags
  `-c`/`-e` as dangerous; parse with `gh … --jq` and `glab ci list`. Do not
  merge under `CHANGES_REQUESTED` on this SHA. If the script exits 2, grep the cited evidence on HEAD before treating it as a product defect. A stamp that an import list dropped still-used constants is leftover when rustfmt only reordered the list — grep live uses; `make ci` compiled is the proof; leftover-approve, do not delete the imports. A `Diff: truncated` GitHub stamp that files/markup/GitOps env are missing is leftover when those paths are already on HEAD — leftover-approve, wait for `reviews[]` APPROVED on this `headRefOid`, then squash; do not push a dummy SHA. Confirmed product defects: fix, push, and re-spawn (notify turn included when the fix is local). Exit 1 `HTTP 502` from `api.github.com/graphql` is a dropped listen — re-read `state,headRefOid`; if OPEN and the SHA is unchanged, re-spawn the waiter on the same 40-hex; do not treat 502 as `CHANGES_REQUESTED`. Exit 3 after a ~20s green `review / review` plus issue comment **Verdict: skipped** (`N model reviews … cap N`) is the per-PR hour cap, not a missing product fix — do not push another product SHA to unstick it. A notify or user-authored turn may post a whole-line `@sayagaki review` (recovery slot) then spawn the waiter once; do not re-spawn 900s on that SHA until `createdAt` is after that recovery comment (the bot skip comment is not recovery). Load `sayagaki`. After merge, verify `state,mergedAt`,
  then prove deploy (GitLab job **status** via `glab api` when Harbor/kubectl
  exists; do not invent GitLab) and retest the live path. On a MERGED PR, `gh pr checks`
  still lists the **pull_request** run — **Push to GitLab skipping** there is expected
  and is not the mirror. `gh pr checks --json` has no `conclusion` (fields: name, state,
  bucket, description, event, link, startedAt, completedAt, workflow). Wait `gh run list --commit <mergeSha>` (event **push**), then
  GitLab `publish` / `deploy-gateway` whose pipeline `sha` equals that merge. Catalog-only merges
  (sunobe) often have **no** GitLab pipelines — wait GitHub `Push to GitLab`
  success, then prove `dk-raas/dkai/devops/sunobe` `main` commit id equals the
  GitHub merge SHA and the mirrored files; empty `pipelines` is not a failed
  mirror. A prove that runs before that job finishes reads the previous GitLab
  `main`. Cap **5** merge+prove loops per task,
  then pause and check in. A user-authored **go** after that pause starts a
  new 5-count. Merge-after-APPROVE applies when `dkai-sayagaki` can stamp that repo —
  `DataKnifeAI/.github` has `sayagaki-review.yml`; spawn the waiter. Skip
  catalogs whose Actions stay frozen (0 checks despite workflow files). Still skip secrets,
  `.env`, `.cursor/`, and unrelated dirt; still appraise DataKnife diffs with
  Sayagaki before opening the PR when that repo has the workflow. After the PR is open, **wait for GitHub Sayagaki** (`dkai-sayagaki`
  on this SHA). Address `request_changes` until APPROVE. Cap **5** GitHub
  review rounds, then stop for a human. Do not merge under
  `CHANGES_REQUESTED`. Load `sayagaki`. Lint green is not the appraisal.
- UI work is an exception until the mock is approved: open a local HTML mock
  in `desktop_preview` first. Do not commit, PR, hosted-review, merge, or
  deploy that visual change until the user approves the mock. Then build,
  review, and open the PR. Load `ui-mock`.
- Start a product PR from fetched `origin/main`, not a leftover local feature
  or rename branch — see `references/pr-workflow.md` §1.
- After `git push -u origin HEAD` from a worktree, `gh pr create` can still
  abort with "must first push… or use --head" because porcelain may not see
  the tracking ref. Pass `--head owner:branch` and `-R owner/repo` (see
  `references/pr-workflow.md` §3).

## Verification

- The workflow's own reference file defines done for that task.
- Cross-cutting: every claim about remote state (CI, merge, release,
  issue state) is backed by a fresh `gh` read, never memory.
