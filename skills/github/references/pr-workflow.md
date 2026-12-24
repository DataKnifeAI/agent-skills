# GitHub Pull Request Workflow

Complete guide for managing the PR lifecycle. Each section shows the `gh` way first, then the `git` + `curl` fallback for machines without `gh`.

## Prerequisites

- Authenticated with GitHub (see `github-auth` skill)
- Inside a git repository with a GitHub remote

### Quick Auth Detection

```bash
# Determine which method to use throughout this workflow
if command -v gh &>/dev/null && gh auth status &>/dev/null; then
  AUTH="gh"
else
  AUTH="git"
  # Ensure we have a token for API calls
  if [ -z "$GITHUB_TOKEN" ]; then
    if _hermes_env="${HERMES_HOME:-$HOME/.hermes}/.env"; [ -f "$_hermes_env" ] && grep -q "^GITHUB_TOKEN=" "$_hermes_env"; then
      GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" "$_hermes_env" | head -1 | cut -d= -f2 | tr -d '\n\r')
    elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
      GITHUB_TOKEN=$(uv run python "${HERMES_HOME:-$HOME/.hermes}/skills/github/github-auth/scripts/git-credential-token.py")
    fi
  fi
fi
echo "Using: $AUTH"
```

### Extracting Owner/Repo from the Git Remote

Many `curl` commands need `owner/repo`. Extract it from the git remote:

```bash
# Works for both HTTPS and SSH remote URLs
REMOTE_URL=$(git remote get-url origin)
OWNER_REPO=$(echo "$REMOTE_URL" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
OWNER=$(echo "$OWNER_REPO" | cut -d/ -f1)
REPO=$(echo "$OWNER_REPO" | cut -d/ -f2)
echo "Owner: $OWNER, Repo: $REPO"
```

---

## 1. Branch Creation

This part is pure `git` — identical either way:

```bash
# Make sure you're up to date
git fetch origin
git checkout main && git pull --ff-only origin main

# Create and switch to a new branch
git checkout -b feat/add-user-authentication
```

Branch from a **fresh `origin/main`**, not a local feature/rename branch that
still looks like HEAD — that branch can be merged on GitHub while the checkout
is stale. Confirm with `git log origin/main -1` after fetch. If the clone is
already on an unrelated product branch, `git worktree add -B ci/<topic>
<scratch>/wt-<repo> origin/main` instead of committing the CI/caller change
there. Lint backfill for a red named job is `ci/lint-green` from `origin/main`
in that worktree — do not dirty the product clone, do not add `review.yml`, and
do not fold it into a leftover enablement branch. A request to add tests if
missing is not merge and not a family-caller enablement.

If `git pull` aborts because untracked `.cursor/rules/*.mdc` would be
overwritten, remove or move the untracked copy — vendor files on `origin/main`
are the source of truth, not the local duplicate.

Do not commit `Cargo.lock` package-block reordering from `make ci` / `cargo`
unless dependencies actually changed — restore with `git checkout -- Cargo.lock`.
If the crate is already in the workspace lock (for example `http` via axum),
add only that crate name to the package `dependencies` array after restore —
do not `cargo generate-lockfile` for a one-line dep.

Branch naming conventions:
- `feat/description` — new features
- `fix/description` — bug fixes
- `refactor/description` — code restructuring
- `docs/description` — documentation
- `ci/description` — CI/CD changes

## 2. Making Commits

When the work is complete and the agent is confident, commit and open the PR
without asking — every project, not only DataKnife. After `gh pr create`, spawn
`scripts/merge-on-sayagaki.sh owner/repo N $(git rev-parse HEAD)` (`persist_on_release`, `notify`
on exit) so APPROVE squash-merges without a follow-up chat. Pass the full 40-hex
oid, not `git log --oneline` — the script exact-compares to `headRefOid`. Verify
`state,mergedAt`, then check deploy and retest. Cap **5** merge+prove loops per task, then pause and check in.
A user-authored **go** after that pause starts a new 5-count. After you listed
0-check leftovers (no `review.yml`, or frozen Actions) and asked, **go** is
merge-without-stamp for that list (still cap 5); skip a frozen reusable catalog
unless the user named that repo. Do not merge under `CHANGES_REQUESTED`. Do
not include secrets, `.env`, `.cursor/`, or unrelated dirt.

