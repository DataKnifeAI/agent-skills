# DataKnife reusable CI catalog

Use when adding or converting DataKnife GitHub Actions / GitLab CI to the shared catalog, naming workflow files, or wiring `wait_for` after a reusable wrap.

Home: `DataKnifeAI/sunobe`. Mirror the same tree to GitLab
`dk-raas/dkai/devops/sunobe` so `include: project:` works. Product repos stay
thin callers. Version pins and script fixes land once, then tag (`go-v1`,
`harbor-v1`). Callers stay `@main` until that family tag exists — do not
reuse game-server `v1` for a new family, and do not SHA-pin while tracking
`@main`.

`DataKnifeAI/github-workflows` is a **frozen second repo**, not a GitHub
rename redirect. Existing `uses: DataKnifeAI/github-workflows@…` stay valid
until that family migrates. Do not `gh repo rename` a live `uses:` home —
create the new slug, push the catalog, freeze the old name, close unmerged
catalog PRs on the frozen repo instead of landing them there. GitLab **did**
rename project id 90502104 in place (`github-workflows` → `templates` →
`sunobe`); old GitLab paths redirect. Confirm the live path with
`GET projects/90502104` `path_with_namespace`, not a GET of a stale slug.

When pushing the catalog to the new remote, `git push -u <new> HEAD:main`
retargets the local branch upstream. Later frozen-repo pushes need explicit
`origin` (or restore tracking). Prefer `git push <new> HEAD:main` without
`-u` if the worktree still serves the old remote.

Load `dataknife-gitlab` for subgroup paths and Harbor vars. Load `sayagaki`
for hosted review and `wait_for`.

## Split

| Surface | Owns | Does not |
| --- | --- | --- |
| GitHub | lint, test, compile/build when it is extra, overlay **kustomize** greps, Sayagaki review, GitLab **mirror** if the repo publishes there | Harbor image build, kubectl deploy, repeating language tests or overlay greps on GitLab |
| GitLab | Harbor **publish** (build \| upload), kubectl **deploy** | ruff/pytest/golangci/cargo, and overlay kustomize greps, that already ran on GitHub |

Do not fold Sayagaki into `ci.yml`. Do not put Harbor credentials on GitHub.
Do not rebuild on GitHub when GitLab is the publish path. Prefer **workflows**
wherever `wait_for` needs a stable check name; composites only for setup
steps (Go/Rust/Python toolchain).

## Versioning

GitHub is the tag and Release home. Cut `vMAJOR.MINOR.PATCH` with
`gh release create` (or `git tag` + `git push origin vX.Y.Z`). `mirror.yml`
then pushes that tag to GitLab **without** `--force` and does not retarget
GitLab `main`. GitLab `publish.yml` already tags Harbor `:$CI_COMMIT_TAG` on
a tag pipeline; `deploy.yml` (or in-repo deploy) rolls that tag. SHA remains
the immutable Harbor digest.

Do **not** mint public versions on GitLab (`v0.$CI_PIPELINE_IID`, Freya
`v$FREYA_SEMVER_MAJOR_MINOR.$CI_PIPELINE_IID`). Merge to `main` still publishes
the SHA (and optional `EXTRA_TAG`). SemVer is the GitHub Release, cut when that
artifact is what the cluster should run.

Convert order: (1) catalog tag mirror on sunobe `main`, (2) product caller
`on.push.tags: ['v*.*.*']` plus mirror `if:` that allows `refs/tags/v*`,
(3) drop GitLab `release:` jobs that mint IID tags. Do not do (3) before (2)
or Harbor loses version tags. Step 2 is not permission to `gh release create`.
Tag-caller family order: High Command (API then UI then MCP), then Freya peels,
then remaining MCPs — one PR at a time; wait GitHub Sayagaki before the next
repo. Do not start Pulseblade/Dockerfile or a GitHub Release in that queue.
Grep the caller GitLab `deploy` `rules:` for `^v[0-9]+\.[0-9]+\.[0-9]+$` before
cutting a tag: an in-repo job that already matches three-part tags will run on
the mirrored GitHub tag. If that script applies a stripped overlay (health-only,
missing live env), leave IID mint and do not cut the Release until deploy is
`kubectl set image` (or otherwise matches the live object).

