# Slice 0 overlay (nprd-apps)

Always-on Hermes gateway on **nprd-apps**. Bolster **owns** the objects. Do not
install the Hermeum operator. Do not start a prd-apps overlay until nprd Desktop
Test passes.

## Source of truth

`DataKnifeAI/bolster` `deploy/nprd-apps/`:

| File | Role |
|------|------|
| `namespace.yaml` | `hermes` |
| `configmap.yaml` | `config.yaml` (webapp 9120 + public_url + trusted_proxies + Friday `model.provider: xai-oauth` + image Chromium `--no-sandbox` + `terminal.backend: local`) |
| `statefulset.yaml` | clone template `gateway` (`replicas: 0`); extra spaces clone this STS |
| `service.yaml` | port 9120; selector includes `bolster.dataknife.ai/space: gateway` |
| `certificate.yaml` | DNS-01 `*.hermes.dataknife.net` (ClusterIssuer `letsencrypt-dns01`) |
| `networkpolicy.yaml` | Traefik + nprd node InternalIP to 9120; operator (ns `hermes`) to 9121 |
| `operator.yaml` | `bolster-operator` Deployment (director HTTP) + NP `director-ingress` |
| `operator-rbac.yaml` | operator SA/Role/RoleBinding (manual, not kustomize; no ClusterRole) |
| `ci-rbac.yaml` | GitLab `hermes-deploy` Role (manual; Ingress `delete` only, not NetworkPolicies) |
| `kustomization.yaml` | overlay **without** leftover Slice 0 `ingress.yaml` (`ci-rbac.yaml` and `operator-rbac.yaml` stay out) |

GitHub `main` mirrors to `gitlab.com/dk-raas/dkai/agents/bolster`. GitLab CI
applies this overlay on nprd-apps (Sayagaki pattern). Do not invent a HelmChart
for Hermeum. Do not apply gitops-dev Hermeum overlays.

## Image and command

Overlay STS `gateway` still pins `docker.io/nousresearch/hermes-agent:<tag>` as
clone scaffolding (Slice 0 currently `v1.0.4`). Extra-space instance version is
director settings: Hub stable `vX.Y.Z` at create unless Template settings
overrides. Do not treat this YAML tag as the lock for live clones. Harbor
`bolster-operator` rolls director only. Overlay apply does not roll live
extra-space STS (5-hex names; leftover numbered objects until recreated).
Until director stamps `clone_sts` and the image roll API, live clones stay on
whatever they copied — a GitOps tag bump is not an instance update. Leftover
`space-N` is recreated as a hash-named STS, not renamed in place. Use
`args: ["gateway", "run"]`, **not** `command` — `command` replaces ENTRYPOINT
`entrypoint-dispatch.sh` and s6 never starts. Pod `securityContext`: `runAsUser`/`runAsGroup` **10000**, `runAsNonRoot: true`.
Do **not** set `fsGroup` or a root initContainer `chown` on TrueNAS NFS —
kubelet applyFSGroup FailedMounts on `/opt/data/webapp` after restart, and
NFS returns Operation not permitted for chown. Fresh `truenas-csi-nfs`
volumes are `nfs.datasetPermissionsMode=0777` as uid 0, so UID 10000 can
write without fsGroup. Optional init as 10000: `test -w /opt/data`. After a
UID change, delete STS and PVC `data-gateway-0` then re-apply.

ConfigMap file at `/opt/data/config.yaml` (subPath — bounce the pod after a
ConfigMap edit; kubelet does not remount subPath). Extra-space pin must also
write `kubectl.kubernetes.io/restartedAt` when `dashboard.oauth` lands — the
oidc slug annotation is a no-op restart if it was already set.

Kustomize: `labels` with `includeSelectors: false`. Do not use `commonLabels` —
it rewrites NetworkPolicy `ingress.from.podSelector`. Do not set overlay-wide
`app.kubernetes.io/name: hermes-gateway` once `operator.yaml` is in the same
kustomization — that stamps the operator Deployment.

Probes: `tcpSocket` on 9120. Do not HTTP-GET `/api/status` as a kube probe or as
Desktop auth proof — that path is **public** (200 with no cookie). Prove REST on
a gated route (Bearer or `X-Hermes-Session-Token`). Desktop token-mode WS is
`/api/ws?token=` (101). Bearer/header WS upgrades 403 — that is not the Desktop
bug.

## NetworkPolicy

Ingress to 9120 only from:

- `kube-system` pods `app.kubernetes.io/name: rke2-traefik` (verify labels with
  `kubectl --context nprd-apps -n kube-system get pods -l app.kubernetes.io/name=rke2-traefik`)
- nprd node InternalIP LAN `192.168.14.0/24` (kubelet probes; kubelet is
  host-network, not a Traefik pod)

Ingress to 9121 (stats sidecar, not Ingress/Traefik) only from the same
namespace: `namespaceSelector` `kubernetes.io/metadata.name: hermes` **and**
`podSelector` `app.kubernetes.io/name: bolster-operator` on one `from` item.
A lone `podSelector` matches that label in every namespace.

`dashboard.trusted_proxies` (`10.42.0.0/16`, `10.43.0.0/16`) is Traefik
`X-Forwarded-Proto` only. NetworkPolicy is the ACL.

## Stats sidecar (same pod)

Extra-space/worker disk, net, and process list live in container `stats` on the
Hermes StatefulSet (`shareProcessNamespace`, Service `:9121`). Overlay `gateway`
stays sidecar-free (clone injects). Harbor operator SHA **is** the stats binary
(`args: ["stats"]`); `:latest` is unusable.

| Situation | Action |
|---|---|
| Sidecar missing, `:latest`, or `shareProcessNamespace` off | Recycle the extra-space pod (needs a usable digest + data volume) |
| Running replica (`replicas != 0`) with a usable tagged sidecar and share on | Leave it. Operator chrome rolls must not retag `stats` |
| Space stopped (`replicas == 0`) and digest differs | Patch the STS template; next start comes up on the new tag |
| Hermes image PUT | Piggyback the current usable stats image **only if** volume `data` exists **and** a `stats` container already exists |
| `oidc_rollout_patch` / `set_size` | Do not piggyback unless taught — running replica keeps the birth sidecar |