Use the agent's file tools (`write_file`, `patch`) to make changes, then commit.
`patch` a **file** path. A worktree or repo directory as `path` fails to read — replace per file, even for the same string.

```bash
# Stage specific files
git add src/auth.py src/models/user.py tests/test_auth.py

# Commit with a conventional commit message
git commit -m "feat: add JWT-based user authentication

- Add login/register endpoints
- Add User model with password hashing
- Add auth middleware for protected routes
- Add unit tests for auth flow"
```

Commit message format (Conventional Commits):
```
type(scope): short description

Longer explanation if needed. Wrap at 72 characters.
```

Types: `feat`, `fix`, `refactor`, `docs`, `test`, `ci`, `chore`, `perf`

## 3. Pushing and Creating a PR

### Push the Branch (same either way)

```bash
git push -u origin HEAD
```

### Create the PR

**With gh:**

```bash
gh pr create \
  -R owner/repo \
  --head owner:feat/add-user-authentication \
  --title "feat: add JWT-based user authentication" \
  --body "## Summary
- Adds login and register API endpoints
- JWT token generation and validation

## Test Plan
- [ ] Unit tests pass

Closes #42"
```

Always pass `-R owner/repo`. After a successful `git push -u origin HEAD` from a worktree, porcelain can still abort with "must first push the current branch… or use the --head flag" — pass `--head owner:<branch>` rather than retrying the push.

After the push, `gh pr view N -R owner/repo --json state,headRefOid` and match `headRefOid` to `git rev-parse HEAD`. Re-read until they match before `gh event listen` — porcelain can still show the pre-push SHA for a few seconds after a successful push **or force-with-lease**, and a listen that starts then returns the old review. If `state` is MERGED (or OPEN is missing and `headRefOid` is not HEAD), that number is not this follow-up: `git fetch origin`, rebase onto `origin/main`, force-with-lease, then `gh pr create`. Do not keep committing on a squash-deleted feature branch just because `git push` accepted the same name.

Options: `--draft`, `--reviewer user1,user2`, `--label "enhancement"`, `--base develop`

**With git + curl:**

```bash
BRANCH=$(git branch --show-current)

curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/$OWNER/$REPO/pulls \
  -d "{
    \"title\": \"feat: add JWT-based user authentication\",
    \"body\": \"## Summary\nAdds login and register API endpoints.\n\nCloses #42\",
    \"head\": \"$BRANCH\",
    \"base\": \"main\"
  }"
```

The response JSON includes the PR `number` — save it for later commands.

To create as a draft, add `"draft": true` to the JSON body.

## 3b. Wait for Sayagaki (DataKnife PRs)

After `gh pr create` or a push to an open DataKnife PR, load `sayagaki` and:

1. Wait for the **Sayagaki review** check on this SHA. Prefer
   `gh event listen --resource <pr-url> --event com.github.pull_request.review.submitted.v1`
   then `gh pr view N -R owner/repo --json reviews,reviewDecision,headRefOid`.
   `--timeout 15m` exceeds the terminal 600s foreground cap — start it
   background (`notify` on exit) and `process_manage wait`. The latest review
   author must be `dkai-sayagaki` and `commit` must match `headRefOid`. `fmt` /
   `cargo test` / `kustomize` green is not the appraisal. A push log of
   `Bypassed rule violations … Cannot create ref due to creations being
   restricted` is not a failed push when the branch exists and `ls-remote`
   shows HEAD.
