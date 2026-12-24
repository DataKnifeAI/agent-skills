# nprd GitLab deploy (not GitOps)

GitHub default branch is source of truth. Push mirrors to GitLab `dk-raas/dkai/agents/sayagaki`. GitLab CI `kubectl apply`s CRD/operator/review CR on `nprd-apps`. There is no Flux/ArgoCD. Operator RBAC is not in the deploy job; first install is still a manual apply. The next successful `main` pipeline overwrites what it owns.

## CR image vs Ready

Before any `kubectl patch` of the Sayagaki CR, compare `spec.image` to the Ready ReplicaSet image. Reconcile applies the full spec, so a models-only (or any field) patch still rolls toward a stale or unpublished Harbor tag. Overlay `config.json` is the live model path (`references/admin.md`). Pin CR image to the Ready tag only when you intend a rollout and Harbor has that tag.

GitLab `publish` / `deploy` green is not proof Harbor has `spec.image.tag`. Confirm catalog SHA length from GitLab sunobe `main` `gitlab/publish.yml` raw (`$CI_COMMIT_SHA` vs `$CI_COMMIT_SHORT_SHA`) — do not assume 40 hex. Catalog review images tag `$CI_COMMIT_SHORT_SHA` (and `:latest`); in-repo operator publish still uses `$CI_COMMIT_SHA`. In `.gitlab-ci.yml` keep two vars: `REVIEW_SHA_TAG="${CI_COMMIT_SHORT_SHA}"` for CR patch JSON, sample sed, `REVIEW_IMAGE_REF`, and `wait_deploy_image` of the review Deployment; `OPERATOR_SHA_TAG="${CI_COMMIT_SHA}"` for operator image only. Pin both strings in `tests/test_gitlab_ci.py` so a later one-SHA wait cannot land. Waiting the review CR on 40 hex ImagePullBackOffs even when `publish` pushed `:short`. A hosted minor that the fresh-install sed still substitutes the short tag is leftover when both patch and create paths already use `REVIEW_SHA_TAG`. After merge, if the surge RS ImagePullBackOffs with Harbor `not found` / manifest unknown, grep the publish job with `glab api` / `glab ci trace` (GitLab HTML job pages 429) for `pushing manifest for` only — do not dump the rest (Harbor creds live in the script). Pin CR `spec.image.tag` to the tag that line pushed (keep `spec.models`) and delete the bad pod. Fall back to the Ready ReplicaSet tag only when Harbor does not have the new digest at all. `maxUnavailable: 0` keeps the old Ready set serving — pin immediately; do not wait for the deploy job to finish, because apply already wrote the unpublished tag. A docs-only merge that retargets CR image still needs this pin. Do not PATCH `spec.models` on that same pin — overlay `config.json` is the live model path (`references/admin.md`).

## Replicas

Patch `spec.replicas` on the Deployment. Do not `kubectl scale` unless the Role already grants `deployments/scale`. Restore writers with an EXIT trap; clear the trap only after the shared claim is annotated migrated.

## Volume copy

Shared claim is `{name}-data-rwx`. Copy only when that claim is Bound and not yet annotated `sayagaki.dataknife.ai/volume-migrated=true`. After a successful copy, annotate then patch the Sayagaki CR to the desired replica count so the operator RollingUpdates (`maxSurge 1`, `maxUnavailable 0`).

The copy image runs as USER 1000. TrueNAS NFS (`truenas-csi-nfs`) rejects chmod and utime on the mount root. Procedure:

1. Scale operator and reviewer to 0 (patch replicas).
2. Run `python3 config/ci/emit_copy_pod.py … | kubectl create -f -`. The script embeds `copy_review_volume.py` as `python3 -c`.
3. Wait for Pod `Succeeded` and a `COPY_OK` log before annotate.
4. Restore operator to 1; let the operator bring reviewers up.

The copier walks children of `/from`, skips `lost+found`, copies regular files with `shutil.copyfile` then `os.chmod` (swallow `OSError`), recreates directories, keeps symlinks, and returns on non-files so fifos/devices cannot raise `SpecialFileError`. Never apply metadata to `/to/.`.

## Org caller

Laptop MCP stays on the HTTPS ingress. In-cluster CI uses the Service URL. Add `review.yml` to one product repo only after the org Actions secret and URL var exist. Pin the reusable workflow `uses:` SHA and `sayagaki_ref` from `references/ci-publisher.md`.
