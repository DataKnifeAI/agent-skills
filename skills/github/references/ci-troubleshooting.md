# CI Troubleshooting Quick Reference

Common CI failure patterns and how to diagnose them from the logs.

## Reading CI Logs

```bash
# With gh
gh run view <RUN_ID> --log-failed

# With curl — download and extract
curl -sL -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$GH_OWNER/$GH_REPO/actions/runs/<RUN_ID>/logs \
  -o ~/.hermes/cache/scratch/ci-logs.zip && unzip -o ~/.hermes/cache/scratch/ci-logs.zip -d ~/.hermes/cache/scratch/ci-logs
```

## Common Failure Patterns

### Test Failures

**Signatures in logs:**
```
FAILED tests/test_foo.py::test_bar - AssertionError
E       assert 42 == 43
ERROR tests/test_foo.py - ModuleNotFoundError
```

**Diagnosis:**
1. Find the test file and line number from the traceback
2. Use `read_file` to read the failing test
3. Check if it's a logic error in the code or a stale test assertion
4. Look for `ModuleNotFoundError` — usually a missing dependency in CI

**Common fixes:**
- Update assertion to match new expected behavior
- Add missing dependency to requirements.txt / pyproject.toml
- Fix flaky test (add retry, mock external service, fix race condition)

---

### Lint / Formatting Failures

**Signatures in logs:**
```
src/auth.py:45:1: E302 expected 2 blank lines, got 1
src/models.py:12:80: E501 line too long (95 > 88 characters)
error: would reformat src/utils.py
```

**Diagnosis:**
1. Read the specific file:line numbers mentioned
2. Check which linter is complaining (flake8, ruff, black, isort, mypy)

**Common fixes:**
- Run the formatter locally: `black .`, `isort .`, `ruff check --fix .`
- Fix the specific style violation by editing the file
- If using `patch`, make sure to match existing indentation style

---

### Type Check Failures (mypy / pyright)

**Signatures in logs:**
```
src/api.py:23: error: Argument 1 to "process" has incompatible type "str"; expected "int"
src/models.py:45: error: Missing return statement
```

**Diagnosis:**
1. Read the file at the mentioned line
2. Check the function signature and what's being passed

**Common fixes:**
- Add type cast or conversion
- Fix the function signature
- Add `# type: ignore` comment as last resort (with explanation)

---

### Build / Compilation Failures

**Signatures in logs:**
```
ModuleNotFoundError: No module named 'some_package'
ERROR: Could not find a version that satisfies the requirement foo==1.2.3
npm ERR! Could not resolve dependency
```

**Diagnosis:**
1. Check requirements.txt / package.json for the missing or incompatible dependency
2. Compare local vs CI Python/Node version

**Common fixes:**
- Add missing dependency to requirements file
- Pin compatible version
- Update lockfile (`pip freeze`, `npm install`)

Harbor `publish` `ResolutionImpossible` (`diffusers==0.40.0` vs `safetensors==0.5.3`) is a pin floor, not a runner flake. Bump `safetensors` to `>=0.8.0` on a new GitHub SHA. Do not retry the failed GitLab job — same commit cannot resolve. Wait for a **new** default-branch pipeline after merge.

---

### Language jobs listed twice on one SHA

**Signatures:** `gh pr checks` shows two `golangci-lint` / `go test` / `lint + pytest (3.12)` rows (or one success plus a queued duplicate of the same title) after a catalog convert.

**Diagnosis:** leftover sibling `lint.yml`/`test.yml`/`build.yml` still have unfiltered `on: push:` **and** `on: pull_request:` while the new `ci.yml` also triggers both. `push` plus `pull_request` on **one** file is expected; two files with that pair is a second gate.

**Fix:** fold the siblings into the same file as the mirror job and delete the leftovers. Do not skip the extra run with a path filter. One named lint/unit success is the gate — see `references/ci-catalog.md` wrap vs keep-titles.

---

### Kind e2e ImagePullBackOff or `make deploy` lstat

**Signatures:** `Run on Ubuntu` / `make test-e2e` fails `ImagePullBackOff` (Harbor `Always` + missing Kind secret) or `lstat …/config/rbac/<kind>_admin_role.yaml: no such file` / `COPY` / `go build` of a `cmd/` path that is not in tree.