Reusable workflows only start when the **caller** `on:` matches — an inner
`if:` on catalog `mirror.yml` does not run on a tag if the caller lists only
`push.branches`. Keep `refs/heads/master` in the example caller `if:` while
the catalog inner `if:` still allows it; dropping master is leftover, not a
simplification. A laptop minor that `refs/heads/master` is dead because
`on.push.branches` only lists `main` is leftover — do not add `master` to
`on.push.branches` to match, and do not drop master from the `if:`. A laptop
major that `startsWith(github.ref, 'refs/tags/v')` on the **mirror** job is a
deploy bypass is leftover — grep `uses:` for `mirror.yml` / job `push-to-gitlab`;
do not drop the tag clause. Put that in the PR body and wait GitHub Sayagaki.
On a tag job, `push-gitlab-mirror` does `git push gitlab
"$REF:$REF"` with no `--force` and must not `git tag HEAD` as a fallback —
checkout already has the annotated ref; recreating from HEAD can point GitLab
at a different SHA. Catalog tests that forbid mint strings (`v0.$CI_PIPELINE_IID`,
`FREYA_SEMVER_MAJOR_MINOR`, `tag_name: 'v0.`) scan **YAML only** (workflows,
`gitlab/`, `docs/examples/*.yml`); README/AGENTS that name the anti-pattern
contain the needle and fail a naive tree grep.

## Names

Drop `reusable` from new files. Job ids stay `lint` / `test` / `build` so a
wrapped check is `go / lint`, `go / test`, `go / build`.

| File | Jobs |
| --- | --- |
| `go.yml` | lint (golangci), test, build |
| `python.yml` | lint (ruff, optional mypy), test (pytest). No extra build. Ubuntu only. |
| `rust.yml` | lint (fmt+clippy), test (`cargo test --locked` already compiles) |
| `node.yml` | lint, test, build |
| `yaml.yml` | lint |
| `lint-k8s.yml` | lint (new callers). Old game-server copy keeps job `verify` / `name: Verify`. |
| `lint-gitlab-ci.yml` | `yamllint (GitLab CI)` |
| `mirror.yml` | `Push to GitLab`: force-push `main`/`master`; push `v*` tags with no `--force` (callers need `on.push.tags: ['v*.*.*']`) |
| `sayagaki-review.yml` | hosted review (canonical; no `run:` steps) |
| `review.yml` | alias of `sayagaki-review.yml` |
| `gitlab/publish.yml` | Harbor BuildKit |
| `gitlab/deploy.yml` | `kubectl set image` + rollout. Image is Harbor `alpine/k8s:<k8s-minor>`, not Bitnami. |

New Python household product (ruff + pytest only, no Harbor yet): caller `ci.yml`
job id `python` wrapping `DataKnifeAI/sunobe/.github/workflows/python.yml@main`,
plus `sayagaki-review.yml` wrapping catalog `@main` with
`wait_for: python / lint, python / test`. Apache-2.0, src layout,
`requires-python >=3.12`. Do not copy leftover
`uses: DataKnifeAI/github-workflows/...` from sayagaki. Omit GitLab until they
name a Harbor path.

This-repo dogfood is `hosted-review.yml`, not `review.yml` — the alias file
already occupies that name. Product copy-paste `wait_for` in the example stays
empty so a non-Go repo does not poll forever; live enablement fills real
lint/unit titles. After a reusable wrap, titles are `{caller-job-id} / {inner}`
(e.g. `go / lint`). Hosted dogfood waits on `yaml / lint, gitlab-ci / yamllint (GitLab CI), catalog`.

`yaml.yml` defaults to `.github/workflows/*.yml` and glob-expands with
python3, not unquoted bash `for f in $pat`. Pass extra globs (`gitlab/*.yml`,
`docs/examples/*.yml`) when those trees exist; do not default-include
`.gitlab-ci.yml` — the job fails when the file is absent.

## Copies, not nested `uses:`

GitHub prefixes **each** `workflow_call` layer onto the check title. A product
job `verify` that used to wrap a job named `Verify` is `verify / Verify`. If
the old file becomes `uses: ./.github/workflows/lint-k8s.yml`, the title
becomes `verify / verify / Verify` and every `wait_for` / required-check gate
misses.

`DataKnifeAI/sunobe` has short names only — do not add `reusable-*` files.
Frozen `DataKnifeAI/github-workflows` keeps the old `reusable-*` copies so
existing `@main` / `@v1` callers keep titles until they migrate. Do not nest
those leftovers. Combined leftovers (`reusable-game-server-mirror.yml`,
`reusable-game-server-security.yml`) stay on the frozen repo only.

If a **new** alias must nest, use relative `uses: ./.github/workflows/<file>.yml`,
never `...@main`. A tag pin of the alias must run that commit, not whatever
`main` is later.