Do not patch only the `stats` container as a live update — the pod-template hash
recycles `hermes`. Strategic merge of `{name, image}` onto a missing container is
a bare sidecar (no `/opt/data` mount, no `args`, no 65532). Do not split stats into
its own Deployment/STS while extra-space PVC is RWO (`truenas-csi-nfs`), procs/net
need this pod's `/proc`, scrape stays on the space Service, and the operator Role
has no Deployments. Prove an operator roll by extra-space pod `startTime` unchanged;
sidecar tag lagging the operator SHA is expected until stop or Hermes Update.
Do not `custom-columns=…containers[1]` on overlay STS `gateway` — it has no
stats container (array index out of bounds). Query the extra-space STS/pod.

## Ingress

Desktop Remote uses **9120**. Leave API 8642 off unless something in-cluster
needs it.

TLS: leftover Slice 0 apex Ingress is **not** in overlay. Extra-space nested
host is `<hash>.hermes.dataknife.net` on a **per-space** Ingress (`secretName:
wildcard-hermes-dataknife-net-tls`). Overlay `certificate.yaml` is Let's Encrypt
DNS-01 via ClusterIssuer `letsencrypt-dns01` (Cloudflare, zone `dataknife.net`).
`dnsNames` are `hermes.dataknife.net` then `*.hermes.dataknife.net`. Do **not**
set `commonName` to a wildcard — Boulder rejects `*` in CN; cert-manager would
never write the TLS secret and nested SNI stays on `*.dataknife.net`. Do not
reuse `kube-system/wildcard-dataknife-net-tls` for nested names. Re-apply `operator-rbac.yaml` when operator SA/Role/RoleBinding grow. Those
objects stay out of kustomize: GitLab `hermes-deploy` must not get
roles/rolebindings/serviceaccounts (self-escalation). GitLab cannot grant
itself. Extract and apply only the `hermes-deploy` Role from `ci-rbac.yaml`
(do not re-apply the SA token Secret). Ingresses get `delete`; NetworkPolicies
do not. Neither Role gets secrets.
Nested Host TLS is this overlay Certificate. Director HTTP is operator-owned
Ingress at `bolster.dataknife.net` (omit `secretName`; Traefik default
`*.dataknife.net`) — not this Certificate and not overlay YAML. ACME TXT is public Cloudflare; LAN
UniFi Host (A) is split-horizon and does not answer Let's Encrypt.

DNS is UniFi, not Traefik. Apex `hermes.dataknife.net` is CNAME →
`nprd-apps-wk.dataknife.net`. Nested wildcard is UniFi **Host (A)**
`*.hermes.dataknife.net` (Alias/CNAME rejects `*`). Traefik still matches
`Ingress` `host`. Do not open extra public ports. Path prefixes work in Hermes
behind a proxy but each instance still needs a distinct machine URL; Slice 0
`public_url` is origin `/`.

## Secret (before GitRepo)

`webapp.public_url` engages the sign-in gate. Slice 0 uses deployment session
token. Authentik on this instance is native OIDC (below), not a later product.

```bash
kubectl --context nprd-apps create namespace hermes --dry-run=client -o yaml \
  | kubectl --context nprd-apps apply -f -
tr -d '\n\r' < ./session-token > ./session-token.stripped
kubectl --context nprd-apps create secret generic hermes-gateway-env -n hermes \
  --from-file=HERMES_DASHBOARD_SESSION_TOKEN=./session-token.stripped
rm -f ./session-token.stripped
```

Write the token to a local file that is not in git (`~/.hermes/secrets/hermes-nprd-session-token`, mode 0600). The file **and** the Secret value must have **no trailing newline**. Use `--from-file` of the stripped copy, never `--from-literal` (assigned-secret gate / argv). Do not put a Python `import secrets` one-liner in the README. Do not echo the token.

Operator SSO is a **second** Secret `bolster-authentik` with keys `AUTHENTIK_URL`
(issuer base) and `AUTHENTIK_TOKEN` (Authentik API token, not bootstrap, not
postgres). Apply out of band; both overlay `secretKeyRef`s are `optional: true`.
Do not pin the issuer host as overlay `value:`.

Optional same secret: `XAI_API_KEY`, `CURSOR_API_KEY`, `OPENAI_API_KEY`.
Do not copy those from the laptop `.env` — wait until the user names a provider.
Never commit filled secrets. Generate the token locally; do not echo it in
chat or tickets.

## Validate and ship

1. Change manifests in **bolster** first. gitops-dev Fleet copy is deferred.
2. `kubectl kustomize deploy/nprd-apps` must emit Namespace, ConfigMap, Service,
   StatefulSet (`replicas: 0` clone template), Certificate, NetworkPolicy,
   Deployment `bolster-operator` — **no** leftover `host: hermes.dataknife.net`,
   **no** HelmChart, **no** HermesAgent, **no** static host `bolster.dataknife.net`.
   GitHub Actions `.github/workflows/ci.yml` kustomize is a **separate** job
   from GitLab overlay greps — leftover nested-host `grep -q` belongs in **neither**.
   Extra-space Ingress is director-created, not overlay YAML.