**Diagnosis:** production `manager.yaml` is meant to pull Harbor. Kind loaded the image locally. A kustomization that lists helper ClusterRoles the tree never had fails `make deploy` before the operator starts. A Dockerfile copied from a sibling that builds an extra binary fails BeforeSuite `docker-build`.

**Fix:** keep production `imagePullPolicy: Always` and `imagePullSecrets`. After `make deploy`, JSON-patch the live Deployment to `Never` and remove `imagePullSecrets`. Add every file the kustomization already lists (do not drop the list if siblings ship those roles). Drop extra `go build` lines whose `cmd/` path is missing. Leave e2e out of `wait_for`; do not skip the job.

---

### Actions expression is a literal (`${ }` not `${{ }}`)

**Signatures:** job `queued` forever; `runs-on` in the log is the raw string `${ vars.FOO || 'label' }`; GitHub runner API `labels: []` while a scale-set listener is already `Listening for Jobs`.

**Diagnosis:** dump the caller `runner:` / `runs-on:` / `secrets:` lines. Single-brace `${ ... }` is not an expression. For ARC, the scale-set **name** is the `runs-on` label — `labels: []` on the ephemeral runner object is expected; do not helm-add labels or spin extra unlabeled runners.

**Fix:** restore `${{ vars.X || 'label' }}` / `${{ secrets.X }}` to match a known-good caller. Cancel the queued run so the new SHA can pick up.

---

### `command not found` for a package binary (`tsc`, `eslint`, …)

**Signatures:** `tsc: command not found` / exit 127 on a `run:` step after `npm ci`.

**Diagnosis:** GitHub Actions does not put `node_modules/.bin` on PATH for a bare `run:`. Local `npx tsc` succeeding is not proof the workflow will.

**Fix:** add an npm script (`"typecheck": "tsc --noEmit"`) and `run: npm run typecheck`. Do not call the binary by name.

---

### Permission / Auth Failures

**Signatures in logs:**
```
fatal: could not read Username for 'https://github.com': No such device or address
Error: Resource not accessible by integration
403 Forbidden
```

**Diagnosis:**
1. Check if the workflow needs special permissions (token scopes)
2. Check if secrets are configured (missing `GITHUB_TOKEN` or custom secrets)

**Common fixes:**
- Add `permissions:` block to workflow YAML
- Verify secrets exist: `gh secret list` or check repo settings
- For fork PRs: some secrets aren't available by design

---

### GitLab mirror `HTTP Basic: Access denied` while a sibling repo succeeds

**Signatures:** `Push to GitLab` / `reusable-gitlab-mirror-push` with
`remote: HTTP Basic: Access denied` and `fatal: Authentication failed for
'https://gitlab.com/...'`. Tests on the same run are green. Another repo in
the org using `secrets: inherit` pushes fine.

**Diagnosis:** A **repo** secret of the same name overrides the org secret.
List both namespaces: `gh secret list -R owner/repo` **and** `gh variable list
-R owner/repo`, vs `gh secret list -o owner` / `gh variable list -o owner`.
`secrets: inherit` still prefers the repo secret. Org `GITLAB_TOKEN` working
(or a sibling peel succeeding) is not proof this peel uses it. Leftover GitHub
`HARBOR_*` repo secrets do not drive GitLab Harbor publish.

**Fix:** Delete the stale repo secret (`gh secret delete GITLAB_TOKEN -R …`)
so org inherit wins. Do not recreate a peel `GITLAB_TOKEN` and do not copy one
from another project. Rerun the failed job (`gh run rerun <id> --failed`).
Confirm with a fresh `gh run view` — do not assume the next push to `main`
already ran. Parse `glab api` JSON with python3; `glab` has no `--jq`.

---

### Idle / leftover GitLab steps (GitHub is SoT)

**Signatures:** user asks which CI steps do nothing; `workflow.rules` includes
`merge_request_event`; deploy script `delete … --ignore-not-found`; `rollout status`
on a STS whose overlay `replicas` is 0.