Job `name:` is a `wait_for` API. Changing a check title is a coordinated
caller bump. Keep live titles (`golangci-lint`, `fmt + clippy`, `cargo test`,
`test (3.13)`, `make verify`, `verify / Verify`).

## Convert a product caller

Do this only after sunobe `main` holds the catalog and the user names a family.
Work from a scratch worktree of `origin/main`; do not dirty the product clone.

1. **Inventory fetched `origin/main`**, not the product clone working tree.
   `git fetch origin main` then `git grep origin/main` (or `git show origin/main:<path>`).
   Do not inventory with `gh search code --owner DataKnifeAI` — it returns 0 hits
   for this org. `a DataKnifeAI product checkout/<repo>` clones lag, and umbrella / `_cursor-rules-vendor/` copies
   still show Bitnami and frozen `uses:` after `main` moved. Search that ref for
   `git push` to GitLab, `reusable-gitlab-mirror-push.yml`, and
   `DataKnifeAI/sunobe`. A family named "inline git-push MCP" may already be
   on the frozen reusable — retarget the leftover pin, do not rewrite a push
   that is gone. Take GitHub `-R` and `gitlab_mirror_path` from `origin` and the
   live YAML, not the clone folder name (directory `kith` is GitHub `nojutsu` /
   GitLab `dk-raas/dkai/tools/nojutsu`). Do not rewrite `gitlab_mirror_path` to
   match the folder. Skip a repo whose **named** `wait_for` lint/unit is red on `main`.
   Cancelled extra matrix legs (macos/windows) are not that skip when ubuntu titles succeed.
2. **Retarget** `uses:` to `DataKnifeAI/sunobe/.github/workflows/<file>@main`.
   Prefer the catalog for every repo that can take it: leftover frozen
   `DataKnifeAI/github-workflows` pins, then GitLab `/gitlab/publish.yml`.
   Do not wrap a language matrix just to move the mirror. Keep `wait_for`
   titles unless this convert wraps language CI. OS/Go matrix + `go fmt`/`vet`/
   coverage stays inline — retarget only `mirror.yml` and `sayagaki-review.yml`.
3. **Pass `GITLAB_TOKEN: ${{ secrets.GITLAB_TOKEN }}`** on the mirror job.
   Do not `secrets: inherit` — hosted review majors inherit-to-mutable-`@main`
   as third-workflow blast radius even when the catalog example still shows
   inherit.
4. **Keep the language gate.** `mirror.yml` does not wait. `needs:` is
   same-file only — sibling `lint.yml`/`test.yml` do not gate a job in
   `mirror-gitlab.yml`. If the old file ran lint+test+build then pushed, either
   wrap the catalog language workflow (`needs: [go]` / `needs: [python]`) **when
   the live test command matches the catalog**, or keep the lint/test/build
   **jobs in the same file** as `needs:` of the reusable mirror job. Dropping
   `pull_request:` from the mirror file is leftover, not a defect, when sibling
   `lint.yml`/`test.yml`/`build.yml` still trigger on PRs — grep those `on:`
   blocks before restoring the trigger. Replacing only the push deletes PR CI
   when that file was the only `pull_request` gate.
5. **Caller `if:` on the mirror job** when the same file also has
   `pull_request:`:
   `if: github.event_name == 'push' && (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/master' || startsWith(github.ref, 'refs/tags/v'))`.
   Catalog `mirror.yml` already has an inner `if:` (main/master + `v*` tags);
   appraisal still stamps a missing caller `if:` as force-push of PR HEAD to
   GitLab main. Add the same caller `if:` on a main-only file as defense. A
   main-only caller `if:` **blocks** GitHub SemVer tag mirror even when the
   catalog allows it — widen it when adding `on.push.tags: ['v*.*.*']`. If the
   old job was only `always() && needs.<job>.result == 'success'` with no
   main-only clause, add the caller `if:` in this convert — that is a live
   defect, not leftover.
6. **Do not narrow language `on: push:`** to `branches: [main]` if the old
   lint/test/build ran on every push. Gate only the mirror. After a wrap,
   bump `wait_for` to `{caller-job-id} / lint, {caller-job-id} / test` (e.g.
   `go / lint, go / test`).