3. PR Bolster. Wait for GitHub Sayagaki on this SHA; address `request_changes`
   until APPROVE; cap **5** rounds then human. Do not merge unattended or under
   `CHANGES_REQUESTED`. GitHub **Push to GitLab** is often **skipped on PRs**
   (main-only) — after merge, inspect the GitLab pipeline on
   `dk-raas/dkai/agents/bolster`, not only `gh pr checks`. Parse `glab api` JSON
   with a scratch `.py` (unattended turns block `python3 -c`). Wait until a
   `ref=main` pipeline **sha** matches the squash on `origin/main` — the latest
   success can still be the previous merge. Prove the live image with
   `kubectl --context nprd-apps -n hermes get deploy bolster-operator`; `-n nprd-apps`
   is NotFound. Fetch `pipelines/:id/jobs` then the failed job `trace` before
   guessing (image vs kustomize vs RBAC). If `POST .../jobs/:id/retry` is 403
   "Job is not retryable", retry the latest failed job in that pipeline, not
   the original. GitLab squash SHA on `main` is not the PR head; the Harbor tag
   is the first 8 of that squash.
4. Until that pipeline is green, apply with
   `kubectl --context nprd-apps apply -k deploy/nprd-apps`. If apply dies on
   Forbidden get SA/Role/RoleBinding or "attempting to grant RBAC permissions
   not currently held", keep operator SA/Role/RoleBinding in `operator-rbac.yaml`
   (manual), not kustomize — do not grant `hermes-deploy` roles/rolebindings/
   serviceaccounts so GitOps can apply that Role. Live operator Role stays until
   a replacement apply path exists.
5. GitLab `test` (rust image): unset group `SSL_CERT_FILE` / `CURL_CA_BUNDLE`
   (or set them to `/etc/ssl/certs/ca-certificates.crt`) **before** rustup —
   the group CA path is a Harbor host file and rustup fails with no CAs. Do not
   `apt-get install kubectl` on bookworm — the package is not in debian; cargo
   can pass then the job still fails and Harbor/deploy skip. Install a pinned
   kubectl binary from dl.k8s.io (checksum) — do not apt the debian package.
   Harbor publish must `exit 1` if
   `HARBOR_AUTH_USER`/`HARBOR_PASSWORD` are empty. GitLab `NPRD_APPS_KUBECONFIG`
   must be SA `hermes/hermes-deploy` (manual first-apply of
   `deploy/nprd-apps/ci-rbac.yaml`, not in kustomization). Do not reuse
   `sayagaki-ci/sayagaki-deploy` — that Role cannot get hermes objects.
   The Role must not `get`/`list` secrets — overlay apply does not create
   `hermes-gateway-env`. `deploy-gateway` must not `kubectl get secret`:
   Forbidden looks like a missing secret and fails the job after apply.
   Rollout status is the gate.   Slice 0 gateway STS image is `nousresearch/hermes-agent`. An overlay that
   also runs Harbor `bolster-operator` must **not** `needs:` catalog `publish`.
   Set job `variables.OPERATOR_IMAGE: bolster-operator`, expand DEST as
   `${OPERATOR_IMAGE:-bolster-operator}` under `set -u`, `kubectl set image`
   that Deployment to the SHA tag, wait operator rollout, then
   `https://bolster.dataknife.net/api/health` 200 **only** — do not curl leftover
   apex `hermes.dataknife.net` as a health gate (Traefik 404 is not a down
   director). Do not `rollout status statefulset/gateway` while the clone template
   is replicas 0 — kubectl treats 0/0 as complete immediately. Do not keep leftover
   `delete ingress gateway` after apex is gone (`--ignore-not-found` is a no-op
   every pipeline). Overlay YAML stays `:latest` + `imagePullPolicy: Always`; the pin is deploy-time only.
   Keep Secret type `kubernetes.io/service-account-token`
   annotated to that SA; the Token controller still fills it on 1.24+ (verify
   `type` and that `.data.token` is present — do not print the value). Do not
   delete it because a review claims manually created token Secrets are empty. After merge, read the GitLab
   job log past rustup — rust green is not the pipeline green.
6. Desktop: **Settings → Machines → Add connection → Remote machine**, name
   **Friday**, URL from director Copy (`https://<hash>.hermes.dataknife.net`) →
   Session token from the local file → Test HTTP **and** `/api/ws`. Extra-space
   Extra-space `{name}-config` pins hash `public_url`; leftover Slice 0
   `gateway-config` still pins leftover Slice 0 oauth. Extra spaces get
   operator-managed hash OIDC on Request + extra-space reconcile (Secret
   `bolster-authentik`).
   Keep `primary` as **This device** until the user reconnects — Bolster does not write `~/.hermes/gateway-connections.json`.
   After GitLab `deploy-gateway`, re-apply `operator-rbac.yaml` and the
   `hermes-deploy` Role from `ci-rbac.yaml` (not the token Secret) and read the
   Role back — kustomize never ships those files.

Success: Remote Test green, laptop closed, gateway cron/chat continues. Overlay
does not publish apex. Do not keep a deploy-job Ingress prune after that object is
gone. Publish extra
spaces as `<hash>.hermes.dataknife.net` (5 hex; TLS `*.hermes.dataknife.net` DNS-01).
Do not expose extra public ports. Do not share one gateway via `/lee/` path prefixes.

## Operator image (Harbor)

Canonical sibling is **freya-operator**, not a workspace LTO profile.

- `FROM rust:1.89-bookworm` chef/planner/builder; `cargo-chef --locked --version 0.1.72`
- Distroless `gcr.io/distroless/cc-debian12:nonroot`
- Do **not** COPY `rust-toolchain.toml` (channel=stable + rustfmt/clippy) into
  planner/builder — rustup downloads stable on every crates change
- Do **not** add `# syntax=docker/dockerfile:…` (GitLab rootless buildkit)
- `--locked` on cook and `cargo build -p bolster-operator`; `CARGO_BUILD_JOBS=2`
- Copy `web/` only on the final cargo step (`include_str!` director.html) so
  chrome edits do not bust the dep layer
- Makefile `CARGO_FLAGS ?= --locked`; GitHub stays `dtolnay/rust-toolchain@stable`
- GitLab test: `RUSTUP_TOOLCHAIN=1.89.0` so `rust-toolchain.toml` does not
  install a second toolchain on `rust:1.89-bookworm`