2. Read the review body and inline threads. Grep cited evidence on HEAD.
3. APPROVE or comment-with-notes: continue. Do not wait for a follow-up
   chat message to merge. After the PR is open, spawn
   `scripts/merge-on-sayagaki.sh owner/repo N $(git rev-parse HEAD)` (`persist_on_release`,
   `notify` on exit). The shell squash-merges when `dkai-sayagaki` APPROVE
   is on this SHA. Agent notify-started turns still cannot `gh pr merge`.
   If the script exits 2 (`CHANGES_REQUESTED` or `head moved: want … have …`),
   fix product defects, push, and re-spawn on the new SHA — including from
   the waiter's notify when the fix is already local. Exit 2 with `want` a
   prefix of `have` is an abbreviated SHA, not a moved HEAD: re-spawn with
   the 40-hex `headRefOid` immediately. Exit 1 `HTTP 502` GraphQL is a
   dropped listen: if OPEN and `headRefOid` still matches, re-spawn the same
   40-hex. Exit 3 `timeout waiting for dkai-sayagaki` plus empty `gh pr checks`
   and no `review.yml` is a 0-check leftover: list it and wait for **go**; do
   not start another 15m waiter. Exit 3 plus a ~20s green `review / review`
   and **Verdict: skipped** (`N model reviews … cap N`) is the per-PR hour
   cap: post whole-line `@sayagaki review`, then spawn the waiter once — do
   not push a product SHA and do not re-spawn until after that recovery
   comment. Verify `state,mergedAt` from the script output or a fresh
   `gh pr view`.
4. `request_changes`: fix confirmed product defects, commit, push, re-wait.
   Each push after the first open is another round. Do not replay a prescribed
   fix that already FailedMounted or was denied live — compensating control +
   re-wait still counts as a round. Laptop `comment` is not the GitHub stamp.
5. Cap **5** GitHub rounds, then stop and hand leftovers to a human. Do not
   merge under `CHANGES_REQUESTED`. After merge, inspect the GitLab pipeline (and the job log past the language tests) — GitHub Push-to-GitLab success is not Harbor/deploy green. `gh pr checks` on a MERGED PR still shows the pull_request run's **Push to GitLab skipping**; wait the merge SHA's **push** workflow run, then GitLab `publish` + `deploy-gateway` on that SHA.

Non-DataKnife PRs: wait for the repo's required review check the same way if
one exists; otherwise CI (section 4) is enough.

## 4. Monitoring CI Status

### Check CI Status

**With gh:**

```bash
# One-shot check
gh pr checks

# Watch until all checks finish (polls every 10s)
gh pr checks --watch
```

Right after a force-with-lease, `gh pr checks` can exit 1 with "no checks
reported on the '<branch>' branch" while GitHub is still attaching the run —
wait ~20s then `--watch`; empty is not a failed suite and not a skip.

`push` and `pull_request` often both enqueue the same workflow on one SHA. For
named lint/unit, one `success` is the gate; a queued duplicate is not a failure.
Do not wait on GitLab mirror, Trivy, or e2e when the ask was lint backfill.

**With git + curl:**

```bash
# Get the latest commit SHA on the current branch
SHA=$(git rev-parse HEAD)

# Query the combined status
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/status \
  | python -c "
import sys, json
data = json.load(sys.stdin)
print(f\"Overall: {data['state']}\")
for s in data.get('statuses', []):
    print(f\"  {s['context']}: {s['state']} - {s.get('description', '')}\")"

# Also check GitHub Actions check runs (separate endpoint)
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/check-runs \
  | python -c "
import sys, json
data = json.load(sys.stdin)
for cr in data.get('check_runs', []):
    print(f\"  {cr['name']}: {cr['status']} / {cr['conclusion'] or 'pending'}\")"
```

### Poll Until Complete (git + curl)

```bash
# Simple polling loop — check every 30 seconds, up to 10 minutes
SHA=$(git rev-parse HEAD)
for i in $(seq 1 20); do
  STATUS=$(curl -s \
    -H "Authorization: token $GITHUB_TOKEN" \
    https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/status \
    | python -c "import sys,json; print(json.load(sys.stdin)['state'])")
  echo "Check $i: $STATUS"
  if [ "$STATUS" = "success" ] || [ "$STATUS" = "failure" ] || [ "$STATUS" = "error" ]; then
    break
  fi
  sleep 30
done
```

## 5. Auto-Fixing CI Failures

When CI fails, diagnose and fix. This loop works with either auth method.

### Step 1: Get Failure Details

**With gh:**

```bash
# List recent workflow runs on this branch
gh run list --branch $(git branch --show-current) --limit 5

# View failed logs
gh run view <RUN_ID> --log-failed
```

**With git + curl:**