7. **Wrap vs keep-titles — read the live test command, then fold duplicates.**
   - Wrap `go.yml` only when tests are catalog `go test ./...`. `make test` /
     envtest / generate-verify stay inline so `wait_for` stays
     `golangci-lint, go test`. Catalog `go test ./...` skips envtest binaries.
   - Wrap `python.yml` only when CI is Ubuntu ruff + pytest with no extra gate.
     Combined `lint + pytest` matrix jobs, extra smoke, kustomize, mypy +
     coverage fail-under, extra env, or a security job stay inline — `wait_for`
     stays the live titles (`lint + pytest (3.12), lint + pytest (3.13)` or
     `test (3.13), test (3.14)`). Catalog `python.yml` is one `python_version`,
     split lint/test jobs, no matrix, no smoke.
   - Stdlib unittest with no pyproject (org-meta `.github` scripts): wrap
     `python.yml` with `lint: false`, `install: ":"`, and
     `test_command: python3 -m unittest discover -s scripts -p 'test_*.py' -v`.
     Titles stay `python / test`. Pair with `yaml.yml` (`yaml / lint`). Do not
     add GitLab `publish.yml`/`deploy.yml` (no Harbor image). Do not add a
     second GitHub GitLab push when a custom profile-mirror already exists.
     Worktree from `origin/main`; do not fold catalog CI + Review into an open
     lockdown or board PR.
   - Wrap `rust.yml` only when CI is catalog `cargo fmt --all --check`,
     `cargo clippy --all-targets --locked -- -D warnings`, and
     `cargo test --locked`. `make vet` / `make test` with workspace
     `--all-features` stay inline — `wait_for` stays `fmt + clippy, cargo test`.
     One cargo job that also runs rustfmt, clippy, and `cargo test` is still
     one check; keep `wait_for: cargo build --release`. kustomize stays inline
     and out of `wait_for`.     Leave `make verify` (rust+python) on sayagaki until
     it is a thin wrapper around catalog rust+python. Sayagaki dogfood
     `tests/test_github_ci.py` asserts the live `review.yml` `uses:` line
     and the `ci.yml` mirror target — retarget those tests in the same
     convert PR or `make verify` fails on the pin, not on the workflow.
   - Fold leftover sibling `lint.yml`/`test.yml`/`build.yml` into one `ci.yml`
     even on keep-titles when those siblings each have unfiltered `push:` plus
     `pull_request:` — two files with that `on:` run the language gate twice,
     and `needs:` cannot cross files. After the fold, `push.branches: [main]`
     plus unfiltered `pull_request:` so jobs still run on PR heads once. Keep
     `name:` strings that `wait_for` already lists. One named lint/unit success
     is the bar; do not leave two gates. Do **not** fold those siblings in a
     leftover-pin PR — that family only retargets `mirror.yml` and
     `sayagaki-review.yml`. Folding is the language-wrap family.
   - Drop leftover `pull_request: branches: [main]` on the language CI file so
     wait has titles off default. Do not drop unfiltered `pull_request:`.
   - Skip a peel whose GitLab-path / subgroup-move PR is still OPEN — converting
     `origin/main` races the path hunk. Convert after that PR lands. Do not fold
     an open Dependabot Actions bump into the convert PR.
   - Leave Kind e2e out of `wait_for`; do not skip the e2e job because it is
     red. Do not change production `imagePullPolicy` / `imagePullSecrets` for
     Kind — after `make deploy`, JSON-patch the live Deployment (`Never` + remove
     pull secrets). Every path listed in `config/rbac/kustomization.yaml` and
     every `go build` path in the Dockerfile must exist in tree; kustomize
     `lstat` and a missing `cmd/` binary fail `make deploy` / `docker-build`.
8. Appraise, commit, push. Open **one** family PR at a time and wait GitHub
   Sayagaki on that SHA before the next repo — hosted review is serialized.
   Identical keep-titles YAML across a family: one laptop `review_local` on the
   first repo; do not spend extra laptop rounds on the rest. Leftover `@main`
   pin majors and leftover “dropped `pull_request`” majors (siblings still
   cover PRs): `@sayagaki approve`, do not SHA-pin and do not restore the
   duplicate trigger. After `dkai-sayagaki` APPROVE on HEAD, squash-merge,
   verify `state,mergedAt`, then prove deploy/retest. Cap **5** merge+prove
   loops per task, then pause. “Work on the next batch” / proceed is convert
   of the next unstamped family, not a skip of merge-after-approve.

## GitLab include

Thin caller (publish-only — omit deploy):

```yaml
# GitHub already ran lint/test/build. Harbor publish only.
include:
  - project: dk-raas/dkai/devops/sunobe
    file:
      - /gitlab/publish.yml
variables:
  IMAGE_NAME: REPLACE
```