- The test job already unsets inherited `SSL_CERT_FILE` — do not restamp that
  as missing from this hunk
- Do not add workspace `[profile.release]` LTO — GitLab CPU is 2; sibling kube
  operators skip it

Local gate is `make ci` (no `verify` target). Hosted Sayagaki: `verify=false`.

## Director (operator HTTP)

GitOps installs `Deployment/bolster-operator` plus NetworkPolicy
`director-ingress` in `operator.yaml` (kube-system/`rke2-traefik` + LAN
`192.168.14.0/24`, TCP 8080). The process binds `0.0.0.0:8080` and SSA-applies
Service `director` (port 80 → 8080), Ingress host `bolster.dataknife.net` (no
`secretName`, annotation `bolster.dataknife.ai/tls: traefik-default-wildcard`),
and the same NP. Overlay kustomize must not emit that host — Sayagaki will stamp
nested-cert coverage if you add `secretName: wildcard-hermes-…`; one-label
`bolster.dataknife.net` is Traefik default `*.dataknife.net`, same as apex.
Mutations require the PKCE session cookie (`GET /api/me`). Do not restore
`BOLSTER_DIRECTOR_MUTATE_CIDRS` / `BOLSTER_DIRECTOR_TRUSTED_PROXIES` on
`operator.yaml` — App no longer reads them. NetworkPolicy `director-ingress`
stays Traefik + LAN `192.168.14.0/24` TCP 8080 for HTTP reachability, not
identity. GitOps director env is `BOLSTER_DIRECTOR_GROUP` and `BOLSTER_ADMINS`.
Session HMAC is `BOLSTER_SESSION_SECRET` or derived from `AUTHENTIK_TOKEN` — do
not put a session secret in overlay YAML. Unsigned `/api/me` is 401 `sign in`.
Hermes Web is always the hash host
(`web` = `url` = `https://<hash>.hermes.dataknife.net`). Overlay does not
publish apex `hermes.dataknife.net`. Do not keep leftover Ingress `gateway` delete
in `deploy-gateway` after apex is gone (`apply -k` does not recreate it). Overlay STS `gateway` is the clone template (`replicas: 0`). Extra
spaces do not share Service `gateway`. Hash `/auth/login` Location with
`public_host_hop=1` to apex is leftover Slice 0 `public_url` — extra-space
`{name}-config` must pin hash `public_url`. Do not click Create Space or
Delete while checking the live site unless the user asked. Create Space
writes `{name}-config` with hash `public_url`, strips leftover Slice 0
`oauth:` at every indent, drops mapping-indent `model:` (Slice 0 SuperGrok),
then pins hash OIDC when `AUTHENTIK_TOKEN` is set; clone pins the STS volume off
`gateway-config`. Nested `dashboard.model` stays. Live extra-space ConfigMaps
are not rewritten by an isolation hop. Operator Role ConfigMaps include delete so Delete space can
remove that ConfigMap. Popup-blocked Open falls back to same-tab
`location.href`. Overlay STS container is `hermes` / `webapp:9120`. Disk used is
sidecar `statvfs` on `/opt/data`; network is `/proc/net/dev` rx+tx vs 1 Gbps.
Director scrapes `http://{name}.{ns}.svc:9121/stats` (cluster Service, not
Ingress, not `nodes/proxy`). Sidecar is clone-injected (`stats`, operator image,
`args: ["stats"]`, UID 65532); `ensure_space_stats` patches live extra STS. Do
not invent those bytes and do not grant ClusterRole `nodes/proxy`. Same-pod sidecar
contract and apply gates: **Stats sidecar** below. TLS expiry is
`MM/DD/YY`. Spaces and Audit chrome titles are `displayName` (`s.slug` / `hermes-<hash>`). Extra-space k8s name is the 5-hex (`allocate_space_name`); leftover numbered STS can be deleted and recreated. Authentik application and OAuth2 provider **names** match that slug — not the bare hash, not `{hash} Hermes`, not ` - <n>`.
Toggle of Slice 0 `gateway` refuses dest 0 (`cannot stop Slice 0 gateway`, HTTP
409) but allows start (0 → 1). Delete already refuses that name; toggle is a
different verb. Settings ConfigMap `bolster-director-settings` is shared RMW:
get `resourceVersion` then `replace`/`create`, map kube 409 to `settings
conflict`, retry. Do not force-SSA that ConfigMap. `ensure()` still force-SSA
Service/Ingress/NP — different ownership. A test that `include_str!`s the file
under test and asserts `!src.contains("needle")` fails if the assert itself
contains that needle — split it (`format!("{}{}", "Patch::Apply", "(body)")`).

Do not overlay-label `app.kubernetes.io/name: hermes-gateway` — that stamps the
operator Deployment. Keep `part-of=bolster`, `managed-by=gitlab-ci`,
`cluster=nprd-apps` with `includeSelectors: false`.

Image: `harbor.dataknife.net/library/bolster-operator:latest` Always, nonroot
65532, `imagePullSecrets: harbor-registry-secret`. Copy that dockerconfigjson
into `hermes` from a namespace that already pulls Harbor; it is not in the
overlay. `publish-operator` exists on default-branch GitLab; do not re-add the
job because a truncated laptop review did not see it in this hunk.

Operator SA/Role/RoleBinding are `deploy/nprd-apps/operator-rbac.yaml` (manual,
not kustomize, not `ci-rbac.yaml`). Patching only git does not change live
`hermes-deploy` — apply that Role with cluster-admin kubectl. STS create/update/patch/delete, PVC get/list/delete,
ConfigMap for director settings. List **all** STS then filter by selector/template `hermes-gateway` —
object metadata only has part-of/cluster/managed-by. Chrome must accept an
empty array (no `!data.length` throw). Probe `https://bolster.dataknife.net`
with curl after unsetting `SSL_CERT_FILE` and `CURL_CA_BUNDLE` — web_extract
blocks private/internal hosts. Gateway Service selector is `hermes-gateway` +
`bolster.dataknife.ai/space: gateway` (template label; do not change the
immutable STS selector). Apply rolls the gateway pod once.