```bash
BRANCH=$(git branch --show-current)

# List workflow runs on this branch
curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  "https://api.github.com/repos/$OWNER/$REPO/actions/runs?branch=$BRANCH&per_page=5" \
  | python -c "
import sys, json
runs = json.load(sys.stdin)['workflow_runs']
for r in runs:
    print(f\"Run {r['id']}: {r['name']} - {r['conclusion'] or r['status']}\")"

# Get failed job logs (download as zip, extract, read)
RUN_ID=<run_id>
curl -s -L \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/actions/runs/$RUN_ID/logs \
  -o ~/.hermes/cache/scratch/ci-logs.zip
cd ~/.hermes/cache/scratch && unzip -o ci-logs.zip -d ci-logs
```

Then `read_file` the job logs under `ci-logs/` (`search_files` for `error|FAILED` there finds the failing step).

### Step 2: Fix and Push

After identifying the issue, use file tools (`patch`, `write_file`) to fix it:

```bash
git add <fixed_files>
git commit -m "fix: resolve CI failure in <check_name>"
git push
```

### Step 3: Verify

Re-check CI status using the commands from Section 4 above.

### Auto-Fix Loop Pattern

When asked to auto-fix CI, follow this loop:

1. Check CI status → identify failures
2. Read failure logs → understand the error
3. Use `read_file` + `patch`/`write_file` → fix the code
4. `git add . && git commit -m "fix: ..." && git push`
5. Wait for CI → re-check status
6. Repeat if still failing (up to 3 attempts, then ask the user)

## 6. Merging

Do not run `gh pr merge` (or any remote write) on a turn that started from a
background process notification. Merge after APPROVE is
`scripts/merge-on-sayagaki.sh` spawned when the PR opens — not a follow-up
chat message. Do not retry merge from the notify turn.

**With gh:**

```bash
# Squash merge + delete branch (cleanest for feature branches).
# Pin the head so a concurrent push cannot land under you.
# Do not pass --yes — this gh rejects unknown flags and aborts the rest of a script.
gh pr merge N -R owner/repo --squash --delete-branch --match-head-commit "$HEAD_OID"

# Bypass branch protection / CHANGES_REQUESTED only when the user authorized that merge
# (DataKnife family enablement: leftover @main pin stamp is allowed).
gh pr merge N -R owner/repo --squash --admin --delete-branch --match-head-commit "$HEAD_OID"

# Enable auto-merge (merges when all checks pass)
gh pr merge --auto --squash --delete-branch
```

**With git + curl:**

```bash
PR_NUMBER=<number>

# Merge the PR via API (squash)
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER/merge \
  -d "{
    \"merge_method\": \"squash\",
    \"commit_title\": \"feat: add user authentication (#$PR_NUMBER)\"
  }"

# Delete the remote branch after merge
BRANCH=$(git branch --show-current)
git push origin --delete $BRANCH

# Switch back to main locally
git checkout main && git pull origin main
git branch -d $BRANCH
```

Merge methods: `"merge"` (merge commit), `"squash"`, `"rebase"`

### Enable Auto-Merge (curl)

```bash
# Auto-merge requires the repo to have it enabled in settings.
# This uses the GraphQL API since REST doesn't support auto-merge.
PR_NODE_ID=$(curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER \
  | python -c "import sys,json; print(json.load(sys.stdin)['node_id'])")

curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/graphql \
  -d "{\"query\": \"mutation { enablePullRequestAutoMerge(input: {pullRequestId: \\\"$PR_NODE_ID\\\", mergeMethod: SQUASH}) { clientMutationId } }\"}"
```

## 7. Complete Workflow Example

```bash
# 1. Start from clean main
git checkout main && git pull origin main

# 2. Branch
git checkout -b fix/login-redirect-bug

# 3. (Agent makes code changes with file tools)

# 4. Commit
git add src/auth/login.py tests/test_login.py
git commit -m "fix: correct redirect URL after login

Preserves the ?next= parameter instead of always redirecting to /dashboard."

# 5. Push
git push -u origin HEAD

# 6. Create PR (picks gh or curl based on what's available)
# ... (see Section 3)

# 7. Monitor CI (see Section 4)

# 8. Merge when green (see Section 6)
```