Two leftover-`release` shapes remain until the GitHub tag-mirror convert (Versioning step 3). **Do not add a new GitLab `release:` that mints `v0.$CI_PIPELINE_IID`.** Existing mint jobs stay until the caller has `on.push.tags: ['v*.*.*']` and a mirror `if:` that allows `refs/tags/v*`; dropping them before that leaves Harbor without version tags. **Publish + leftover `release` only** (MCP, no kubectl): omit caller `stages:`; put leftover `release` on default `deploy`. Declaring `stages: [build, release]` after dropping the local compile stamps as an empty `build` stage even though the include supplies `publish`. **Publish + leftover `release` + in-repo `deploy`** (HC blue-green, nojutsu apply/health): declare `stages: [build, release, deploy]`; keep leftover `release` on `stage: release`. Do not park `release` on `deploy` when a real `deploy` job exists — hosted appraisal majors shared-stage as breaking tag-triggered deploy order. Do **not** `needs:` the catalog job `publish` — GitHub Sayagaki treats that name as a local job the include removed, and `request_changes` on the first round. Stage order is the graph (`publish` is `stage: build`, then leftover `release`, then `deploy`). Dropping `needs:` is the stamp path; restoring it after a drop burns a round and can restamp the missing-job major. After the caller mirrors GitHub SemVer tags, drop the GitLab `release:` job — GitLab consumes the mirrored tag.

Publish + leftover `release` only (copy for existing converts until Versioning
step 3 — do **not** add this job to a new caller):

```yaml
include:
  - project: dk-raas/dkai/devops/sunobe
    file:
      - /gitlab/publish.yml
variables:
  IMAGE_NAME: REPLACE
release:
  stage: deploy
  image: registry.gitlab.com/gitlab-org/cli:latest
  rules:
    - if: $CI_COMMIT_TAG
      when: never
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
  script:
    - echo "Creating release for commit $CI_COMMIT_SHORT_SHA"
  release:
    tag_name: 'v0.$CI_PIPELINE_IID'
    description: 'Release v0.$CI_PIPELINE_IID'
    ref: '$CI_COMMIT_SHA'
  tags:
    - kubernetes
```

Add `/gitlab/deploy.yml` when the user names the kubectl family **and** a matching
Deployment exists on prd-apps. The live GitLab file need not already kubectl —
operators were publish-only until that ask. Harbor and kubeconfig stay group CI
vars on `dk-raas/dkai`. Do not set `HARBOR_PROJECT` on the caller when group inherit
is `library` — dropping an inline `library` override is leftover, not a defect.

`deploy.yml` is kubectl set-image + rollout on **one** Deployment. It reads
`PRD_APPS_KUBECONFIG` (base64) and tags the SHA (or git tag). The job image is
`harbor.dataknife.net/dockerhub/alpine/k8s:<k8s-minor>` (shell + kubectl,
prd-apps RKE2 minor). `alpine` is a Docker Hub org — never `dockerhub/library/alpine/k8s`.
Do not use Bitnami/Broadcom images (public pulls lock with `runner_configuration_error`).
Do not use `rancher/kubectl` as the GitLab `image:` (no `/bin/sh`, so kubeconfig
`base64 -d` cannot run). Catalog tests must forbid `bitnami/kubectl` as the job
image, not the word Bitnami in comments. It is not a
general "roll operator images" switch. Harbor `:latest` plus kustomize
`newTag: latest` / `make deploy` is the operator update path today — do not add
the include just because the template exists, and do not add it when Fleet/GitOps
owns that Deployment (`set image` fights the next apply). Stay in-repo until they
share that one-Deployment prd-apps shape: Freya faceless, High Command
blue-green, Bolster STS, Sayagaki multi-ns. Out of **deploy.yml** (not out of
Harbor `publish.yml`): pulseblade signing, MCP, truenas-csi, nojutsu deploy,
inferge two-image, game-operator (already includes templates). Still include
`/gitlab/publish.yml` for those repos; keep the extra in-repo job (sign-release,
second image).

If the user asks whether operators can reuse deploy: yes, **if** they want SHA
rollouts on prd-apps. That question is inventory, not convert — answer the
catalog contract and confirm live objects; do not open deploy PRs until they
name kubectl deploy for that family. Kubebuilder callers are not
`DEPLOYMENT_NAME: $IMAGE_NAME` — read `config/default/kustomization.yaml`:
`K8S_NAMESPACE` is `{slug}-system`, `DEPLOYMENT_NAME` is
`{namePrefix}controller-manager` (often `{slug}-controller-manager`),
`CONTAINER_NAME` is `manager` (catalog defaults container to `DEPLOYMENT_NAME`,
which misses). Confirm those objects exist on prd-apps before opening a PR.