Chrome is `web/director.html` baked via `include_str!`. Tests in
`crates/bolster-crd/src/director.rs` lock 5-hex host, `tlsCell`, Create Space,
both-pane `displayName(s)` (`s.slug` / `hermes-<hash>`), Friday as Desktop-label-only,
Stop/Delete as Space|Worker, and `function esc(`. Escape API-hydrated names before innerHTML. After mock
approval, copy into that file from a scratch worktree off `origin/main`; next
visual chrome still mocks first.

Default-model select is `model.provider` / `model.default` from `{name}-config`
plus PUT `/api/spaces/{name}/model` (top-level `model:` only; restricted model
id). Attach is Hermes on the space (`hermes auth add`, PVC `auth.json`). Do not
ship director-baked device codes as working OAuth. Nous is device-code;
xAI/ChatGPT are browser OAuth on the gateway. Chrome loads `/api/spaces` and
`/api/workers` with `if (!r.ok) throw` then empty arrays on catch. Fleet is
`GET/POST /api/workers` (worker-labeled STS, no Ingress). Usage CPU/mem is
metrics-server when the Role can list it — re-apply `operator-rbac.yaml` after
that Role grows; namespaced pod metrics may still 403.

## Authentik (same instance, not tenancy)

Do **not** copy Freya/Sayagaki Traefik ForwardAuth or deploy `authentik-outpost`
in `hermes`. Those apps need a proxy outpost because nprd cannot reach
`authentik-server.authentik.svc`; Hermes already speaks OIDC to the public IdP
`https://auth.dataknife.net`.

OIDC is **ConfigMap** `{name}-config` (`dashboard.oauth.self_hosted`) on extra
spaces, not STS env. Overlay `gateway-config` is the clone template (director
strips leftover Slice 0 oauth). Live secret `hermes-gateway-env` is only
`HERMES_DASHBOARD_SESSION_TOKEN`. Do not look for ConfigMap `hermes-gateway-config`.
Keep the session token until Sign in is human-proven. Do not bind group
`dataknife` unless every member should drive this machine.

Each Hermes instance has **its own** Authentik application. Director Request +
extra-space reconcile call `authentik::ensure_space` (public PKCE). CLI
`bolster-operator authentik-ensure` is optional one-shot (`BOLSTER_AGENT_NAME`,
`BOLSTER_OIDC_PUBLIC_URL`) — not the live path. Overlay operator env: both
`AUTHENTIK_URL` and `AUTHENTIK_TOKEN` from Secret `bolster-authentik`
(`optional: true`). No issuer host, no `BOLSTER_OIDC_USERS`, no
`BOLSTER_AGENT_NAME` / `BOLSTER_OIDC_PUBLIC_URL` on the Deployment (users
default to `BOLSTER_DEFAULT_OWNER` / space owner; public URL is per-space).
GitLab cannot create that Secret — apply out of band like `hermes-gateway-env`.
Overlay apply of `secretKeyRef` is not Sign in: until that Secret exists with
both keys, extra-space ConfigMaps stay without `oauth:` and `/auth/login` 404s.
Do not exec the distroless operator; `kubectl get secret bolster-authentik` and
curl `/api/status` `auth_providers`. Prove in this order: Secret exists →
`{name}-config` has hash `dashboard.oauth` → `/api/status` includes
`self-hosted`. CM oauth with `auth_providers: [session-token]` is a stale
subPath mount — rollout the STS; do not debug Authentik Role or mint a token.
Desktop **Token-gated dashboard** / “There is no browser sign-in flow” is that
status. If status already lists `self-hosted` and Desktop still shows it, drop
the half-added connection and add again. Place `BOLSTER_DEFAULT_OWNER` in the same
env block as the Authentik refs (one copy). CLI ensure must error if both user
envs are empty. Users must already exist on the IdP. Do not mint via Authentik
bootstrap token or postgres exec. Do not copy `AUTHENTIK_BOOTSTRAP_TOKEN` from
prd `authentik-env` or an outpost `token` into `bolster-authentik`. Inject tests
use a fake issuer host, not the live IdP.

Operator `AUTHENTIK_TOKEN` is an Authentik **API token**, not an Application
API key. Admin → **Directory → Tokens and App passwords**
(`/if/admin/#/core/tokens`) → Create → Intent **API Token** (not App password).
Do not use `akadmin` / bootstrap admin (break-glass). 1-user: mint on the owner
if they can open Admin. More than one person Requesting spaces: **Directory →
Users → New User → Service account** named `bolster-operator` (not Friday),
then an API token on that account. That principal only creates providers/apps;
it is not a space user. Creating the service account also mints
`service-account-<name>-password` once — that is an **app password**, not the
API token. Do not put it in `AUTHENTIK_TOKEN`. Delete that row after Intent
**API Token** exists. Identifier `bolster-operator`; description is a label.
Turn **Expiring** off — a dated token fail-opens ensure to session-token every
30s. Write the value to `~/.hermes/secrets/bolster-operator-token` (mode 0600):
`install -m 600 /dev/null` then open that file for paste — never collect it in
chat. Strip newlines, then `kubectl create secret` with
`--from-file=AUTHENTIK_TOKEN=` plus `--from-literal=AUTHENTIK_URL=` (issuer
base). `rollout restart deploy/bolster-operator` after create so optional
`secretKeyRef` env actually appears.

`ensure` log `GET /api/v3/flows/instances/… -> 403` is a valid token with no
object permissions. Do **not** add the service account to **authentik Admins**.
Least privilege: **Directory → Roles → New Role** `bolster-operator`, then
**Assign permission**. Search these exact labels (case-insensitive) and check
only these global perms:

