# Org repository lockdown CI

## When to Use

Adding or reworking the scheduled lockdown audit/apply that keeps DataKnife
public repos at the contribution baseline. Home is
`DataKnifeAI/.github` with other org-wide Actions (see `org-projects.md`).
Do not add a product-repo schedule and do not create a new slug.

## Jobs

Split like the Open PRs board:

- `pull_request` / `push` to `main`, path-filtered to `scripts/org_lockdown.py`,
  `scripts/test_org_lockdown.py`, and `.github/workflows/org-lockdown.yml`:
  `python3 -m unittest scripts/test_org_lockdown.py -v` only. No org token,
  no apply.
- `schedule` and `workflow_dispatch`: audit, then apply when a token is set.
- Apply `needs: [test, audit]` and `needs.test.result == 'success'`.
- `GITHUB_TOKEN` cannot read other repositories' admin settings. Audit without
  a PAT is a warning, not an apply.

`.github` has catalog `ci.yml` (yaml / lint, python / test) and
`sayagaki-review.yml`. Spawn `merge-on-sayagaki.sh` after dkai-sayagaki APPROVE
on HEAD. Add or retouch those files on a worktree from `origin/main`; do not
fold catalog CI + Review into the lockdown branch. CodeRabbit
`CHANGES_REQUESTED` is not a Sayagaki stamp; do not merge under it unless the
user asked to land org-meta.

## Apply contract

- Add missing per-repo controls only. Never change visibility. Never set
  required reviews to 1+. Never add `pull_request_target` auto-merge.
- Mixed branch-creation rulesets: leave unchanged (do not activate, do not add
  a write-role bypass that would cover unrelated rules). Split creation into a
  dedicated ruleset instead.
- List rulesets with `--paginate` and `includes_parents=false`. Treat a ruleset
  as repo-owned only when `source_type` is a non-empty string in
  `{repository, repo}`. Missing `source_type` is not owned.
- Protection PUT rereads live protection immediately before write. Preserve
  last-push approval. `dismissal_restrictions` send `users`/`teams` only (GitHub
  422s `apps` there). `bypass_pull_request_allowances` may send `users`/`teams`/`apps`.
  Omit empty actor keys.
- Bind REST writes to `GET repos/{org}/{name}` id. GraphQL contribution policies
  keyed by node `id`; lookup requires `id == repo.node_id`.
- Dependabot security updates: `paused` → notes (do not PUT enable);
  `enabled` only when the body says enabled; else `disabled`. Non-dict body is
  `unreadable`.
- Public workflow JSON drops raw `protection` / `ruleset` payloads. Do not copy
  private apply notes onto a later public reread.
- Do not require org 2FA until every member has it.

## Auth

Apply uses repo secret `ORG_LOCKDOWN_TOKEN` (alias `ADMIN_ORG_TOKEN`), a PAT
with `repo` + `read:org`. Do not mint dkai-sayagaki for apply (insufficient
admin). Do not commit the token or print it. Set only from a value the user
typed:

```bash
gh secret set ORG_LOCKDOWN_TOKEN -R DataKnifeAI/.github
```

## Prove after merge

`push` to `main` is tests-only. Dispatch audit; apply stays SKIPPED until the
secret exists. Do not treat a green PR unittest job as a live lockdown sweep.