### Convert GitLab Harbor to publish.yml

Do this after the user names the GitLab Harbor family, or asks to use reusable
pipelines everywhere. Re-fetch `origin/main` immediately before the Harbor
worktree — a GitHub wrap may already be on default. Branch `ci/harbor` from
that tip, never from an open GitHub wrap (`ci/sunobe`); a GitLab-only PR must
not carry GitHub workflow hunks. Do not dirty the product clone.

1. **Inventory fetched `origin/main:.gitlab-ci.yml`.** Grep `file:` for `/gitlab/publish.yml`
   — a merged commit titled sunobe/Harbor is not skip; inline `moby/buildkit` /
   `buildctl-daemonless.sh` is still unconverted. `IMAGE_NAME` is the last path
   segment of the live `docker build -t` (usually the GitHub slug). Skip a repo
   that already includes that file, has no GitLab CI, or is out of catalog (above).
   Write the inventory as a scratch `.py` file and run it — `python3 -c` and
   heredocs are blocked on unattended turns after a review waiter.
2. **Thin vs keep in-repo kubectl.** If the file is only language + BuildKit, replace
   it with the thin caller.   If it also has `release` or in-repo `deploy` (HC blue-green,
   Freya faceless, Bolster STS, Sayagaki multi-ns, nojutsu apply/health), `include:` `/gitlab/publish.yml`,
   drop the inline `publish`/`buildctl` job for the **primary** `IMAGE_NAME` and GitLab language jobs GitHub already
   runs, and **keep** `release` + `deploy`. Do not include `/gitlab/deploy.yml` for
   those shapes. Catalog `publish.yml` is one `IMAGE_NAME` + one `CONTEXT`.   Keep extra
   in-repo BuildKit jobs that push a different image (HC UI `cloudflared-tunnel`,
   inferge two-image) and extra post-publish jobs (pulseblade `sign-release` on
   `image-digest.txt`) — do not skip the whole Harbor convert because of them.
   Do **not** redeclare catalog job `publish` on the caller, even for `timeout:`
   — hosted appraisal treats a local `publish:` key as replacing the include
   (scriptless / unknown stage). Raise a cold-build timeout with caller
   `default: timeout:` and put `interruptible: false` on the same `default:` so
   those keys are in the PR diff (GitHub cannot see catalog job keys). Catalog
   `publish` sets `DOCKERFILE: Dockerfile` at **job** level, which wins over
   caller global `variables:`. A ~10s `open Dockerfile: no such file` is that
   miss, not a compile. Override with additive `publish: variables:
   DOCKERFILE:` / `CONTEXT` / `BUILD_ARGS` only (no `script:` / `stage:`); if
   hosted appraisal still stamps any `publish:` key as replacing the include,
   drop the catalog job-level default so caller global `DOCKERFILE` wins. Copy the
   old default-branch extra tag (`poc`); do not switch it to catalog `latest`.
   Do **not** put `EXTRA_TAG` in global `variables:` — GitHub stamps that as
   overwriting the rolling tag on git-tag pipelines even though catalog already
   skips extra-tag when `CI_COMMIT_BRANCH` is empty. Put it on `workflow.rules`
   (`if: $CI_COMMIT_TAG` → `EXTRA_TAG: ""`, `if: $CI_COMMIT_BRANCH ==
   $CI_DEFAULT_BRANCH` → the old extra tag). Confirm the include’s tag variable from live `gitlab/publish.yml` raw. Match in-repo deploy / sign / second-image SHA refs to that same length (`$CI_COMMIT_SHA` vs `$CI_COMMIT_SHORT_SHA`) in the same PR — a mismatched wait never sees the catalog tag. Align extra in-repo BuildKit (`publish-operator`, `publish-worker`)
   to that same SHA so one deploy tag hits both images. Catalog `publish` is
   `stage: build`. Use the two leftover-`release` shapes above. Drop `needs:` on
   `sign-release` the same as on deploy — stage `build` then `sign` still downloads
   `image-digest.txt`.
   Drop unused `dependencies:` on the dropped GitLab compile, and unused caller variables that
   are not Dockerfile `ARG`s. `read_file` the whole `.gitlab-ci.yml` (continue `offset` until EOF)
   before `write_file` overwrite — a first-page read is not a full read and overwrite
   is refused. Drop GitLab language test/lint/build when sibling GitHub still runs them.
   Read the Dockerfile before keeping a GitLab compile job: if the image builds the
   binary itself (`COPY src/` / `COPY .` plus `go build` / `pip install -e .` / npm),
   `artifacts: dist/` / `bin/` and `dependencies: [build]` are unused — drop them with the language jobs. Keep that
   compile job only when the Dockerfile `COPY`s those artifacts.
   Keep an in-repo `deploy` script that is apply + annotate + live health (or blue-green / STS / faceless / multi-ns);
   pin its job image to Harbor `alpine/k8s:<k8s-minor>`. Do not `needs:` catalog `publish` (missing-job stamp). Do not restore `dependencies:` on the dropped local `publish` job.   Overlay kustomize greps (STS/Certificate/NetworkPolicy/host bans) live on GitHub job `kustomize` (PRs + main). Do not keep a GitLab `test` job that repeats those greps — GitLab `grep -q` also collapses to an empty log. Drop GitLab `make ci` / rust / go when GitHub still runs that language. Drop an empty caller `test` stage with the job.
   When GitHub is SoT, drop caller `workflow.rules` `merge_request_event` — GitLab MRs never run (prove with pipeline `source` counts). Do not `rollout status` a clone-template STS at replicas 0. Do not keep leftover `kubectl delete --ignore-not-found` of objects the overlay no longer emits. Confirm Harbor tag length from GitLab sunobe `main` `gitlab/publish.yml` raw (`CI_COMMIT_SHA` vs `CI_COMMIT_SHORT_SHA`) before retargeting in-repo deploy tags — do not assume this doc’s full-40 line if the include tags short.