**Diagnosis:** inventory fetched `origin/main` GitHub workflows **and** GitLab
`.gitlab-ci.yml`. Count GitLab pipeline `source` (`glab api` JSON) — all `push`/`api`
on default means GitLab MRs never run. Overlay greps on GitHub `kustomize` **and** GitLab `test` are idle duplicate — drop the GitLab job (and an empty caller `test` stage) and fold any GitLab-only grep (NetworkPolicy) into GitHub. Echo after each `grep -q` so the GitHub step log is not silent. GitHub Actions `run: |` is already `bash -eo pipefail`; a failed `grep -q` fails `kustomize` — do not restore GitLab `test` or add a second `set -e` to silence that stamp. Gate Harbor/kubectl with GitHub `Push to GitLab` `needs: manifests` (or the kustomize job id) and `needs.manifests.result == 'success'`; GitLab cannot `needs:` a GitHub check. `wait_for` omitting `kustomize` is a gap, not a dead step — do not fold it into a dead-steps PR unless asked.
Prove Harbor tag length from live sunobe `gitlab/publish.yml` raw (`CI_COMMIT_SHA` vs
`CI_COMMIT_SHORT_SHA`) before treating a short-SHA `set image` as broken.
When the user pastes a GitLab job URL, `glab api projects/<path>/jobs/<id>` for
`name`/`status`/`duration` and `…/jobs/<id>/trace` for the log — do not fetch the HTML page (it 429s). GitLab folds a `|` script into `$ set -euo pipefail # collapsed multi-line command`; `grep -q` prints nothing on success, so a green job looks empty. Map that name to `.gitlab-ci.yml` before calling it idle.

**Fix (only the confirmed no-ops, after they say yes):** drop `merge_request_event`;
drop leftover `delete` of objects the overlay no longer emits; drop `rollout status`
on a replicas-0 clone-template STS; drop GitLab `test` overlay greps that GitHub `kustomize` already runs (fold GitLab-only greps into GitHub; drop the empty `test` stage). Keep overlay apply, operator `set image`/rollout,
and a real health URL. Do not restore `needs: publish` or a duplicate GitLab `test` job. Before dropping a script
line, grep the test tree for that string (`include_str` of `.gitlab-ci.yml`,
`contains("delete …")`) — unit tests pin leftover commands and fail GitHub
`cargo test`, which fail-closes Sayagaki `wait_for`. Update those assertions in
the same commit (pin GitHub NetworkPolicy / `needs.manifests` when dropping GitLab greps).

---

**Signatures:** `POST /projects/:id/transfer` `{"error":"404 Not Found"}` with form, JSON, int namespace, or path namespace. Member `access_level` 50.

**Fix:** do not retry REST. Load `dataknife-gitlab` and GraphQL-transfer with Project/Group GIDs. Mutation `fullPath` can lag — `GET projects/:id` is the path. Unarchive before transferring an archived project, then re-archive.

---

### Timeout Failures

**Signatures in logs:**
```
Error: The operation was canceled.
The job running on runner ... has exceeded the maximum execution time
```

**Diagnosis:**
1. Check which step timed out
2. Look for infinite loops, hung processes, or slow network calls

**Common fixes:**
- Add timeout to the specific step: `timeout-minutes: 10`
- Fix the underlying performance issue
- Split into parallel jobs

---

### Docker / Container Failures

**Signatures in logs:**
```
docker: Error response from daemon
failed to solve: ... not found
COPY failed: file not found in build context
```

**Diagnosis:**
1. Check Dockerfile for the failing step
2. Verify the referenced files exist in the repo

**Common fixes:**
- Fix path in COPY/ADD command
- Update base image tag
- Add missing file to `.dockerignore` exclusion or remove from it

---

## Auto-Fix Decision Tree

```
CI Failed
├── Test failure
│   ├── Assertion mismatch → update test or fix logic
│   └── Import/module error → add dependency
├── Lint failure → run formatter, fix style
├── Type error → fix types
├── Build failure
│   ├── Missing dep → add to requirements
│   └── Version conflict → update pins
├── Permission error → update workflow permissions (needs user)
└── Timeout → investigate perf (may need user input)
```

## Re-running After Fix

```bash
git add <fixed_files> && git commit -m "fix: resolve CI failure" && git push

# Then monitor
gh pr checks --watch 2>/dev/null || \
  echo "Poll with: curl -s -H 'Authorization: token ...' https://api.github.com/repos/.../commits/$(git rev-parse HEAD)/status"
```