- `Can view Application` `Can add Application` `Can change Application` `Can delete Application`
- `Can view OAuth2/OpenID Provider` `Can add OAuth2/OpenID Provider` `Can change OAuth2/OpenID Provider` `Can delete OAuth2/OpenID Provider`
- `Can view Policy Binding` `Can add Policy Binding`
- `Can view Flow`
- `Can view User`
- `Can view Group`
- `Can view Scope Mapping`
- `Can view Certificate-Key Pair`

Director SSO `ensure_director` GETs `/core/groups/?name=` before creating public PKCE `bolster-webapp`; missing `Can view Group` 403s that lookup, never creates the app, and Sign in is Authentik "client identifier is missing or invalid". Do not add the service account to `dataknife` or authentik Admins to paper over it. Assign global perms with `{permissions:["app_label.codename"]}` (e.g. `authentik_core.view_group`); a bare `view_group` 400s, and `model` without `object_pk` 400s.

Skip delete on users/flows/bindings, `Can view admin interface`, `View Certificate-Key pair's private key`,
add/change User or Flow. Space delete drops `hermes-<hash>` + `hermes-<hash>-webapp` after k8s teardown
(best-effort 204/404; 403 warns). Guard `hermes-` plus 5 or leftover 16 lowercase hex — never leftover overlay
`hermes` / `hermes-webapp`, never users. No bulk orphan sweep. Prove with a throwaway extra space, not the user's live one. Then **Directory → Groups → Create** `bolster-operator`,
Superuser **No**, assign that role, add user `bolster-operator` to **that** group —
not `dataknife`. Do not mint a second token. 401 is a bad token. Reconcile retries.

Three principals stay separate: operator token (provisioner), per-space OIDC
(one owner), director SSO (who may Request). The operator **ensures** the
director app (slug `bolster`, public PKCE, callback on the director origin) —
same path as extra-space, not overlay YAML and not a chrome `me` toggle.
`ensure()` requires every `desired.allowed_groups` before creating that client;
`MissingGroup` drops a leftover unbound director app then returns Err. Callback
`user_in_group` before `mint_session`; clear the PKCE cookie on SSO error. Chrome
identity is `GET /api/me`; extra-space `allowed_users` follows `space.owner`.
`signedIn`/`me` stubs **are** leftover. Hash hosts stay per-space OIDC. Group-gate
the director with Authentik group policy — `ensure_user_bindings` is user-pk
only. Do not grow one hash app's user list to get multi-user Request.

Desktop label is **Friday** (set in Hermes Desktop, not Authentik). Backend slug is `hermes-<hash>`. Extra-space k8s name is the 5-hex from
`allocate_space_name` (cluster/namespace/owner/time/entropy, not a digest of
`space-N` — that digest cannot be the name). Slice 0 `gateway` still digests
`cluster/namespace/name`. Create occupancy unions STS names and hashes; an empty
listed hash still seeds `space_hash(name)`. Probe `0..2^20`; `Exhausted` is a
hard error. Do not keep leftover numbered STS to avoid PVC rename — recreate
after hash-as-name is live. Ingress host is `<hash>.hermes.dataknife.net` (hash
label only). Hash IDs the machine (OIDC client + public host); Authentik policy
binding on the space owner IDs the person. Application and provider display names are **Hermes <hash>**
(`space_display_name`; same as chrome). Slug/client stay `hermes-<hash>` /
`hermes-<hash>-webapp`. Do not use Friday as slug,
client_id, Authentik application name, or Agent `metadata.name`.

Occupancy is Authentik application slugs, not `occupancy_from_agents([self])` — a
single Agent list never sees a foreign collision. `GET /api/v3/core/applications/`
with `page_size=100` until a short page (cap 50). Skip this Agent's chosen slug,
5-hex `hermes-<hash>`, and leftover 16-hex `hermes-<hash><11 more>`. Adopt the
16-hex app when 5-hex is absent; otherwise create 5-hex. Explicit slug still wins.
Do not treat the leftover 16-hex self-slug as a foreign collision.

Provider contract (public PKCE, no secret in git or in `hermes-gateway-env`):

- operator default slug `hermes-<hash>`, client `hermes-<hash>-webapp`
- leftover Slice 0 overlay still has the hand-rolled slug `hermes` / `hermes-webapp`
  until that clone template is rewritten; extra-space reconcile must re-pin hash
  oauth when the ConfigMap still has `application/o/hermes-webapp/` (do not skip
  on any `oauth:` key)
- bound to the space owner (`BOLSTER_DEFAULT_OWNER` / `BOLSTER_OIDC_USERS` fallback)
- redirect `https://<hash>.hermes.dataknife.net/auth/callback` (strict) — never leftover apex
- **`grant_types` must include `authorization_code`** (add `refresh_token`).
  Hermes only sends that grant. Empty `grant_types` is Authentik's create
  default — ensure always PATCHes it. Do not hand-edit grants in the admin UI
  unless ensure is unavailable.
- **`offline_access` is required for a refresh token.** `grant_types` including
  `refresh_token` is not enough: attach managed mapping
  `goauthentik.io/providers/oauth2/scope-offline_access` (`SCOPE_MANAGED` +
  PATCH when `property_mappings` drift — deserialize that field; `#[serde(default)]`
  empty would PATCH every loop if Authentik omits it) **and** request the scope.
  Operator `dashboard_oauth.scopes` and overlay `configmap.yaml` must be
  `openid profile email offline_access`. Overlay yaml is Slice 0 + tests; extra
  spaces get four scopes only via inject. Extra-space Hermes honors that yaml key
  (authorize query is the proof) — do not treat a Hermes `_DEFAULT_SCOPES` change
  as required for extra spaces. Skip `pin_space_oidc` only when yaml already has
  hash self-hosted OIDC (not `hermes-webapp`) **and** `offline_access`. Matching
  `client_id` must upsert the `scopes:` line, not return yaml unchanged. First
  remount of three-scope extra spaces uses `oidc_rollout_patch` and recycles Hermes
  once — required so authorize asks for the new scope. Sidecar skip-when-usable
  still applies; do not also retag `stats`. After remount, wait hash `/api/status`
  200 before hop prove (kubectl Ready can still 503). List oauth2 providers with
  `search=` the 5-hex — `search=hermes-<hash>` is empty. Resolve `property_mappings`
  to managed slugs and print booleans only (never `client_secret` / token). Prove:
  operator Harbor tag, ConfigMap `scopes:` line, mapping assigned, authorize contains
  `offline_access`. Existing Desktop native store stays AT-only until Sign in once.
  Public `/login` chooser and silent 12s Desktop recovery stay Hermes image.