3. **Leftover majors (do not restore inline jobs):** catalog `publish.yml` already
   gates on `CI_COMMIT_TAG` or `CI_COMMIT_BRANCH == CI_DEFAULT_BRANCH`, validates
   Harbor vars, and tags `library/$IMAGE_NAME` (`latest` + SHA + git tag). Confirm
   that tagging on GitLab `sunobe` `main` (`gitlab/publish.yml` raw) before treating
   a dropped in-repo `retag`/`crane copy` as a defect — GitHub cannot see the include,
   so it restamps tag-deploy as missing. Faceless/in-repo deploy that waits on
   `$CI_COMMIT_TAG` still sees the catalog tag; do not restore crane. Dropping
   inline `rules: [main]`, required-variable checks, or `HARBOR_PROJECT: library`
   is leftover. An old `publish` that was tag-only (`rules: if: $CI_COMMIT_TAG`)
   also starts running on the default branch — leftover; do not restore tag-only.
   A major "declared `build` stage has no jobs" is leftover when the include
   provides `publish` at `stage: build` — drop caller `stages:` on publish+release-only, do not restore
   a dummy `build` job.   A major that `needs: publish` is a missing local job is leftover after you already omitted `needs:` — do not restore `needs:` or `dependencies:`; `@sayagaki approve`.
   First GitHub round: `EXTRA_TAG` on git-tag pipelines and dropped `interruptible: false` are live — put the workflow-rule `EXTRA_TAG` and `default: interruptible: false` in the caller YAML; do not `@sayagaki approve` those on round one. After they are on HEAD, a restamp of the same majors is leftover. Runner CPU/memory stays catalog-only leftover even on round one. A major that dropped `make build` / `dist/` / GitLab rust `make ci` breaks the image or ships untested is leftover when the Dockerfile does not `COPY` those artifacts and sibling GitHub still runs the language. Dropping GitLab `go test` / `make lint` is leftover when sibling
   GitHub `lint.yml`/`test.yml` (or wrapped `go.yml`) still run — grep those
   jobs, not only the GitLab hunk. `@sayagaki approve`; do not copy catalog
   `rules:`/`script:` onto the caller, do not restore the inline BuildKit job,
   and do not SHA-pin the include.
4. Appraise, commit, push. Open **one** Harbor PR at a time and wait GitHub
   Sayagaki on that SHA. Identical YAML except `IMAGE_NAME` (thin caller **or**
   include + kept `release` with the same `tag_name`): one laptop `review_local`
   on the first repo; skip extra laptop rounds on the rest. After APPROVE on
   HEAD, squash-merge and prove GitLab `publish` (then `deploy` when included).
   Cap **5** merge+prove loops per task, then pause. “Proceed” on Harbor is
   convert of the next unstamped repo, not a skip of merge-after-approve. After merge,
   GitLab runs catalog job `publish` (stage `build`) — prove with job **status**
   via `glab api` (scratch `.py`, no `--jq`); do not dump traces (Harbor creds
   in the script). A leftover `publish-<image>` or GitLab language `build`
   `script_failure` is not that job.