## 8. Rebase after the base moved

When the user says the blocking sibling is merged, verify `state,mergedAt`
first, then rebase — do not merge the new main into the feature branch.

```bash
git fetch origin
git rebase origin/main
# resolve, then:
git add <resolved-files>
GIT_EDITOR=true git rebase --continue
```

### Fetch a PR head when origin only tracks main

Many product clones fetch only `main`. `git fetch origin $branch` then
`worktree add origin/$branch` fails with invalid reference — the objects
landed in FETCH_HEAD, not `refs/remotes/origin/$branch`.

```bash
git fetch origin "+refs/heads/${branch}:refs/remotes/origin/${branch}"
# or, without needing the branch name:
git fetch origin "pull/${N}/head:refs/heads/${branch}"
```

Then `git worktree add -B "$branch" "$wt" origin/$branch` (or the local
ref from `pull/N/head`).

### Stale history vs rewritten main

If `git rebase origin/main` starts replaying the repo's initial commit, or
hundreds of files that are not the PR's subject, abort. That head is not a
linear delta on current main (Dependabot and old docs PRs often look like
this after a history rewrite).

### Long-lived fork feature vs parent upstream

`git rev-list --count HEAD..origin/main` = 0 only means the feature matches
the **fork's** default branch. If `origin` is an org fork, add the parent as
`upstream`, `git fetch upstream`, and measure `HEAD..upstream/main`. A fork
main that is an ancestor of upstream can still be tens of thousands of
commits behind while the feature looks "up to date".

Do not `gh pr create` against the **parent** (`upstream`) until the user
explicitly approves outreach. Open against origin; base on a local tracking
branch of `upstream/main`, not stale `origin/main`.

Do not replay dozens of feature commits onto that many upstream commits. In a
**worktree** (leave the original feature branch intact):

```bash
git worktree add -b feat/topic-rebase "$WT" origin/main
git -C "$WT" merge --squash <feature-branch>
git -C "$WT" commit -m "feat: …"
git -C "$WT" rebase --onto upstream/main origin/main
```

Pass an explicit `workdir` (or `cd` the clone) on every git command in a
session that also has sibling checkouts — a persisted shell cwd in another
repo will `worktree add` / `commit` in the wrong tree.

During that rebase, **ours is the onto target** (current upstream). When
upstream rewrote the same UI/docs/tests (moved paths, split a monolith),
keep ours and splice the feature's hooks. Taking theirs restores the old
tree. For modify/delete, follow the rename: drop the old path and port the
delta into the new one (`website/docs` → `apps/docs/content/en`,
`tests/run_agent` → `tests/agent`).

On unmerged paths, `git checkout --ours -- file` and `git apply --3way` fail
with "does not exist in index" — the path is not a single-stage blob.
Extract three versions and `git merge-file`:

```bash
git show HEAD:path > /tmp/ours
git show origin/main:path > /tmp/base   # old merge-base / fork main
git show <feature>:path > /tmp/theirs
git merge-file -p /tmp/ours /tmp/base /tmp/theirs > path
```

Then resolve leftover `<<<<<<<`. Unique new files from the squash usually
already applied; `git add` them and continue.

```bash
TIP=$(gh pr view N -R owner/repo --json commits --jq '.commits[-1].oid')
OLD=$(gh pr view N -R owner/repo --json headRefOid --jq .headRefOid)
git worktree add -B "$branch" "$wt" origin/main
git -C "$wt" cherry-pick "$TIP"
git -C "$wt" push --force-with-lease="refs/heads/${branch}:${OLD}" origin "HEAD:${branch}"
```

After the lease push, `headRefOid` must equal the worktree HEAD. Wait
`gh pr checks --watch` and `dkai-sayagaki` on **this** SHA before merge —
an APPROVE on the pre-cherry-pick SHA is stale.

### Serial lockfile / Dependabot trains

PRs that all rewrite `package-lock.json` (or `poetry.lock` / `Cargo.lock`)
are one queue: merge the first after CI+Sayagaki on that SHA, `git fetch
origin main`, cherry-pick the next tip, wait CI+Sayagaki on the new SHA,
merge. Do not squash two lockfile PRs back-to-back from the same parent.