SSO "malformed request" / `error=invalid_request` is Authentik rejecting the
grant (`Invalid grant_type for provider`). Re-run operator ensure (or PATCH
`grant_types`). Hermes login Location is well-formed when it has
`response_type=code`, `client_id` matching the ConfigMap, the hash-host callback, PKCE S256.
Authentik API JSON includes `client_secret` even for public clients — never
print it. List endpoints return `{pagination, results}` (not `{count, results}`).

Desktop extra-space **offline** is not sidecar apply and not a too-short cookie
Max-Age until you split the 401. Curl hash `/api/status` (public) and `/api/health`;
kubectl extra-space pod `READY`/`START`/`restarts`. If `gateway_state=running` and
`startTime` predates the banner, the space is up. Then `search_files`
`~/.hermes/logs/desktop.log` for that hash: `503 gateway_not_ready` `state=starting`
is the gateway still booting. `401 reason=no_cookie` means the cookie jar sent
neither AT nor RT — middleware skip-to-refresh is absent AT **with** RT. Native
OAuth can still look signed in: parse `~/.hermes/gateway-connection-tokens.json`
for **keys and lengths only** (never print `accessToken` / `refreshToken`). AT
present + empty RT is the usual extra-space miss: authorize asked
`openid+profile+email` and the space provider lacked the `offline_access` mapping,
so Authentik never minted an RT. Empty RT → native refresh drops the AT → cookie
path → `no_cookie`. Lengthening AT validity only delays that drop. Operator
`ensure_provider` must PATCH mappings (not only name/grants/redirect/public) and
does **not** set validity. Authentik defaults stay AT `hours=1` / RT `days=30`.
Director chrome `SESSION_MAX_AGE` is a different cookie.
Director authorize includes `prompt=login` so a signed-out IdP session cannot
auto-SSO as the previous user. Authentik login UI is `X-Frame-Options: DENY` —
director chrome hops top-level `/auth/login`; do not iframe. Live leftover-check
is that hop plus absent `ssoFramedIdp`; `prompt=login` is not a director.html
substring.

Probe unauthenticated hops with a **NoRedirect** urllib opener (HTML Accept).
Follow-redirects makes `GET /` and `GET /auth/login?provider=self-hosted` look like
200 HTML. Live extra-space hop: `GET /` 302s to `/auth/login?provider=self-hosted`
then Authentik (auto-SSO **does** fire). Public `/login` is 200 chooser (no Location).
`/auth/login` without `?provider=` is 422. `/api/me` 401 `login_url` is `/login`
(chooser, not Authentik). Those hops are Hermes image, not Bolster. Silent Desktop
re-login (`Silent sign-in did not complete`) loads `/` hidden (`background=true`,
12s) and never reveals Authentik for a cold user; failed native does not fall back
to an interactive window. Workaround: Settings → Machines → Sign in on that hash
origin. Never relaunch packaged Desktop to get CDP (`127.0.0.1:9222` is off).

Authentik login UI is Lit nested shadow (`ak-flow-executor` →
`ak-stage-identification` / `ak-stage-password`). Click those shadow buttons;
light-DOM `querySelector('button')` misses them. Fill passwords only via
`browser_vault`, never type them.

## Prompt / latency check (local vs Friday)

Chat is not a REST POST. Compare **This device** CLI against Friday **WebSocket**.
Run the two sides **sequentially** — they share the SuperGrok refresh grant.
Never print the session token or `auth.json`.

Local (v1.0.5 gateway already running):

```bash
hermes chat --query-file - --oneshot -Q --format stream-json \
  --ignore-rules --max-turns 1 --provider xai-oauth -m grok-4.6 <<'EOF'
Reply with exactly PONG.
EOF
```

`stream-json` `result.duration_ms` is the model wall. First `text` event is often
the whole reply, so it is not true TTFT.

Friday: do **not** `kubectl exec … hermes chat`. The PVC `/opt/data` is uid 0 and
the binary expects 10000 (`unsafe_control_path`); TrueNAS NFS cannot chown.
Send turns on the already-running gateway:

1. `wss://<hash>.hermes.dataknife.net/api/ws?token=` + the 43-byte session token
   (query param, not Bearer). Subprotocol `hermes-gateway-v1`.
2. Wait for event `gateway.ready`.
3. `session.create` with a **unique** title (same title returns the old session).
4. `session.resume` `{session_id}` on this socket.
5. `prompt.submit` `{session_id, text, submission_id}` — `submission_id` is a
   uuid; omitting it is `4001 invalid_params` with **no** `fields` (the handler
   requires it even though the contract marks it optional).
6. TTFT = first `message.delta` with text; done = `message.complete`.

Do not send `unattended: true` on this token-mode socket — only the local CLI
principal may; the handler maps that refusal to the same bare `4001`.

## Laptop projects onto extra space

Merge DBs first (skill pitfalls). Then make folders exist so `desktop_project`
switch / workspace restore can move. Overlay STS has no `/mnt` volume; hermes
uid 10000 cannot mkdir `/mnt` (root overlay, lost on restart). Durable dest is
`/opt/data/git/<current-name>`: drop `game1`/`game2` from the laptop path, keep
`git` (`kith checkout` → `/opt/data/git/nojutsu`). Do not prefix
`/opt/data` onto the full laptop path — that duplicates the disk layout onto a
20Gi PVC.