### Convert operators to deploy.yml

Do this only after the user names kubectl deploy for that family. Confirm the
live Deployment on prd-apps first (`kubectl --context prd-apps`). Skip when
Fleet/GitOps owns the object (grep gitops-dev). Do not reuse a merged `ci/harbor`
branch — new worktree `ci/deploy` from fetched `origin/main`.

```yaml
include:
  - project: dk-raas/dkai/devops/sunobe
    file:
      - /gitlab/publish.yml
      - /gitlab/deploy.yml
variables:
  IMAGE_NAME: REPLACE-operator
  K8S_NAMESPACE: REPLACE-operator-system
  DEPLOYMENT_NAME: REPLACE-operator-controller-manager
  CONTAINER_NAME: manager
```

1. **Confirm objects.** Namespace `{slug}-system`, Deployment
   `{slug}-controller-manager`, container `manager`. Scaled-to-zero is still a
   target. Catalog tags SHA (or git tag), not kustomize `:latest`.
2. **Replace the caller** with both includes and those four variables. Keep Harbor
   creds as group vars.
3. Appraise, commit, push. One PR at a time; wait GitHub Sayagaki. Identical YAML:
   skip extra laptop rounds after the first. After APPROVE, squash-merge and
   prove the new GitLab pipeline (do not job-retry). Cap **5** merge+prove
   loops per task, then pause. A parallel
   GitLab `publish` waiter is independent — do not block the next deploy PR on
   Harbor finishing. Catalog `deploy` only runs after this PR merges to default.
4. **New pipeline after a catalog include change.** GitLab compiles `include:`
   when the pipeline is created. After sunobe `gitlab/deploy.yml` or `publish.yml`
   lands on GitLab `dk-raas/dkai/devops/sunobe` `main`, confirm that file content
   (GitHub merge is not the include home — wait the mirror). Then
   `glab api --method POST projects/:id/pipeline -f ref=main` on each caller.
   Do not retry a failed job to pick up the template. After success, read the live
   Deployment image on `prd-apps`; scaled-to-zero still has the tag.

## Rollout

Do not convert the org in one PR. Catalog on sunobe `main` first (freeze
`github-workflows`, close leftover catalog PRs there, first `main` CI fills
the empty GitLab include home via `mirror.yml`), then one family when the user
says. First convert (green MCP pin + Go wrap that matches `go test ./...` +
Go keep-titles when tests are `make test` / envtest) is the pattern above.
GitHub leftover frozen `uses: DataKnifeAI/github-workflows` **and** inline
`git push gitlab` is retarget-only (`mirror.yml` + `sayagaki-review.yml`,
keep-titles), including operators whose GitLab already includes catalog
publish+deploy. After that family is stamped, Harbor `/gitlab/publish.yml`
(keep `release` when present; skip when `git show origin/main:.gitlab-ci.yml`
fails or the file is Terraform/Coder, runner smoke, or an EOL notice — do not
invent the file). gitops-mcp is YAML validate, not Go — still retarget only
mirror + review; keep `wait_for: Validate YAML and Kubernetes`. Freya peels
wait until their GitLab-path PR is closed, then Harbor include plus Python/Rust/Node
wraps that match catalog commands. Remaining inline BuildKit after the product
Harbor family: those peels and truenas-csi (keep extra UBI job; `upstream-sync`
stays out). Operator GitLab already includes publish+deploy except peels. In-repo kubectl job images stay
out of `/gitlab/deploy.yml`; pin Harbor `alpine/k8s:<k8s-minor>` on those files.
Do not change that pin because a laptop appraisal claims the k8s minor does not
exist — confirm `kubectl --context prd-apps version`.
Tag each family and pin callers. Out of the catalog: Pages, Dependabot
auto-approve, truenas-csi upstream-sync, Kind e2e until green on `main`,
private GitHub Free repos (`ripknife-configs`, `workstation-setup`).

Run catalog tests as `python3 tests/test_catalog.py` (plain unittest, not
pytest). Do not `python3 -m unittest path/with/dots/.github/...` — a path
segment that starts with `.` is an empty module name. Run those files by
path instead.