### Close overlapping bump groups

When several open Dependabot PRs rewrite the same lockfile for different
version sets of the same tools, close them with a comment that Dependabot
should open one fresh group. Do not land a months-old winner. Fresh PRs
that appear after close are a new set — wait for the user before merging
them.

Push only after the crate/app tests you would have run before the rebase:

```bash
git push --force-with-lease=refs/heads/$BRANCH:$OLD_REMOTE_SHA origin HEAD:$BRANCH
```

Do not use bare `--force`. Pin the lease to the SHA GitHub still has (`gh pr view --json headRefOid` or `git ls-remote origin $BRANCH`) so a concurrent push is rejected instead of overwritten. Bare `--force-with-lease` (no SHA) after a rebase fails with `stale info` when `origin/<branch>` is missing or older than GitHub — `git ls-remote` then pin that object. When local is both ahead and behind the PR branch (rebased onto a newer main), lease against that **remote** SHA, not a local tracking ref that already moved.

**Conflict join:** keep both trains' behavior in the shared handler **and** in docs bullets (combine unique sentences; do not pick ours or theirs and drop `@sayagaki review` or the credit-skip line). After joining Rust
`#[cfg(test)]` modules, grep for doubled `#[test]` and leftover `<<<<<<<`
before `rebase --continue` — a Python/ours-theirs concat duplicates the
attribute even when markers are gone, and the next commit will not compile.
A single-file IDE `error[E0670]: async fn is not permitted in Rust 2015` is
the file linted without `--edition`; use crate `cargo test` / `clippy`.

Re-run `gh pr view --json mergeable,mergeStateStatus,headRefOid` and a fresh
`gh pr checks` after the lease push. Pending CI is not green. Porcelain can
still show `CONFLICTING` and the pre-rebase `headRefOid` for a few seconds —
re-read until `headRefOid` equals `git rev-parse HEAD`. Leftover inline
comments whose evidence quotes the pre-rebase matcher are not current;
gate on latest `dkai-sayagaki` `commit.oid` + `state`. Do not merge without `dkai-sayagaki` APPROVE on this SHA; the
merge-on-sayagaki shell is the unattended path after that stamp.

Squash merge with delete-branch removes the feature ref. The old PR number
stays MERGED; `gh pr view <n>` is not proof the follow-up is open. Sweep
`gh pr list --head <branch> --state open` and `git ls-remote origin` before
pushing more onto that name — GitHub treats a recreated branch as new.
Checkout `-B` from `origin/main` for the next pin or caller bump. Do not
pin `uses:` to the squash-dropped PR head even if it is still in the local
clone; `gh api repos/.../commits/<that-sha>` 422s after delete.

## 9. Paired service PRs

When a change ships as two repos (API then UI, or similar):

1. Keep the pair on the same train — do not merge one side onto a new main
   while the other is still based on the old main.
2. Merge order inside a pair: API first, then UI, so the UI never talks to
   an API that lacks the contract.
3. Independent trains that overlap the same files: land the smaller/base
   train first, rebase the larger one, then merge that pair.
4. Product work lives in the peel checkouts, not an archived monorepo.

"Finish any fixes so we can move to merge" is not permission to merge.

## Useful PR Commands Reference

| Action | gh | git + curl |
|--------|-----|-----------|
| List my PRs | `gh pr list --author @me` | `curl -s -H "Authorization: token $GITHUB_TOKEN" "https://api.github.com/repos/$OWNER/$REPO/pulls?state=open"` |
| View PR diff | `gh pr diff` | `git diff main...HEAD` (local) or `curl -H "Accept: application/vnd.github.diff" ...` |
| Add comment | `gh pr comment N --body "..."` | `curl -X POST .../issues/N/comments -d '{"body":"..."}'` |
| Request review | `gh pr edit N --add-reviewer user` | `curl -X POST .../pulls/N/requested_reviewers -d '{"reviewers":["user"]}'` |
| Close PR | `gh pr close N` | `curl -X PATCH .../pulls/N -d '{"state":"closed"}'` |
| Check out someone's PR | `gh pr checkout N` | `git fetch origin pull/N/head:pr-N && git checkout pr-N` |