**List the clone set and wait.** Cloning every non-archived umbrella (Games,
operators, EOL Freya, upstream forks, archived `$HOME/Projects/…`) fills
the PVC with trees the user will then delete.

Default feature-work set (confirm before clone). **HomeLab stays on This
device** — do not treat rancher-deploy / gitops / UniFi / CSI as Friday work:

| Dest under `/opt/data/git/` | Origin | Not |
|---|---|---|
| `nojutsu` | `DataKnifeAI/nojutsu` | old folder `kith` |
| `sayagaki` | `DataKnifeAI/sayagaki` | |
| `.github` | `DataKnifeAI/.github` | old folder `dataknifeai-dot-github` |
| `tang` | `DataKnifeAI/tang` | |
| `bolster` | `DataKnifeAI/bolster` | |
| `inferge` | `DataKnifeAI/inferge` | |
| `hamon` | `DataKnifeAI/hamon` | |
| `billet` | `DataKnifeAI/billet` | Enodios / Coldberth — same product; do not clone `enodios.git` |
| `agent-skills` | `DataKnifeAI/agent-skills` | `agent-workspace` |

Skip unless named: Games / Game Servers, Ripknife media, EOL Freya (`freya`
and siblings), `agent-workspace`, upstream (`xenia-edge`, `hermes-agent`,
`lumo-desktop`, `pcsx2`, `xone`), archived path-derived projects, **HomeLab**
(`rancher-deploy`, gitops-*, DockFire, Pulseblade, proxmox-ve-mcp, truenas-csi,
democratic-csi, unifi-*-mcp, rancher-manager-mcp). A `rancher-deploy` tree may
already sit on the PVC — archive the extra-space project (`rancher-deploy` /
`homelab-infra`) and hide those sessions anyway. Billet README is the rename
source — two GitHub remotes does not mean two products.

Do **not** copy laptop working trees. Small PVC is 20Gi. Shallow-clone
`--depth 1 --single-branch` confirmed origins only. Stop when `os.statvfs`
free on `/opt/data` drops under 2Gi (`statvfs` is on `os`, not a module).
`kubectl exec … python3 -` needs `-i` for a stdin script.

GitHub: pipe `gh auth token` into a mode-600 git-credentials line
`https://x-access-token:<token>@github.com` (stdin, never argv). Before clone,
urlparse each line and print **only** hostname + username/password **lengths** —
`glab auth token` is not a command and dumps help into the password field.
GitLab host token is often keyring/oauth2 (`hosts.gitlab.com.token` None); tar
the local clone into the dest instead of cloning from the pod. Delete
git-credentials from the PVC after clones. Image already has `/usr/bin/git`.

Clones may run while the gateway is up (PVC is writable). Merge chats with
`sqlite3.connect(path).backup()` of laptop `state.db` (a `file:` URI fails
open); stage under `/opt/data/.import-laptop`, INSERT missing rows, then
**delete the snapshot plus `-wal`/`-shm`**. Skip HomeLab sessions (`project_id`
for `homelab-infra` / cwd containing the HomeLab markers above). Skip `gateway_routing` / `session_admissions`. Do **not** copy laptop
`gateway.local_policy.v1:` receipts. Do not `hermes import` a full zip
(replaces `.env` / `auth.json`). After merge, imported chats still pause
(`storage_unavailable` at `local_receipt`) until Friday owns them: unroute
`uid:1000` / `source=local` / `chat_id` `local-*` rows, then mint receipts from
the extra-space native Bot Chat receipt (`uid:10000`, `profile_id=/opt/data`).
`hermes sessions adopt` cannot mint a control ticket on NFS uid 0 + 0777 — do
not chown. Prove `session.resume` on `/api/ws?token=`, not `/api/status`. `message_uid` is not unique (compaction) —
copy extra messages by original integer `id` when that PK is free on dest;
skip collisions. `sessions.message_count` is not `COUNT(messages)`.

Path rewrite: UPDATE `projects.primary_path`, `project_folders.path`, and
session path columns (`cwd`, plus `git_repo_root` if present) longest-prefix
first, mapping only the cloned dests (`kith` → `nojutsu`, `dataknifeai-dot-github`
→ `.github`, `enodios` → `billet`). **Do not UPDATE `cwd`/`git_repo_root` from
the laptop session row** — a full-column copy overwrites dest `/opt/data/git/…`
with `a DataKnifeAI product checkout/…`. Re-apply the map after every session-metadata copy.
Skip rewriting `rancher-deploy` so HomeLab cwd is not presented as a live Friday
workspace. `project_folders` is UNIQUE `(project_id, path)` — if two laptop
folders collapse onto one dest (Enodios + Billet), DELETE the duplicate row
(keep `is_primary`). Try sqlite with the gateway up; scale the extra STS to 0
and use a helper on `data-<name>-0` **only when sqlite is locked**. Do not scale
to 0 while the user is signed into that Remote if the DB is writable.


## Out of this overlay

- Slice 1: `CURSOR_API_KEY` + `cursor-subscription-directsdk` on the same pod
- Inferge claim → this gateway; then drop Inferge Coder client
- Director Authentik app is operator `ensure` (group-gated slug `bolster`), not
  overlay YAML. Chrome identity is `GET /api/me`; mutations are session-gated.
  Request-space `Agent` create is still pending after 1-user Desktop Test.
  Same-instance space OIDC is operator Request + extra-space reconcile
  (Secret `bolster-authentik`). Operator already serves chrome at
  `bolster.dataknife.net` and mutates live STS as 1-user `lee`. Director UX: Request space binds SSO; Admin Audit
  lists all instances; no Claim button; chrome is Hermes Webapp IA, not another
  DataKnife product.
- Bolster M3 reconcile of these same objects (delete the hand-rolled copy)
- prd-apps copy / gitops-dev Fleet GitRepo
