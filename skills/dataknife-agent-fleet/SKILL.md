---
name: dataknife-agent-fleet
description: "Use when DataKnife k8s agents. Bolster owns Hermes runtime."
version: 0.1.1
author: Lee Chapman, Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [dataknife, bolster, inferge, hermes, kubernetes, acp]
    related_skills: [github, sayagaki]
---

# DataKnife agent fleet

Plan and change how DataKnife runs Hermes (and CLI ACP backends) on Kubernetes.
Bolster **is** the Hermes runtime operator (StatefulSet, PVC, Webapp 9120) plus
the command plane. Do **not** install `hermeum/hermes-agent-operator` or emit
`HermesAgent` CRs. Inferge is the board. Do not start a sibling operator repo.

Layer table and CRD mapping: `references/layers.md`.
nprd-apps Slice 0 (`bolster/deploy/nprd-apps/`, Traefik, secret, NetworkPolicy, Fleet copy): `references/gitops-nprd.md`.
Canonical product docs: `README.md`, `docs/{ARCHITECTURE,BUILD,CLIENTS,CRDS,DIRECTOR,PLAN}.md`.

## When to Use

- User wants Hermes on k8s, a worker dashboard, Desktop Remote machines, or
  Cursor/Codex/Claude Code/etc. as the model behind Hermes
- Inferge / Bolster / Hamon / Billet / Coder-template worker questions
- "Reuse vs create" for an agent operator

Don't use for: Freya peels, Sayagaki review engine, rancher-deploy cluster IaC,
local Hermes Desktop config (load `hermes-agent`), or a household SimpleFIN /
bank-feed MCP (load `household-bank-feed` — not a Bolster peel, not nprd).
Household extra-space Mobile (own hash URL, not Slice 0) **is** this skill —
see `references/layers.md` (Household extra space).

## Procedure

1. **Name the layer**, not a new repo. Client / runtime+command / intake /
   observe / inference — see `references/layers.md`. Runtime and command are
   both Bolster. Done when the ask maps to one owner each.
2. **Read Bolster docs first** (`README.md`, `ARCHITECTURE.md`, `BUILD.md`,
   `CLIENTS.md`, `DIRECTOR.md`, `PLAN.md`). Expand those; do not open a sibling
   operator and do not wrap Hermeum. After chrome is on main, docs/Harbor/
   Makefile are a **new** worktree off `origin/main` — do not amend an approved
   chrome branch or dirty `bolster checkout`. Grep README/PLAN/CLIENTS/
   ARCHITECTURE for bootstrap / not-implemented / operator-install-at-M5;
   DIRECTOR.md is chrome IA only. Done when the change has a home in Bolster
   (`deploy/` or the operator) or a gitops-dev **copy** of Bolster objects.
3. **Runtime proof before reconcile (Slice 0).** Default cluster is
   **nprd-apps**. Source of truth: `bolster/deploy/nprd-apps/`. Apply with GitLab
   CI on `main` or `kubectl --context nprd-apps apply -k deploy/nprd-apps`.
   Overlay recipe: `references/gitops-nprd.md`. Create `hermes-gateway-env`
   on-cluster before apply. Fleet copy in gitops-dev is deferred. rancher-deploy
   stays cluster IaC. If gitops-dev still has a Hermeum HelmChart /
   `HermesAgent` overlay, close it — do not merge or apply it.
4. **One owner first.** Prove the live hash host from director Create Space.
   When Desktop prompts for SSO, pin operator-managed hash OIDC first and test
   session token separately — do not block SSO on token-mode Desktop proof.
   Desktop **Token-gated dashboard** / “There is no browser sign-in flow” is
   `/api/status` without `self-hosted`, not a Desktop bug and not missing
   Authentik Role — curl that path after the ConfigMap pin.
   Otherwise finish Remote Test (HTTP **and** `/api/ws`) before tenancy.
   Overlay STS `gateway` is the clone template (`replicas: 0`); do not delete
   that object — `create_space` still `sts_api.get("gateway")`. Director API
   cannot stop or delete Slice 0. Replace leftover apex by Create Space first
   (clone needs a live `gateway` STS), then scale leftover to 0 and delete
   Ingress `gateway`, then overlay-PR so GitOps cannot republish apex. Authentik on **this** instance is Hermes
   **self-hosted OIDC** (same URL, same STS/PVC) — not a second gateway and not
   Traefik ForwardAuth. Multi-user isolation is still one Bolster `Agent` (own
   STS + PVC) per person. Do not share Slice 0’s session token, extra public
   ports, or path prefixes (`/lee/`). Keep it simple: one URL → one owner.
   Recipe: `references/gitops-nprd.md` (Authentik).
5. **Self-service is director, not more overlay YAML.** GitOps once for the
   director **site** is `Deployment/bolster-operator` (`operator.yaml`). The
   process serves chrome and SSA-applies Service `director`, Ingress host
   `bolster.dataknife.net` (omit `secretName` — Traefik default `*.dataknife.net`,
   same as gateway apex), and NetworkPolicy. Overlay kustomize must **not** emit
   that host. Coder analog for spaces: GitOps once is `AgentClass` + `AgentFleet`
   (quota / warm replicas). Users SSO into a **director** Authentik app
   (group-gated in Authentik) and **Create Space** / start / stop / open.
   The operator **ensures** that app (slug `bolster`, public PKCE, same
   `authentik::ensure` path as extra-space) — not overlay YAML, not Traefik
   ForwardAuth, not a chrome `me` toggle. Operator already serves `GET /api/me`;
   unsigned chrome is 401 `sign in`. `signedIn = true` / `const me = "lee"` **are**
   leftover. A household browser that always shows that owner on
   `bolster.dataknife.net` is a remaining stub or a leftover session — not hash-host Authentik. Hash hosts `<hash>.hermes.dataknife.net` are real OIDC
   bound to that space's users. Unsigned chrome must not paint two Sign in
   controls (pagehead + in-pane card): one full-page gate, **Unleash Hermes**,
   bench wait-loop, one Sign in.   Product Sign in is Authentik (one hop); do not
   add a Continue sheet. Start `/auth/login` immediately behind the snap — do not
   wait for `onended` then navigate. A top-level `location.href` at click unloads
   the clip, so overlap is not moving `go()` to the top of `signin()`. Warm IdP
   session: vanish into chrome as she finishes. Cold session: snap clears onto
   Authentik already in progress. Sign-in mascot is `hermes-girl-bench` + `hermes-girl-snap`,
   not the upgrade `hermes-girl-panel` clip. After `/api/me` ships, `signedIn =
   true` / `const me = "lee"` **are** leftover. SSO is a **new** worktree off
   `origin/main` — do not amend an upgrade/catalog worktree, and do not fold
   phone chrome into an isolation hop. Hop is unconditional top-level
   `location.href = "/auth/login"` (Authentik `X-Frame-Options: DENY` — do not
   iframe). Director authorize adds `prompt=login` so a signed-out IdP session
   cannot auto-SSO as the previous user; that query lives in the operator
   authorize helper, not as a director.html substring. Live leftover-check is
   the hop plus absent `ssoFramedIdp`, not `prompt=login` in HTML. Slice 0 is 1-user (`BOLSTER_DEFAULT_OWNER=lee`):
   list / create / toggle / delete / size mutate live STS. Mutations require the
   PKCE session cookie (`GET /api/me`). Do not keep a LAN CIDR mutate gate beside
   session. NetworkPolicy `director-ingress` still Traefik + LAN for HTTP
   reachability only. Director SSO owns identity. Multiple people
   creating spaces is that director app — do not add them to one hash Authentik
   binding (every extra user is a full machine owner) and do not mint
   `AUTHENTIK_TOKEN` on `akadmin` / bootstrap. Group-gate the director with Authentik **group** policy — `ensure_user_bindings`
   posts user pk only (`Binding { user }`, no group). `ensure()` must `find_group`
   every `desired.allowed_groups` **before** creating the public PKCE client;
   `MissingGroup` drops a leftover unbound director app then returns Err — do not
   warn-and-continue after the app exists. Callback `user_in_group` before
   `mint_session`. Clear the PKCE cookie on SSO error. GitOps
   `BOLSTER_DIRECTOR_GROUP` / `BOLSTER_ADMINS`; omit `BOLSTER_DIRECTOR_MUTATE_CIDRS`
   and `BOLSTER_DIRECTOR_TRUSTED_PROXIES` from `operator.yaml` once App no longer
   reads them. After SSO, Request stamps
   `preferred_username` as `space.owner`; extra-space `allowed_users` is
   `[space.owner]`, not leftover `BOLSTER_DEFAULT_OWNER`. Chrome identity is
   `GET /api/me`. Audit/Fleet only if admin. 1-user may mint the API token on the owner if they
   can open Admin; more than one creator: mint on service account
   `bolster-operator` (not Friday) so provisioning is not a human login. The later director API creates the
   `Agent` CR. Owner is the IdP `preferred_username` at create time, not
   `allowedUsers` in `deploy/nprd-apps`. There is **no user-facing Claim** —
   Create Space binds this SSO session immediately (takes a matching warm replica when
   one exists). Warm replicas are **admin-only**. Admin **Audit** lists every
   instance (owner, phase, slug, Authentik app). Empty `allowedUsers` must be
   legal for unclaimed OIDC.   Load `ui-mock` and stop for approval when director
   chrome/IA changes.   After approval, copy the mock into operator
   `web/director.html` (`include_str!`) in a scratch worktree off `origin/main`
   via Python pathlib: restore the product HTML comment (`Friday is Desktop-only`),
   cut `<script>\nconst MOCK` through `const PROVIDERS = [`, and drop a MOCK
   `spacesPollMs` branch. Leftover-check that HTML file for `Request space` /
   `Hermes - ` anywhere, and `DNS-01` only on non-comment lines — origin/main
   already comments DNS-01 for Friday-desktop-only; rust tests still mention those.
   Strip MOCK/`MOCK_SEED`/fake POST intercepts. After SSO, leftover-check `signedIn = true` / `const me = "lee"` as mock needles.
   Unsigned live `/api/me` is 401 `sign in`. Do not copy mock seed hist or timeout catalogs.
   Stamp Small on the clone JSON before create. Gate is `make ci`, not
   `make verify`. Chrome tests in `crates/bolster-crd/src/director.rs` are the
   identity contract (5-hex host, Friday Desktop-label-only, Stop/Delete
   Space|Worker, `function esc(`). TLS chrome is cert status+expiry — if tests
   still grep `DNS-01` in the stats cell, update the asserts with the row. Next visual chrome still mocks first. Do not mock-gate
   operator HTTP that only serves already-shipped chrome. Director chrome is Hermes Webapp IA (left sidebar) with Desktop
   **nous-alt** colors when they want light/dark blue — not Inferge, Sayagaki,
   Hamon, High Command, or dashboard Teal-dark.   YOU: Spaces only (no Models tab) — list is always `mine()`, even for admin. Audit lists every extra space; leftover Reset and admin size live there, not on You.
   First-time OAuth / OpenAI-compatible attach is Hermes Web on that space.
   Hermes Web owns TTS, personality, approvals, timezone, memory, context,
   image input, and raw YAML — do not add those fields, a TTS fold, Save TTS,
   or Save config on director inspect. Inspect is Connect (`details.adv` caret, flush, no `.panel`) only, except while `updating` — then hide packs, stats, metrics, and folds and show `upgradePanel` (create bar is first Create only). **Reset Hermes** is a refresh/rotate SVG (`ic.reset`)
   in the space-card confirm pack next to Start/Stop/Delete — not a labeled
   danger button at inspect bottom-right. Click opens the Reset Hermes sheet
   (clone-template restore on that space only; PVC stays; next Hermes Web open is
   first-time setup). Confirm control is `btn danger icon` `data-reset-ok`
   `aria-label="Reset Hermes"` with `${ic.reset}`. No Advanced fold — drop the
   `<details>` entirely; emptying it is leftover. Do not restore Personality /
   Approvals / timezone / memory / context / image / raw YAML / Save config:
   `saveCfg` never wrote the cluster. Do not add a Director TTS preview when the
   TTS fold is gone. Chrome leftover-check `${ic.reset}` / `aria-label="Reset Hermes"`
   / absent `summary>Advanced` / absent `defaultTts`. When rewriting DIRECTOR.md,
   grep the whole file for Advanced / Reset Model / TTS PUT — the Chrome section
   can still name Advanced after the Inspect paragraph is patched. Operator keep of
   mapping-indent `tts:` / `voice:` is rust rewrite, not client `yamlFor`. Spaces
   `patchLive` list is `mine()`; Audit is extras. Do not splice `inspect(s, isAdmin)`
   onto Spaces or a `size-row` appears on You. Audit size is a compact pack
   `select[data-admin-size]`, not a whole-line Size readout. Any Bolster rewrite of
   `{name}-config` (model, OIDC, image) must keep mapping-indent `tts:` and `voice:` —
   that is Bolster's only TTS job. Do not stamp per-space TTS keys onto overlay
   `envFrom` secret `hermes-gateway-env`. Hermes does not read yaml `tts.api_key`; it
   wants process env / PVC `.env` `ELEVENLABS_API_KEY` / `XAI_API_KEY` or nested
   `tts.elevenlabs.api_key` / `tts.xai.api_key`. Overlay clone template stays Edge.
   Character-like assistant voice is ElevenLabs Voice Design of an **original**
   voice — not film audio, not Edge. Load `ui-mock` and wait; leftover-check
   `summary>TTS`, `data-tts`, `Save config`, `Reset Model`, `const MOCK`. Do not
   commit mock builders or one-shot apply scripts; they stay in scratch. No
   Default-model select. No Catalog, no ACP
   setup on the director. Remote inference is not a Coder template.   Inspect CTAs: **Hermes Web** and Copy machine URL at the top; no inspect
   Hermes Desktop deeplink (Connect still has Get Desktop). Drop Open. Desktop still labels the Remote **Friday** locally — never Authentik,
   k8s, or slugs. Fleet is unattended Hermes workers for Tang RSI (no Desktop),
   not the quota table and not Freya FACELESS_CONFIG. Audit lists every instance. One
   user may attach many clients to one space (Desktop Machines registry, one
   Primary). A second cluster space is fleet quota (`maxPerUser`), not a Desktop
   limit — isolation is one owner per space. Do not grow a Coder adapter. Depth:
   `references/layers.md` (Director).
6. **ACP is a class field.** Durable pod is always `runtime: hermes` (Bolster
   StatefulSet). Cursor/GitHub/Codex/Claude Code/Antigravity/Hermes live on
   `acp.backend` plus a catalog plugin and a secret bundle. Do not add
   `runtime: cursor` or wrap `dkai-agent`.
7. **Inferge stays intake.** Claim queue → later `AgentTask`. Until M4 a
   gateway-side claim script is fine. Do not berth Coder workspaces.
8. **Architecture changes land as Bolster docs** (then `deploy/`, then M1+
   CRDs that own those objects). Appraise with `sayagaki` before the PR, then
   wait for GitHub `dkai-sayagaki` on that SHA.   Address `request_changes` until
   APPROVE. Cap **5** GitHub rounds, then stop for a human. After the PR is open,
   spawn github `scripts/merge-on-sayagaki.sh` — do not wait for a chat ping.
   After APPROVE on HEAD that script squash-merges; prove deploy/retest. Cap **5**
   merge+prove loops per task, then pause. Do not merge under `CHANGES_REQUESTED`.

## Pitfalls

- Do not install `hermeum/hermes-agent-operator` or create `HermesAgent` CRs —
  Bolster owns the Hermes pod. Live spaces and fleet are director HTTP cloning
  labeled STS (workers: `bolster.dataknife.ai/worker`, no Ingress), not watched
  `Agent` / `AgentClass` / `AgentFleet` CRs. PLAN M1–M4 boxes and bootstrap GitHub
  issues that still name those CRs do not describe the running director. When asked
  if they still align, say no. When told to close them, close the whole listed set
  (`completed` for a finished design review, `not planned` for superseded CRD/README
  tickets) with a comment naming the live replacement — do not keep them retitled
  unless they pick that. README Status that still says request/start/stop are 501
  until director SSO is stale after director chrome. Slice 0 is those objects in
  `bolster/deploy/nprd-apps/`. Do not open a sibling operator repo. Do not revive a
  Hermeum child-CR path because an old PLAN or unmerged overlay still says reuse.
- Do not put agents on Coder / `dkai-agent` / `dkai-hermes` — Bolster durable
  `Agent` + `AgentTask` replaced that path. Coder is EOL for agents (human CDE
  only).  Do not grow a Coder adapter or land remote Hermes inference on
  coder-templates; pin Billet/custom `/v1` on the space via Hermes Web.
- Director OpenAI URL policy: allow public https and LAN `192.168/16` (LiteRT /
  Billet on the workstation). Deny loopback, unspecified, link-local, multicast,
  broadcast, `10/8`, `172.16/12`, `100.64/10`, `0.0.0.0/8`, `192.0.0.0/24`, IPv6
  `fe80::/10`, ULA `fc00::/7`, NAT64 `64:ff9b::/96`, IPv4-mapped denied v4,
  userinfo, `localhost`, `.cluster.local`, `.svc`, `kubernetes`,
  `metadata.google.internal`. Hosted Sayagaki will stamp RFC1918 as SSRF — keep
  `192.168`; do not “fix” LAN by blocking it. Hostname lookup is fail-closed;
  any A/AAAA in the denylist denies. Pin one allowed IP on the OpenAI GET with
  reqwest `.resolve` and `Policy::none()` — validate-time DNS is not connect-time.
  Keep default redirects on in-cluster catalog / `MODELS_DEV`. Run
  `to_socket_addrs` from axum on `tokio::task::spawn_blocking`; quoting the sync
  helper is leftover when the HTTP path already spawn_blocks. Reuse a stored
  `api_key` only when the new base equals `openai_endpoint` of the stored URL
  (trailing slash). Escape `\`, `"`, CR, LF in YAML quotes even if validators
  forbid them. Every OpenAI pin interpolator must call that helper — `set_openai_compat`
  quotes `base_url`, `api_key`, and `model`; a helper used only by `set_model_default`
  still leaves raw `format!(\"\"{base}\"\")` as a confirmed major. PUT OpenAI-compat only when `provider == \"custom:openai\"`. API-key
  keystrokes must not probe; URL input may. Unit tests use TEST-NET-3
  `203.0.113.10`, not a live hostname. Probe/PUT require the session cookie; do not restore LAN CIDR helpers. CRD chrome tests must contain `OpenAI-compatible`, `data-openai-url`,
  `/models/probe`. Add every new `data-*` click target to the director `closest()`
  selector; an extra `}` after inserting a function silently breaks later handlers.
  rustfmt LSP skips untrusted worktrees — run `cargo fmt --all && make ci` in the
  worktree before commit. Do not dirty `bolster checkout`; ship from a
  scratch worktree off `origin/main`.
- Do not treat Inferge README Coder notes as current — workers are not Coder
  workspaces; `CODER_*` is leftover list/health.
- Inferge OpenRouter models live in nprd ConfigMap `inferge-config`
  (`INFERGE_TRIAGE_MODEL`, `INFERGE_TRIAGE_ESCALATE_MODEL`, `INFERGE_ACT_MODEL`,
  `OPENAI_BASE_URL`). The gitops **base** ConfigMap can still name OpenAI ids —
  do not report those as running. Load skill `github` (OpenRouter live pins).
- Do not collapse dashboards: Desktop Machines is the client registry; Bolster
  owns the gateway and directs fleet/tasks; Hamon only observes.
- Do not put a Claim control on the user Spaces pane — Create Space binds the
  signed-in IdP user; Claim is operator jargon and the user will reject it.
  Warm pool and unassigned replicas belong on Admin Audit, not the user list.
  User chrome is **Create Space** (plus `aria-label`, empty copy, inspect note),
  not Request space.
- New spaces pin **Small** from director templates. `clone_sts` copies Slice 0
  resources, so an unpatched clone lands whatever gateway is (often medium).
  Stamp size on the clone JSON **before** create (`SIZE_ANNOTATION` plus Small
  limits/requests); a post-create `set_size` leaves the first replica on the
  template. Write limits onto the named Hermes container, not `containers[0]` —
  an empty array or sidecar would get the class. Create `metadata.annotations`
  if the clone JSON has none.
-  POST `/api/spaces` returning objects is not ready. Chrome shows the bouncing-bar `provisionPanel` until `phase === running` **on first Create only** (Clone template / Volume / Start instance / Publish URL); toast ready only then. Fleet **spin** is that same first-create bar without Publish URL. Start from stopped, pod restart, and image PUT must not flip to SPACE_STEPS because the API still returns `provisioning` — `toggle` calls `markRestarting` and inspect stays on `upgradePanel` (Restart + Start instance / Health check, or from → to + IMAGE_STEPS). `spaceCreating()` excludes `s.updating` so plus does not pluspin. Do not toast `space ready` on STS create. `waitUntil` for workers
  must call a worker-named loader (`isWorker ? loadWorkers() : loadSpaces()`).
  A combined `loadSpaces` that also fetches workers still restamps as never
  seeing worker phase because the loop quotes `await loadSpaces()`. Pin that
  ternary in chrome HTML.contains. Missing `created.name` toasts create-failed immediately — do not poll 40 times then "still creating". Live `POST /api/spaces` may return the **space list**, not `{name, hash, phase}`: treat a JSON array as GET-after-create, pick the name that was not in GET-before (skip `kind === "template"`), and poll that row. Do not `.get("name")` on a list. A finite
  `waitUntil` (40 × 1.5s) then nothing is a defect: PVC bind plus Hermes
  readiness (and `ensure_space_stats` rolls) can exceed ~60s, so chrome must keep a `setInterval` of
  `/api/spaces`.  Arm a poll at
  boot: 2s while any space or worker is `provisioning`, 8s idle (that also
  keeps Disk/Net/CPU moving).  Poll and create must call `patchLive()`, not
  `render()`. HTML `data-*` cannot store NUL — `dataset.names` joined with
  `\0` never matches, so every tick remounts inspect (Processes close,
  `@keyframes bar` restarts). Join names with `|`. Keep the existing `.progress`
  node (`patchProvision`); capture/restore `<details>` by summary text when a
  full rebuild is unavoidable. Create `.finally` also calls `heads()`.
  `heads(force)` skips rewrite when `[tab,busy]` is unchanged so pluspin does
  not restart. Fleet inspect uses the same `data-phase` + `patchProvision` as
  spaces. Audit must patch in place the same way (`data-audit`, `patchUpgrade` /
  `isFirstCreate` then `patchProvision`) — `if (on.id === "audit") { renderAudit(); return; }` remounts every poll, restarts the mascot, and paints SPACE_STEPS on extras once `updating` expires while k8s is still `provisioning`. Create bar is first Create only, including Audit extras that already had a hash/PVC. Gate with `seenReady` (running/stopped, pvc bound, persist), not `!updating` alone. Do not restore a Models pane or
  `patchModels` / `renderModels` on poll.
  `patchList` attribute selectors use `CSS.escape` on the name.
  Re-check phase after the last fetch before toasting still-creating. A refresh
  is not an acceptable ready signal.
  `ensure_space_stats` / `shareProcessNamespace` rolls extra pods onto
  provisioning too — chrome must poll those back to running; do not click
  Create or Delete on live during that prove unless the user asked.
- Skin the director as Hermes Webapp IA (left sidebar, Mona/Oswald, 12px floor,
  mono slugs). Light/dark **blue** = Desktop nous-alt (`#F8FAFF` / `#0D2F86`,
  `#0053FD`). Do not ship dashboard Hermes Teal as the director dark theme when
  they asked blue. Inferge CRT, Sayagaki bone paper, Hamon cyan, High Command
  gold, and industrial copper are other tools.
- Do not list default models until a subscription is attached, and then only
  that provider — an unfiltered catalog is wrong.  Default select is
  `GET /api/spaces/:name/models` (`s.llm.catalog`), not `PROVIDERS[].models` and
  not `llm_from_yaml` of the yaml default (that is a one-item stub). Query
  in-cluster `http://{name}.{ns}.svc:9120/api/models` then `/v1/models`, then
  public models.dev xAI-provider ids — do not mount `hermes-gateway-env` or
  grant secrets so the operator can call grok with a key.  Hermes
  `/api/models` on the hash host is 401 without that space's session — a 404 on
  the director route is a missing query, not proof the catalog is one model.
  A one-id catalog with `source: query` equal to yaml `model.default` is
  `merge_catalog` after in-cluster 401/empty — still union models.dev xAI ids;
  do not treat that stub as the queried list. Do not mount dashboard secrets to
  unbreak the 401.
  Do not restore Models nav/dock/`modelSpaces`/`patchModels`/`renderModels`.
  Remote OpenAI-compatible attach is Hermes Web; operator probe chrome may still
  pin `OpenAI-compatible` / `data-openai-url` / `/models/probe` as Connect /
  in-cluster GET `{base}/models` — those bake needles are not a Models tab.
  Remote is **one** OpenAI-compatible URL (Billet, LiteRT, llama.cpp, or any `/v1`) — not
  two kinds (Billet vs custom). Chrome debounce-probes via director
  `POST /api/spaces/{name}/models/probe` (operator GET `{base}/models`, no
  redirects) — the browser cannot hit LAN `/v1` (CORS / mixed content). The
  model control is that catalog **select**, not a typed id and not a Probe
  button. Empty URL keeps the select disabled. PUT with `provider: custom:openai`
  plus `base_url` writes `custom:openai` and replaces `custom_providers` (`name:
  openai`). Empty `base_url` on that provider reuses the stored URL. PUT with a
  subscription `provider` (`xai-oauth`, `nous`, …) must `set_subscription`
  (yaml `xai`/`nous`/…) and drop `custom_providers` — chrome `pinSubscription`,
  not `attach()`. `llm_id` passes `custom:openai` through; do not map it to
  `openai-codex`. Quote `model.default` so `hermes3:8b` is valid YAML; allow `:`
  in ids. Slice 0 stays GitOps (409). Line-based YAML, no serde_yaml.  Attach
  for cloud is Hermes on the space writing PVC `auth.json` (`hermes auth add`),
  not director-baked device codes. Nous is device-code; xAI/ChatGPT are browser
  OAuth on the gateway. Not Cursor ACP and not a director Catalog.
  Live leftover Slice 0 SuperGrok yaml on extra spaces is **cloned**, not attached — `s.llm.id === p.id` paints another user's sub as theirs. `LlmView.attached` vs `cloned`; pin annotation `bolster.dataknife.ai/model-pinned` (`1` attached, `0` detached, else default-owner grandfather when provider present). Drop Models chrome (`modelSpaces` / `spaceAttached` / `data-detach` / This space only). Spaces list is always `mine()`; leftover Reset for other owners is Audit (`inspect(s, true)`), not You. Members and admin share that You list. Reset Hermes PUTs `{ model: "-", provider: "" }` and strips mapping-indent `model:` on **that** space only (does not wipe `tts:` / `voice:`). Empty `PUT {}` is **not** detach — `is_detach_model` is empty provider **and** `model.trim() == "-"` (empty body 400 `model required`). Chrome and bake tests pin `JSON.stringify({ model: "-", provider: "" })`. Do not treat omitted provider as detach. STS metadata annotation merge-patch is not a pod recycle; prove extra-space `startTime` unchanged. Create-time strip and operator image roll do not rewrite live leftover CMs — leftover is Reset/remount, not another isolation hop. Prove leftover **per** `{name}-config` (mapping-indent `provider: xai-oauth` / `default:`) — do not copy the previous prove onto every extra. STS/CM pin `0` plus no mapping-indent model block is already reset; grandfathered default-owner yaml can remain on another space until Reset. Chrome tests: `chrome_reset_hermes` (not `chrome_models_are_per_space`) plus
  `chrome_inspect_drops_tts_and_advanced` / `chrome_inspect_drops_tts_preview`; bake
  `html_is_baked_into_operator` (not `html_is_baked_into_the_operator_binary`) pins
  `Reset Hermes` / `aria-label="Reset Hermes"` / `${ic.reset}` / `function resetModel` /
  `data-reset` / `function extraSpaces()` / Spaces `const list = mine()` (not
  `isAdmin ? extraSpaces() : mine()` inside `renderSpaces`) and forbids `summary>TTS`
  / `summary>Advanced` / `Reset Model`. Reset chrome must skip Slice 0 (`gateway`); a confirm sheet that then toasts `cannot patch Slice 0 gateway config` is a dead-end, not leftover-check failure.
- Do not treat empty `GET /api/spaces` as a healthy chrome. Overlay dropped
  `app.kubernetes.io/name: hermes-gateway` so STS may only have part-of/cluster/
  managed-by; a name-label list returns `[]`. Chrome that throws on `!data.length`
  keeps demo and hides it. Probe `bolster.dataknife.net` with curl after unsetting
  `SSL_CERT_FILE`/`CURL_CA_BUNDLE` — web_extract blocks private/internal hosts.
- Do not treat Desktop `hermes://` as pairing — it opens in-app routes
  (`hermes://open/settings`). Machine URL is still HTTPS paste.  Put **Hermes Web** and Copy machine URL on the inspect top row — not a
  Hermes Desktop deeplink (`hermes://open/settings`). Connect still documents
  Get Desktop.
  Hermes Web opens the hash host (`web` = `url` =
  `https://<hash>.hermes.dataknife.net`). Overlay does not publish apex
  `hermes.dataknife.net`; Overlay must not emit apex `hermes.dataknife.net`. Do not keep a deploy-job
   `kubectl delete ingress gateway` after that Ingress is already gone —
   `--ignore-not-found` is a no-op every pipeline. Overlay STS `gateway` is the clone
   template (`replicas: 0`); do not `rollout status` it — kubectl treats 0/0 as
   complete immediately.  Wait on `deployment/bolster-operator` in namespace `hermes`
   (`kubectl --context nprd-apps -n hermes`) and director `/api/health` instead.
   `-n nprd-apps` is NotFound.   After squash, GitLab `ref=main` can still list the
   previous SHA — wait until a pipeline `sha` matches `origin/main` before treating
   a green pipeline as this deploy. On a MERGED PR, `gh pr checks` still lists the
   pull_request run — **Push to GitLab skipping** there is expected and is not the
   mirror. Wait `gh run list --commit <mergeSha>` (event **push**), then GitLab
   `publish` + `deploy-gateway` on that SHA. Snapshot extra-space pod `startTime` **before**
   that wait so the prove has a baseline. Harbor tag is the 8-hex merge SHA. After
   then leftover-check **live** director HTML with `curl -o` a
      scratch file then `grep -c` (positives: Reset Hermes, aria-label="Reset Hermes",
      ${ic.reset}, data-reset, function resetModel,
      extraSpaces, markRestarting, RESTART_STEPS, updateSteps, function upgradePanel, function patchUpgrade;
      negatives: Reset Model, summary>TTS, summary>Advanced, data-tts, defaultTts, Save config, Personality,
      data-tab="models", modelSpaces, patchModels,
      data-detach, This space only., const MOCK, signedIn = true, const me = "lee",
      class="btn icon busy").
   Do not `python3 -c` or a heredoc on a waiter-notify turn. old RS
   pods can stay Running until `deletionTimestamp` — that is not a failed roll.
   Isolation hop is director chrome + authorize query; overlay `set-images` rolls
   the operator Deployment only — extra-space STS keep birth sidecar until stop
   or Hermes Update.   Extra spaces get `{name}-config` with hash
   `public_url`. Director Request + extra-space reconcile own Authentik OIDC
   (`authentik::ensure_space`, slug `hermes-<hash>`), then write
   `dashboard.oauth.self_hosted`. Delete extra space drops that Authentik app +
   OAuth2 provider after k8s teardown (`authentik::drop_space`); 404/403 warn,
   k8s still succeeds. Call it after STS/Service/Ingress/CM/PVC + `drop_hist`.
   Skip `SLICE0_NAME` / `gateway` and skip if `AUTHENTIK_TOKEN` is unset. Guard
   slugs with `is_space_oidc_slug`: `hermes-` plus 5 or leftover 16 lowercase hex
   — reject `hermes`, `hermes-webapp`, `hermes-gateway`, uppercase. DELETE the
   application then the OAuth2 provider by pk; also try the leftover 16-hex slug.
   `delete_ok` treats 204/404 as success; bind `response.bytes().await?` before
   `from_utf8_lossy` (empty bodies are not JSON; a temporary Bytes cannot be
   borrowed into `Error::Http`). Do not delete Authentik users. Do not bulk-sweep
   leftover apps — drop only the space being deleted. Live prove: POST a throwaway
   extra space, wait `running`, DELETE that name; GET the slug 404. Do not delete
   the user's existing extra space. Do not drop leftover overlay slug
   `hermes` / `hermes-webapp`. Do not call CLI `run_ensure()` from the
   director — that path is global `BOLSTER_AGENT_NAME`. Request pin is
   best-effort: missing token, missing `AUTHENTIK_URL`, or Authentik HTTP
   error keeps session-token yaml; reconcile retries. Do not `?` those errors
   out of `create_space` — a failed Request leaves no space to pin.
   `clone_sts`
  must fail if it cannot pin a ConfigMap volume off `gateway-config`; do not
  silently keep Slice 0 config. Request-space Service/Ingress failures must
  unwind the STS and ConfigMap or the next retry 409s. Operator Role
  ConfigMaps need `delete` (manual `operator-rbac.yaml`, not kustomize).
  A hash Host that 302s `/auth/login` then
  `https://hermes.dataknife.net/auth/login?…&public_host_hop=1` (SPA
  `https://hermes.dataknife.net/#/`) was leftover Slice 0 `public_url` on the
  same Service — not a Traefik Host rewrite. Extra-space `{name}-config`
  pins hash `public_url` so that hop must not return.   Do not click Create Space or Delete on live Slice 0 while
  checking the site unless the user asked. `window.open`
  from director is blocked in the Hermes preview pane — fallback
  `if (!w) location.href`. A click that leaves the director URL unchanged did
  not launch Web;  `desktop_preview` `open` the hash URL instead.  You/Spaces list title and Audit **Name** use `displayName`: 5-hex → **Hermes <hash>**
  (space, no dash; leftover-check still fails `Hermes - `). Backend slug stays
  `hermes-<hash>`. Not a ` - <num>` suffix. While `phase === provisioning`, list
  subtitle is the current `SPACE_STEPS` label (not another Creating…) and inspect
  heading is that same **Hermes <hash>** title (k8s `s.name` stays the 5-hex API id). Extra-space STS
  name **is** the 5-hex. `allocate_space_name` seeds sha256 of `bolster-space-alloc`
  plus cluster/namespace/owner plus caller `mix` (unix nanos wrapping_add occupancy
  wrapping_add 1) plus probe `n` — never the object name and never a `rand` crate.
  Digest-of-`space-N` cannot equal the name, so do not sequential-name then hash.
  `is_hash_name` is 5 lowercase hex; `space_hash` returns that name as-is. Slice 0
  `gateway` and leftover numbered names still digest `cluster/namespace/name`.
  Create `taken` is live STS names union listed hashes; if a listed hash is empty,
  still insert `space_hash` of that name so leftover digest occupancy stays reserved.
  Probe the full 5-hex window (`n` in `0..2^20`); return `Exhausted` — do not document
  “retry a new name” if the allocator hard-errors. Do not keep leftover numbered STS
  as a forever identity to avoid PVC rename — recreate them after hash-as-name is live.
  This identity change is a new worktree off `origin/main`, not an amend of chrome/poll
  and not an unrelated Models pin PR. Authentik slug/client (`hermes-<hash>` /
  `hermes-<hash>-webapp`) IDs the **machine**; policy binding on the space owner IDs
  the **person**. Authentik application **and** OAuth2 provider display names are **Hermes <hash>**
  (`space_display_name`; same as chrome). Slug/client stay `hermes-<hash>` /
  `hermes-<hash>-webapp`. Not the bare 5-hex, not `{hash} Hermes`, not `Hermes - <n>`.
  Provider PATCH already sends `name` as `desired.application_name` in the same JSON
  as grant_types. `Provider.name` is `Option<String>`; skip the name clause when
  Authentik omits it (`is_some_and(|n| n != name)`). A major that `needs_patch`
  name-mismatch never sends `name` is leftover when that object already has
  `"name": name` — grep the body, not the predicate. Pin a test that PATCHes stale
  `{k8s} Hermes` to **Hermes <hash>**. Do not leftover-approve. Bind extra-space `[space.owner]` from the Request session — leaving
  `oidc_users` on the overlay default owner keeps every extra space on that user.
  Do not grow one hash app's user list for multi-user.
  Not `gateway` and not **Hermes - <hash>**.  TLS stats are `valid`/`expired`/`revoked` plus expire
  date from the cert-manager Certificate CR (`notAfter` + Ready), not Secrets
  and not `*.hermes.dataknife.net · DNS-01`. Format expiry `MM/DD/YY`
  (`03/18/27`), not `18 Mar 2027`. Parse RFC3339 including HH:MM:SS —
  date-only unix marks a still-valid cert expired on its expiry day. Reject
  month/day outside 1–12 / 1–31 before indexing a month table (`m=0` is Jan).
  Apply `+HH:MM`/`-HH:MM` so `Z` and `+00:00` agree. Role needs
  `cert-manager.io` certificates get/list (manual `operator-rbac.yaml`). Stop/Delete
  confirm **Stop Space** / **Delete Space** (Worker on Fleet); delete copy is
  *You will lose your data on …* plus red *This cannot be undone.* Theme is Auto
  → Light → Dark (36px icon in the pagehead).
- Fleet tab is unattended Hermes (Tang RSI workers, no Desktop). Audit is the
  instance table. Quota/warm pool is not the Fleet tab. Do not reuse Freya
  FACELESS_CONFIG. Failed chrome fetches (`/api/spaces`, `/api/workers`) must
  empty those arrays — restoring demo seed (baked codes, Inferge workers) is a
  defect. Spaces and Audit hide `kind === "template"` (Slice 0 `gateway` clone;
  DELETE is 409). Empty Audit copy is **No spaces yet**.  Template settings is `details.adv` stacked fields (Small / Medium / Large,
  save on edit). Size name is the hard limit — no Limit/hardTop control.  PUT `/api/spaces/{name}/model` rewrites top-level `model.default` and, when
  pinning OpenAI-compat or a subscription, `model.provider` plus the
  `custom_providers` block. Restrict ids to ASCII alnum plus `.:-_/`, quote the
  default, return `Result` and fail when no top-level `model:` block —
  interpolating the raw string is YAML injection. Nested `model:` keys are not
  that block. Parse `custom_providers` only from the `name: openai` entry. Attach stays Hermes Web; do not restore
  director-baked `url`/`code` to silence a missing-catalog note. Fleet Spin clones
  the gateway STS as `bolster.dataknife.ai/worker` (no Ingress, no Authentik).
  Default omitted `replicas` to 1 — the clone template is 0. Share toggle/
  replicas/size with a `worker: bool` kind check; a blanket `!is_worker_sts` on
  those helpers also blocks workers. `clone_worker_sts` takes `&WorkerBody`.
  CPU/mem is metrics-server (`metrics.k8s.io` pods get/list on the operator Role,
  still manual `operator-rbac.yaml`); fail-open empty usage and sum replica pods
  by STS name. Parse quantity suffixes `n` (nanocores) and `Ki` — unknown suffix
  is 0 and the loader skips 0/0, so empty `usage` is not proof metrics-server is
  down. Git YAML having `metrics.k8s.io` is not the live Role. Disk used and
  network rate come from a `stats` sidecar on each extra space/worker STS
  (`statvfs` on `/opt/data`, `/proc/net/dev`), not kubelet. Chrome cap is
  `diskCap` (PVC capacity), not template disk. Network is rx+tx delta vs 1 Gbps;
  the first poll has counters but no rate. Sidecar listens on cluster Service
  port 9121 (`GET /stats`); do not add it to Ingress or Traefik. Overlay STS
  container is **`hermes`** / `webapp:9120` — not named `gateway`. Sidecar is
  extra container `stats`, operator digest tag (never `:latest`), `args: ["stats"]`, own
  `runAsUser`/`runAsGroup` 65532 (pod is 10000; distroless USER is 65532).
  `clone_sts` injects after pinning config; `ensure_space_stats` patches live
  extra STS so existing spaces get it without recreate.  Recycle a running extra space only when the sidecar is missing, `:latest`, or
  `shareProcessNamespace` is off. Operator SHA rolls used to bounce Hermes because
  `ensure_space_stats` retagged `stats` in the same pod template — Hermes image
  did not change. Kubernetes cannot restart one container; `image_rollout_patch` of
  stats still recycles `hermes`. Do not split stats into its own pod while extra-space
  PVC is RWO (`truenas-csi-nfs`), procs/net need `shareProcessNamespace` / this-pod
  `/proc/net/dev`, scrape is the space Service `:9121`, and the Role has no Deployments.
  A newer digest applies when `replicas == 0`, or piggybacks on Hermes `set_image`
  **only if** the STS already has volume `name: data` **and** an existing `stats`
  container (Harbor `:latest` has no `stats` command). Strategic merge of `{name,image}`
  onto a missing container is a bare sidecar (no mounts, no args, no securityContext).
  `oidc_rollout_patch` / `set_size` do not piggyback unless taught — a running replica
  keeps the birth sidecar until stop or Hermes Update. Harbor operator SHA **is** the
  stats binary; defer applying it rather than inventing `bolster-stats` unless they ask
  that cut. Prove an operator roll by extra-space pod `startTime` unchanged; sidecar tag
  lagging the operator SHA is expected — do not treat that lag as a failed roll
  and do not recycle a running extra space unless remount is required. Overlay `gateway` stays sidecar-free — clones
  inject. Clone fixtures that assert `containers[1] == stats` must include volume `data`;
  add a skip-when-no-data **and** skip-when-no-stats-container test. Depth:
  `references/gitops-nprd.md` (Stats sidecar). Director scrapes
  `http://{name}.{ns}.svc:9121/stats` in a `tokio::task::JoinSet` with one
  cloned `reqwest::Client` (400ms timeout) so N unreachable sidecars stay one
  timeout, not N sequential builders. `stamp_size` / `image_tag` /
  `container_resources` find `hermes` by name, not `containers[0]`. Overlay NP
  9121 `from` must set **both** `namespaceSelector` (`hermes`) and `podSelector`
  (`app.kubernetes.io/name: bolster-operator`) on the same item — a lone
  `podSelector` matches that label in every namespace. Do not grant director
  `nodes/proxy` and do not leftover-approve it after Sayagaki cycles: RBAC cannot
  path-scope, nprd `nodes/stats` 404s; change the source. Pulseblade k8s
  collector is host mounts, not PVC used-bytes; do not grow Pulseblade for
  director chrome. Re-apply `operator-rbac.yaml` after Role growth (manual, not
  kustomize); there is no ClusterRole. In-process hist rings drop on space/worker
  delete.  When widening `clone_sts` / Service ports / `image_rollout_patch`, grep tests for
  the old arity and edit `space_service`/`worker_service` JSON — rewriting
  `stats_service_ports()` to call itself recurses; a new optional stats-image arg
  still needs `None` at every existing call. Python pathlib for those byte ranges, not `patch`.
  Idle 0% is a real sample (spark `[0]`, not “no samples”). Spark Y-max is 100%
  of the size limit (`histPctCap()` returns 100; `usageCard` calls
  `spark(values, histPctCap())`) because `cpuHist`/`memHist` are already percent
  of that limit; auto-`max(values)` fills the viewBox at 1% CPU. Do not restore
  a magic `spark(values, 100)` literal — scouts quote it as clamping
  non-percentage series. Process lists come
  from sidecar `GET /stats` `procs` (capped `/proc`, needs `shareProcessNamespace`).
  Stamp `killable: true` for `proc` (chrome Stop still client-filters the list until a director kill API); `hermes`/`gateway`/`worker` stay false. Cmdline clips stay on UTF-8 char boundaries. Create plus stays
  disabled with a spinner only while first-create POST/`waitUntil` or `phase === provisioning` **without** `updating`;
  list title stays **Hermes <hash>** (`displayName`), list subtitle is the current `SPACE_STEPS`
  label, inspect heading is that title while provisioning. Arm a 2s/8s poll at
  boot so provisioning flips to running without a refresh. Sticky rows under 860px.
  kube-core `ObjectList<T>` has no `Default` — `Ok(list) => list.items, Err(_) =>
  Vec::new()`.  Do not `patch` rust asserts that contain escaped quotes
  (`contains("resources: [\\\"services\\\"]")`) or HTML.contains chrome literals —
  the tool over-escapes; rewrite that byte range with Python pathlib. After a chrome rewrite, leftover-check `web/director.html` only: fail
  `Request space` / `Hermes - ` in the whole file; fail `DNS-01` only on lines
  without `<!--` (the header comment already names DNS-01).  Chrome tests pin
  `armSpacesPoll` / `provisionStepLabel` / `inspectTitle` / `function patchLive`
  / `function histPctCap` / `spark(values, histPctCap())`   / **Reset Hermes** / `aria-label="Reset Hermes"` / `${ic.reset}`
   / `function resetModel` / absent `data-tab="models"` / absent `summary>TTS`
   / absent `summary>Advanced` / absent `defaultTts`
  / `function heads(force)` / `function upgradePanel` / `function patchUpgrade`
  / `upgrade-mascot` / `hermes-girl-panel.mp4` — not the string `Creating…`
  and not inspect `aria-label="Hermes Desktop"`. Do not keep `patchModels` as a required needle. Rust tests still mention
  leftover needles.
- Do not assume this Desktop bills Cursor — read `~/.hermes/auth.json`
  `active_provider` / credential pool; xAI OAuth can be live while `agent` CLI
  exists unused.
- Ignore `DataKnifeAI/hermes-agent` — stale Nous fork; cluster image is
  upstream `nousresearch/hermes-agent`.
- Land Slice 0 on **nprd-apps** first — prd-apps is Coder/human CDE and later
  promotion, not the first always-on gateway.
- Ingress Webapp **9120**, not API **8642** — Desktop Remote Test is HTTP plus
  `/api/ws` on the Webapp; 8642 alone fails Machines attach.
- One public URL is one space. A second Agent needs its own STS + PVC +
  Authentik app + machine URL. Desktop keys connections on that URL; two remotes
  with the same origin are the same machine. Many clients on one URL is fine.
- Extra **public** ports (`:9121` on Ingress/NodePort) are not the multi-space
  plan — UniFi firewall, TLS off 443, and pairing with a port. Cluster Service
  9121 is the in-pod stats sidecar (director scrape only). Overlay Services stay
  9120 for Traefik; extra-space Services add a `stats` port. The public collision
  is only `nprd-apps-wk:443` Host routing.
- Publish extra spaces as `<hash>.hermes.dataknife.net` (hash 5 hex; slug
  `hermes-<hash>`). TLS is overlay Certificate DNS-01 `*.hermes.dataknife.net`
  (`dnsNames` SAN; never wildcard `commonName`). `*.dataknife.net` is one label
  and does not cover nested names. LAN DNS is UniFi Host (A)
  `*.hermes.dataknife.net` (CNAME Alias rejects `*`). Path prefix is a Hermes
  proxy option; Slice 0 stays origin `/`. Nested Host TLS is that overlay
  Certificate. Director chrome/API is operator HTTP at `bolster.dataknife.net`,
  not a static overlay Ingress and not the nested cert. Work in a scratch
  worktree from `origin/main`; do not dirty the product clone. Depth:
  `references/gitops-nprd.md` (Ingress, Director).
- Do not GitOps director Service or Ingress — the operator SSA-applies those;
  overlay kustomize must not emit host `bolster.dataknife.net`. GitOps
  `operator.yaml` **does** ship NetworkPolicy `director-ingress` (kube-system/
  `rke2-traefik` + LAN `192.168.14.0/24`, TCP 8080) so other pods cannot spoof
  XFF before SSA runs. Overlay-wide `app.kubernetes.io/name: hermes-gateway`
  stamps the operator Deployment even with `includeSelectors: false`; keep
  part-of/managed-by/cluster only. Operator Role (`operator-rbac.yaml`) lists
  all STS and filters by pod selector/template `app.kubernetes.io/name=hermes-gateway`
  — STS object metadata does not carry that label. Patching only `ci-rbac.yaml`
  does not change the running operator SA. Gateway Service selector includes
  `bolster.dataknife.ai/space: gateway` so extra spaces do not join it — apply
  that selector only after the STS pod template already has the label, or the
  Service drops endpoints.  STS verbs include create/update/patch/delete; Service
  verbs include delete; ConfigMaps include delete. GitLab overlay apply does
  not touch `operator-rbac.yaml` — a green `deploy-gateway` and matching
  Harbor tag are not proof the live Role has the new verbs; re-apply that
  file and read the Role back. Delete refuses Slice 0 name `gateway`
  and the director Service name. Toggle of Slice 0 must refuse dest 0 (`cannot
  stop Slice 0 gateway` → HTTP 409) and still allow start (0 → 1) — the delete
  guard does not cover stop. Settings ConfigMap `bolster-director-settings` is
  shared RMW: get `resourceVersion` then `replace`/`create`, map kube 409 to
  `settings conflict`, retry. Do not force-SSA that ConfigMap. `ensure()` still
  force-SSA Service/Ingress/NP — different ownership. A test that `include_str!`s
  the file under test and asserts `!src.contains("needle")` fails if the assert
  itself contains that needle — split it (`format!("{}{}", "Patch::Apply",
  "(body)")`).
  GitLab `deploy-gateway` that rolls the operator must **not** `needs:` catalog
  job `publish` (GitHub stamps a missing local job). Stage order is the graph.
  Set job `OPERATOR_IMAGE` plus `${OPERATOR_IMAGE:-bolster-operator}` under
  `set -u`, `kubectl set image deployment/bolster-operator`, wait operator
  rollout, then `https://bolster.dataknife.net/api/health` 200 only — do not curl leftover
  apex `hermes.dataknife.net` as a health gate (Traefik 404 is not a down
  director). Overlay kustomize must not emit `host: hermes.dataknife.net`.
  GitHub Actions `.github/workflows/ci.yml` kustomize is a **separate** job
  from GitLab overlay greps — drop leftover nested-host requires in **both**.
  Do not `rollout status statefulset/gateway` while the clone template is replicas 0.
  Do not keep leftover `delete ingress gateway` after apex is gone. Least privilege: Ingresses get `delete`; NetworkPolicies
  stay without `delete` — a shared `resources: [ingresses, networkpolicies]`
  plus shared verbs grants NP delete. Re-apply the Role object only (not the
  token Secret). Harbor pull needs
  `harbor-registry-secret` already in `hermes` (copy, not GitOps). Operator SA/Role/RoleBinding live in `operator-rbac.yaml` (manual, not
  kustomize). Do not grant `hermes-deploy` roles/rolebindings/serviceaccounts
  (self-escalation) or extra delete verbs so GitOps can apply that Role. A Role
  delete whose replacement already lives in another file is invisible in the
  diff — put the replacement in a new file. Re-apply `operator-rbac.yaml` when
  that Role grows; re-apply the `hermes-deploy` Role from `ci-rbac.yaml` (not
  the token Secret) with cluster-admin kubectl. GitLab cannot grant itself.
  Neither Role gets secrets.
  Depth: `references/gitops-nprd.md` (Validate and ship).
- Occupancy for 5-hex slugs: list Authentik apps (paginate), skip chosen + 5-hex
  + leftover 16-hex self-slugs, adopt 16-hex if 5-hex is missing. Passing only
  this Agent into `occupancy_from_agents` is a no-op and leaves the long slug
  as a false collision or an orphan.
- Put `HERMES_DASHBOARD_SESSION_TOKEN` in Secret `hermes-gateway-env` before
  Fleet — `webapp.public_url` fails closed with no sign-in provider, so the
  listener never starts. Document create as `--from-file=` of a local file, not
  an in-repo `python -c 'import secrets'` snippet — assigned-secret gates match
  that pattern even when no token is present.
- Start the container with `args: ["gateway", "run"]`, not `command` —
  Kubernetes `command` replaces image ENTRYPOINT `entrypoint-dispatch.sh` and
  s6 never starts.
- Use kustomize `labels` with `includeSelectors: false` — `commonLabels`
  rewrites NetworkPolicy `ingress.from.podSelector` so Traefik must carry
  gateway labels or Ingress dies.
- Set pod `runAsUser`/`runAsGroup` **10000** and `runAsNonRoot: true`. Do **not**
  set `fsGroup` on TrueNAS NFS — kubelet `applyFSGroup` FailedMounts on a
  populated `/opt/data/webapp`. Do **not** add a root `chown` init — NFS returns
  Operation not permitted. Fresh `truenas-csi-nfs` volumes are `0777` as uid 0,
  so UID 10000 can write without fsGroup. Init `test -w /opt/data` as 10000 is
  the fail-closed check. After a UID change, delete STS **and** PVC then re-apply.
- Strip `HERMES_DASHBOARD_SESSION_TOKEN` when writing the Secret — the process
  compares the env value as-is; Desktop and `$(cat file)` drop a trailing
  newline, so WS returns `invalid_or_expired_session` while hashes look close.
  Use strip-then-`--from-file` and `rm -f` the stripped copy; never `--from-literal`.
- Prove token auth on a **gated** REST path plus `/api/ws?token=`, not HTTP
  `/api/status` — `/api/status` is public. Desktop token-mode WS is the query
  param; Bearer and `X-Hermes-Session-Token` 403 the upgrade (REST still 200).
  Kube probes stay `tcpSocket` on 9120.
- Do not copy model keys from the laptop `.env` into `hermes-gateway-env`
  unless the user names the provider **and** how to get the value. Slice 0
  Friday uses SuperGrok **xai-oauth** (`auth.json` on the PVC), not `XAI_API_KEY`
  — the laptop env has no that key. Never commit `auth.json`. Spoken replies are
  space-gateway `tts:` / `voice:` (overlay `gateway-config` clones to **new**
  extras; `strip_cloned_model` keeps those keys). Birth extras need a one-shot
  `{name}-config` patch plus remount of **that** STS — a read-only ConfigMap
  subPath does not pick up `hermes config set` or an operator SHA roll. Default
  all-spaces TTS is Edge + `voice.auto_tts: true`. SuperGrok `xai-oauth` is chat,
  not TTS; xAI TTS wants `XAI_API_KEY`. Custom `voice_id` is per-space, never the
  clone template. Skip Nous Tool Gateway TTS unless they want Portal billed.
  Overlay TTS keys still get a failing `include_str!` overlay test first (assert
  `tts:\n      provider: edge` and `voice:\n      auto_tts: true`), then the yaml —
  do not skip TDD because the body is ConfigMap. After `strip_cloned_model`, assert
  `provider: edge` / `auto_tts: true` survive; do not `!contains("XAI_API_KEY")` or
  bare `elevenlabs` — overlay comments still name those. Use `!provider: xai-oauth`
  and `!elevenlabs:` (colon). Depth: `references/layers.md` (Household extra space). Laptop and Friday
  share the same refresh grant; races are possible. Do **not** copy
  `SAYAGAKI_API_TOKEN` onto Friday — mint from Sayagaki `/admin` if MCP is
  added later. Freya `https://freya.dataknife.net/mcp` is 401 without studio
  auth; laptop stdio MCP paths (`pulseblade`, sayagaki `.venv`) do not exist
  in the pod. Copy DataKnife **skills** onto `/opt/data/skills` (tar | kubectl
  exec), `gh` into `/opt/data/bin`, and a short `memories/USER.md`. Skip Apple
  / caveman / office skills, laptop `MEMORY.md`, full `config.yaml`, and the
  laptop kubeconfig / RKE2 admin files. Extra-space kubectl is skill
  `dataknife-kubectl-sso` (Rancher CLI exec + Authentik SAML; do not copy
  `cli2.json`).
  Copy laptop **projects and chats** by merging into the extra-space DBs, not `hermes import` of a full zip. sqlite `backup()` laptop `projects.db` / `state.db` while the local gateway is live (`connect(path)`, not a `file:` URI). INSERT `projects`+`project_folders` and `system_prompts`/`sessions`/`messages` (plus usage/generations) into copies of the space DBs; skip `gateway_routing` and `session_admissions` (laptop paths/uid). **HomeLab stays on This device** (`homelab-infra`: rancher-deploy, gitops-*, UniFi MCPs, DockFire, Pulseblade, CSI) — skip those sessions, archive `rancher-deploy`/`homelab-infra` on the extra space, do not clone those trees unless named. Product chats live on the extra-space Remote. After a merge that copied everything, **split ownership**: `hermes sessions delete --yes` the This-device-only ids (live chat + HomeLab) on the extra space, delete the moved ids on the laptop (never the live session), archive every laptop project except `homelab-infra`, archive HomeLab on the extra space and `rmtree` `/opt/data/git/rancher-deploy`. Session ids must not overlap or Desktop restores laptop `local-*` receipts onto the Remote (`storage_unavailable`). Do **not** copy laptop `gateway.local_policy.v1:` / `session_admissions` (they name this machine). Imported rows with `source=local` and `chat_id` starting `local-` take restore, never `hermes sessions adopt`. CLI adopt also dies: `/opt/data` NFS is uid 0 + 0777 (`unsafe_control_path`); do not chown. Unroute those rows (`source` `local`→`desktop`, clear `session_key`/`chat_id`/`origin_json`), then mint Friday receipts from the extra-space native receipt (`principal_id=uid:10000`, `profile_id=/opt/data`, `legacy_session_id=sid`) plus `gateway.local_legacy.v1:` and `gateway_routing`. Prove with dashboard WS `session.resume` of a formerly refused id — `/api/status` is public and stays `storage: ok` while receipts are missing. Stage the snapshot on the PVC, merge live if sqlite is unlocked; scale the extra STS to 0 (RWO) and swap with a helper on `data-<name>-0` **only when locked** — do not scale to 0 while the user is signed into that Remote. Do **not** replace `config.yaml`, `.env`, or `auth.json`. Keep `/opt/data/backups/*pre-laptop-import`. After merge, delete the staged snapshot plus `-wal`/`-shm`. `hermes project` does not create dirs. Recreate trees at `/opt/data/git/<current-name>` — drop `game1`/`game2` from the laptop path, keep `git`. Dest is the **current product name**, not the old folder (`kith` → `nojutsu`; `dataknifeai-dot-github` → `.github`; Billet supersedes Enodios — clone once). List the clone set and wait; do not clone archived cleanup, Games/Game Servers, EOL Freya, `agent-workspace`, upstream forks, or HomeLab. Shallow-clone confirmed origins only. When two laptop folders map to one dest, DELETE the duplicate `project_folders` row (UNIQUE project_id+path). **Do not UPDATE `cwd`/`git_repo_root` from the laptop session row** — a full-column copy overwrites dest `/opt/data/git/…`; re-apply longest-prefix rewrite after every session-metadata copy. Merge extra messages by original integer `id` when that PK is free (`message_uid` is not unique). Do not rsync laptop working trees onto Small 20Gi. Recipe: `references/gitops-nprd.md` (Laptop projects onto extra space). v1.0.4 Friday
  `schema_version` 35 matches laptop 1.0.8 for those tables; skip extra local-only
  tables (`project_agents`, `sessions_change_journal`). ConfigMap browser uses image Chromium
  plus `--no-sandbox`; `terminal.backend: local` (no docker.sock). STS PATH
  must keep `/opt/hermes/bin` **before** `/opt/data/bin`. Compare latency **sequentially**
  (local `hermes chat --format stream-json` vs Friday WS). Do **not** `kubectl exec`
  `hermes chat` in the pod — PVC `/opt/data` is uid 0 vs runAsUser 10000
  (`unsafe_control_path`); NFS cannot chown. Recipe: `references/gitops-nprd.md`
  (Prompt / latency check) — unique session title, `session.resume`,
  `prompt.submit` **must** include `submission_id`; never `unattended: true` on
  the dashboard token socket.
- Do not switch Desktop `primary` to the cluster Remote from a live **This device** chat — add the Remote, keep `primary` local until the user reconnects. Product chats belong on Friday; HomeLab chats stay on This device — do not promote a live `homelab-infra` session onto the extra space.
  Bolster does not write `gateway-connections.json`.  Mac (or any other Desktop):
  Settings → Machines → Add connection → **Remote machine**, name **Friday**,
  URL from director Copy (`https://<hash>.hermes.dataknife.net`). Extra-space
  `{name}-config` pins hash `public_url` so Sign in must not hop to apex.
  Extra-space Sign in is operator-managed Authentik (out-of-band Secret
  `bolster-authentik` keys `AUTHENTIK_URL` and `AUTHENTIK_TOKEN`, not laptop
  `authentik-ensure`). GitLab cannot create Secrets — apply that Secret out of band like `hermes-gateway-env`; both `secretKeyRef`s are `optional: true` so overlay apply does not crash the director. Do not put the issuer host as overlay `value:`. Neither Role gets secrets verbs. A green GitLab apply and `secretKeyRef` on the Deployment are not SSO: `optional: true` leaves those env vars unset when Secret `bolster-authentik` is missing. Prove the Secret object exists, `{name}-config` has hash `oauth:`, and `/auth/login` is not 404 — then Sign in. Do not `kubectl exec` the distroless operator for env (`/bin/sh` is absent); read the Secret and curl `/api/status` `auth_providers`. When asked what is next after that overlay merges, that Secret is next — do not open a feature PR. Keep overlay `BOLSTER_DEFAULT_OWNER` adjacent to the Authentik refs (one copy). CLI `authentik-ensure` must `required_env` the owner when the optional user-list env is empty — `unwrap_or_default()` binds nobody. Keep
  **Session token** as fallback until Sign in is human-proven on that hash
  origin, then drop it. If Sign in shows Authentik "malformed request", fix provider
  `grant_types` (must include `authorization_code`) — do not rewrite the Hermes
  login URL. Desktop extra-space **offline** with a Ready pod and `/api/status`
  `gateway_state=running` is auth, not sidecar. `401 reason=no_cookie` is an empty
  cookie jar (not a 1h Max-Age by itself). Native store AT-with-empty-RT is the
  usual miss: authorize omitted `offline_access` and the space provider lacked that
  mapping, so no 30-day RT — then native refresh drops the AT. Attach the managed
  mapping, inject four scopes, remount three-scope extra-space YAML (one
  `oidc_rollout_patch`; do not also retag `stats`). Overlay `configmap.yaml` four-scope
  is Slice 0 + tests — extra spaces get inject, not that overlay file. Extra-space
  Hermes honors yaml `dashboard.oauth.self_hosted.scopes` (NoRedirect authorize is
  the proof); do not open a Hermes `_DEFAULT_SCOPES` PR as required for extra spaces.
  After remount, wait hash `/api/status` 200 before hop prove — kubectl Ready can still
  503 while Hermes is starting. List oauth2 providers with `search=` the 5-hex (slug
  `hermes-<hash>` returns empty). Existing Desktop stays AT-only until Sign in once.
  Probe hops NoRedirect: `GET /` 302s to Authentik; public `/login` and 401
  `login_url=/login` do not; `/auth/login` without `?provider=` 422s. Those hops and
  the silent Electron window (`background=true`, 12s, never reveals Authentik) are
  Hermes image — an operator remount does not fix them. Never print native tokens.
  Never relaunch packaged Desktop for CDP. Depth: `references/gitops-nprd.md` (Authentik).
  Recipe: `references/gitops-nprd.md` (Authentik). Token is the
  43-byte file on the Linux box (`~/.hermes/secrets/hermes-nprd-session-token`);
  copy via scp/1Password, never paste in chat. **Test** must pass HTTP and
  `/api/ws`. Same URL in a browser is the Webapp.
- Unset GitLab group `SSL_CERT_FILE` / `CURL_CA_BUNDLE` in rust jobs (or point
  them at `/etc/ssl/certs/ca-certificates.crt`) — the group value is a Harbor
  **host** path and rustup fails with no CA certs. The test job already unsets
  those vars; do not restamp a missing-unset finding when the YAML already has
  it. Harbor docker login must fail closed if `HARBOR_*` credentials are
  missing. Do **not** `apt-get install kubectl` on the rust bookworm image —
  debian has no that package; cargo can pass then the same job dies and
  Harbor/deploy stay skipped. Install kubectl from Kubernetes packages or a
  pinned binary. After GitHub merge, read the GitLab job log past rustup — rust
  green is not the pipeline green.
- Harbor `bolster-operator` matches **freya-operator** chef (`gitops-nprd.md`):
  do not COPY `rust-toolchain.toml` into the Docker planner — channel=stable on
  `rust:1.89` makes rustup re-download on every crates copy. Do not add
  workspace LTO or a `verify` target; the gate is `make ci`.
  `bolster-operator` tests live in the **bin** (`[[bin]]` only) — never
  `cargo test -p bolster-operator --lib` (`no library targets found`).
  Porcelain takes **one** `TESTNAME` — space-separated names error `unexpected argument`; run leftover/detach/bake filters sequentially.
- Director list/request/toggle/delete/size are live STS mutations behind the
  PKCE session cookie. Empty `GET /api/spaces` used to keep demo because chrome
  treated `!data.length` as error — do not restore that. Do not list STS by
  object label `app.kubernetes.io/name=hermes-gateway`. GET `/api/health` stays
  public; `/api/me` and mutations require the session. Do not restore
  `BOLSTER_DIRECTOR_MUTATE_CIDRS` / `BOLSTER_DIRECTOR_TRUSTED_PROXIES` on the
  Deployment — App no longer reads them. NetworkPolicy `director-ingress` is the
  in-cluster HTTP ACL (Traefik + LAN `192.168.14.0/24` to 8080), not identity.
  A leftover GitOps env after the LAN helpers are gone is fail-open documentation;
  drop the keys in the same peel. Diagnose "every browser is this owner" against
  live `/api/me` (401 unsigned) and chrome stubs (`signedIn = true` / `const me =
  "lee"`) — those stubs **are** leftover. Operator ensures director app `bolster`
  (group-gated, `/auth/callback` on the director origin); do not hand-create it in
  Authentik or GitOps it. Never log tokens or `client_secret`; operator does not
  create Authentik users.
- No idle-stop. Size name is the hard limit: small 2C/4Gi/20Gi, medium 4C/8Gi/40Gi,
  large 8C/16Gi/80Gi. Requests start 1C/2Gi. Drop Limit/hardTop from templates and
  chrome. Users request increase only (cannot request a smaller set). Overlay
  gateway VCT stays 10Gi; clones stamp disk from the size template. `expand_pvc`
  must patch every STS data PVC (`data-{sts}-<n>`), not only ordinal 0.
- Disk used is sidecar `statvfs` on `/opt/data`; network is `/proc/net/dev` rx+tx vs 1 Gbps. Do not invent those bytes. Do not grant `nodes/proxy`.  Overlay PVC `data` is `volumeClaimTemplates`, not `template.spec.volumes` — inject/ensure must treat VCT name `data` as the volume. Sidecar image is a digest tag (never `:latest`). Prefer GitLab-set `BOLSTER_STATS_IMAGE` (same Harbor SHA as `kubectl set image`), then HOSTNAME self-pod (this replica so a mixed operator list cannot skip inject), then a unique digest on labeled operator pods (`app.kubernetes.io/name=bolster-operator`, container `operator`). Mixed usable tags skip the list pick so a rollout cannot flap or pin a lexicographic max. Per-STS reuse keeps that STS's usable stats image; do not unique-across mixed live sidecars. A labeled-list success that is mixed or empty must not `return unwrap_or_default()`. Inject when `usable_stats_image`, not merely `!image.is_empty()`. Inject rewrites an existing `stats` image in place (do not append a second container). Skip container inject only when no digest exists; still patch the stats Service port. Operator Role has no `deployments` — do not GET the Deployment as a digest source. Do not restore lexicographic `.max()`. A major that quotes skip-inject `return;` is leftover when that return is gone — do not restore `:latest` or an error-log-only patch. TLS expiry is `MM/DD/YY`.
- Extra-space Hermes version is director settings, not the overlay STS pin. Create stamps Hub stable `vX.Y.Z` (or a Template settings override) onto the clone; do not lock instances to `deploy/nprd-apps/statefulset.yaml`. Overlay `gateway` image is clone scaffolding only. Stamp a concrete tag — never run floating `:latest` / `main` / `canary` on extra STS. Harbor operator SHA rolls director only. Overlay apply still does not roll live extra STS; until director injects the resolved tag, `clone_sts` copies the template image once.  Chrome: list subtitle **update available**, download-to-tray icon (not circular refresh), Audit Hermes row, Template settings Hermes select. Load `ui-mock` and wait; after approval, `PUT /api/spaces/{name}/image` `{to:"latest"}` and `POST /api/updates/roll` (409 on `kind===template`), PVC stays. Do not propose a GitOps pin bump as the instance update path. Upgrade inspect is not `provisionPanel`: `upgradePanel` + `patchUpgrade` + `hermesMascot`; `provisionPanel` returns empty unless `isFirstCreate` (never seen ready). Start/restart reuse that card (`_mode === "restart"`, heading Restart, RESTART_STEPS) — do not paint the create bar on You **or Audit extras**. While updating, hide inspect packs, stats, usage, and folds; do not add `class="busy"` to the download icon (pluspin is Create plus only). `phaseDot(phase, obj)` adds `.updating`. List/fleet subtitle uses IMAGE_STEPS or RESTART_STEPS while updating. Progress is the current phase line only (no fill bar, no step bullets). `inspect` / `patchLive` call `applyUpdating` before the `s.updating` ternary — `markUpdating` only sets `updatingAt`. When `.upgrade` is missing, full `renderSpaces`/`renderFleet`/`renderAudit` — do not insert the card after `.actions` if inspect places it before. Hold `applyUpdating` through real restore (cached restart ~2 min, first pull of a new tag ~4 min). Do not cap at 90s while phase is still provisioning. `patchUpgrade` strips leftover `.progress` / `ol.steps:not(.upgrade-steps)` and resumes a paused mascot video. Inspect `data-for` is raw `s.name`, not `esc(s.name)`. Ready: upgrade = tag matches and phase running or stopped after a short floor; restart = phase running (tag already matches, so treating stopped as ready clears the card too soon). Space JSON `last` is live/stopped — there is no Events field. Do not put raw kube event text on the mascot until Role `events` get/list (manual `operator-rbac.yaml`) and a mapped `event` on the space JSON; map Pulling/Created/Started onto IMAGE_STEPS / RESTART_STEPS. Do not copy mock replay clocks, `window.MOCK_TIME_SCALE`, or mock-only bar CSS. Operator HTML stays `include_str!`; bake the mascot poster and mp4 with `include_bytes!` and GET them on the same LAN router as `/`. Do not ServeDir `web/` and do not hotlink generator CDNs. JPEG bytes use a `.jpg` filename even if the mock file was named `.png`. Chrome tests pin `function upgradePanel` / `function patchUpgrade` / `upgrade-mascot` / `hermes-girl-panel.mp4`; operator tests pin non-empty JPEG SOI and mp4 `ftyp`.
- NetworkPolicy must allow Traefik *and* kubelet: nprd Traefik pods are
  `app.kubernetes.io/name: rke2-traefik` in `kube-system` (pod CIDR
  `10.42.0.0/16`, **not** hostNetwork); kubelet probes come from node InternalIP
  (nprd `192.168.14.0/24`), not a Traefik pod — Traefik-only NP drops readiness.
- Treat gateway `dashboard.trusted_proxies` as Traefik `X-Forwarded-Proto` only.
  Director identity is the session cookie, not last-XFF. A wide pod CIDR without
  `director-ingress` is not an IP ACL.
- Wire extra-space Sign in as Hermes **self-hosted OIDC**, not Traefik
  ForwardAuth and not an outpost in `hermes` — ForwardAuth on `/` intercepts
  Desktop `/api/ws` and public `/api/status` before Hermes’s own gate. Image
  `v1.0.4` already ships `plugins/dashboard_auth/self_hosted`. Public PKCE
  client (no secret in git or in `hermes-gateway-env`); callback is
  `<webapp.public_url>/auth/callback`. OIDC lives in `{name}-config`
  (`dashboard.oauth.self_hosted`), not STS `HERMES_DASHBOARD_OIDC_*`. Keep
  `HERMES_DASHBOARD_SESSION_TOKEN` until Sign in is proven. Restrict the
  Authentik app to **one user** — every IdP account that gets in acts as the
  machine owner. Derive allowed users from `BOLSTER_DEFAULT_OWNER` / space
  owner — do not pin `BOLSTER_OIDC_USERS` on the Deployment. Isolation is
  one Agent per person, each with its own Authentik app (`hermes-<hash>`).
  Authentik issuer is Secret `AUTHENTIK_URL`, not overlay YAML. Product DNS
  (`.hermes.dataknife.net`) stays a product constant; cluster/CIDR/owner stay
  overlay env. When asked if URLs are hardcoded, inventory binary vs GitOps
  first — do not open a PR just to answer. If issuer/users are still overlay
  literals, move them in a follow-up off `origin/main` after the pin PR merges.
  Overlay tests that `!contains("BOLSTER_OIDC_USERS")` fail if a comment uses
  that name — keep it out of YAML comments too. Same for `operator-rbac.yaml`:
  `!contains("nodes/proxy")` and `!contains("kind: ClusterRole")` fail if a
  comment uses those needles — write "kubelet node stats" / "Namespaced Role
  only" instead. Tests use a fake issuer host, not the live IdP.
  Do not log `Ensured` (JSON includes `client_secret`). Do not `unwrap()`
  `AUTHENTIK_TOKEN`. `ensure_space` must not silent-Ok when Authentik is
  unreachable. Skip leftover Slice 0 `application/o/hermes-webapp/` — treating
  any `oauth:` as done leaves extra spaces on apex OIDC forever.
  When writing extra-space config from the Slice 0 clone, strip leftover
  `oauth:` at **every** indent then inject hash OIDC, and drop mapping-indent
  `model:` (Slice 0 SuperGrok) so extra spaces do not inherit that provider.
  Match the exact key at that indent — a prefix match deletes nested
  `dashboard.model` and future keys like `model_name:`. Pin a keep-nested test.
  Assert `provider: xai-oauth` gone plus mapping-indent `model:` count, not a
  global `!contains("xai-oauth")` (the string can survive elsewhere). A pin
  that only changes `create_space` does not rewrite live `{name}-config` —
  existing spaces keep birth yaml until recreate or a dedicated remount. Do not
  rewrite live extra-space ConfigMaps as part of an isolation hop. Occupancy-adopted hash oauth (`application/o/hermes-` except `hermes-webapp`)
  is already pinned. Skip the STS restart only when that yaml is **current**
  (hash OIDC **and** `offline_access`). Matching `client_id` must upsert scopes,
  not no-op. Three-scope yaml is not current — remount once so authorize requests
  `offline_access` and `ensure_space` can PATCH the missing mapping. After
  four-scope yaml, occupancy skip still skips `ensure_space`, so Authentik
  application/provider **name** (and later mapping drift) still does not PATCH on
  operator roll — director HTML `displayName` can be **Hermes <hash>** while
  Authentik still shows the bare k8s name or `{hash} Hermes`. Prove GET
  `/api/v3/core/applications/hermes-<hash>/` and the provider `name` (Secret
  `bolster-authentik` keys `AUTHENTIK_TOKEN`/`AUTHENTIK_URL`; never print them).
  Next product fix is still call `ensure_space` when yaml is already pinned and
  skip only the STS restart. Inject tests must fail if `inject_self_hosted_oauth` is a no-op
  (hash issuer/`client_id: hermes-<hash>-webapp`, not `hermes-webapp`, not apex,
  not friday; inject twice stays one `oauth:`; missing `api_server:` must not
  append).  Insert as last child of `dashboard:` (Hermes reads `dashboard.oauth`, not
  `api_server`). Match that mapping's indent (decoded YAML is 0-space; overlay
  `|` is 4-space). Hardcoding `    api_server:` skips pin after Authentik
  already created the app. A review that calls dashboard nesting the wrong
  parent is leftover — do not move oauth under `api_server`. ConfigMap is
  mounted `subPath: config.yaml`; kubelet will not remount on CM patch. Pin
  must bump `kubectl.kubernetes.io/restartedAt` when oauth is written —
  `bolster.dataknife.ai/oidc` alone is a no-op restart if it was set on a
  failed inject, and an early-return once the CM already has hash self-hosted
  also skips the roll. Skip the STS restart only when inject output lacks
  `oauth:` plus `provider: self-hosted` plus this space's `client_id:` — not
  `provider:` alone. `/api/status` `auth_providers: [session-token]` after
  oauth is in the CM means the pod is still on the old file; rollout the STS.
  Do not mint a new Authentik token or widen Role for that case. Desktop
  Token-gated / “no browser sign-in flow” is that status. If status already
  lists `self-hosted` and Desktop still shows Token-gated, drop the half-added
  connection and add again — Desktop caches the probe. CLI `authentik-ensure` is optional one-shot, not the live path. Do not create Authentik apps via bootstrap token or `kubectl exec` authentik-
  postgres. Do not file `service-account-*-password` as `AUTHENTIK_TOKEN` — that
  is an app password; mint Intent **API Token**, Expiring off. `GET …/flows/…`
  403 after Secret apply is missing ensure permissions on the service account,
  not a new token (401 is the bad-token case). Least privilege: custom Authentik
  Role + Group `bolster-operator` (Superuser off) — applications/oauth2
  providers view+add+change+delete, policy bindings view+add, flows/users/scope
  mappings/certs/groups view only (`Can view Group`). Missing that perm 403s
  `GET /core/groups/?name=` so `ensure_director` never creates `bolster-webapp`
  and Sign in is Authentik "client identifier is missing or invalid" — do not
  add the SA to `dataknife` or authentik Admins to paper over it. Space delete needs the two delete perms or logs 403.
  Do not add the token user to **authentik Admins**
  or `dataknife`. Authentik **must** list `authorization_code` in provider
  `grant_types` — ensure always sets that (empty list is Authentik's create
  default and yields Sign in `invalid_request` / "malformed request"). GET
  `/api/v3/providers/oauth2/` returns `client_secret` even for public clients —
  never print it. Recipe: `references/gitops-nprd.md` (Authentik).
- Parse Friday `config.yaml` as the ConfigMap **literal** (`yaml.safe_load` of
  `data['config.yaml']`) before treating indent findings as real — top-level
  keys (`webapp`, `model`, `browser`, `terminal`) are 4-space siblings; nested
  keys are 6-space. Comparing `browser:` to `provider:` looks like a nest bug
  and is not.
- Download GitHub release assets with authenticated `gh api` / `gh release` —
  anonymous `urllib` to `api.github.com` 403s under shared runner rate limits.
- Copy Inferge/Sayagaki nprd Ingress (Traefik + wildcard TLS), not Coder prd
  nginx — nprd has no nginx IngressClass. Do not copy the Hermeum HelmChart.
- Do not apply the Fleet GitRepo until the overlay is on `main` and the env
  secret exists — GitRepo tracks `main`; an unmerged branch never deploys.
- Worktree gitops-dev from `origin/main` — the clone is often on an Inferge
  branch with a dirty `.cursor/rules` file that blocks checkout.
- Never print session tokens or model keys — document `kubectl create secret`
  with placeholders only.
- Do not mount a SimpleFIN Access URL or household `finance.db` onto a Bolster
  STS/PVC — that feed is household LAN (`household-bank-feed`), not Slice 0.
  Traefik ForwardAuth is the wrong gate for MCP the same way it is for `/api/ws`:
  agents send a bearer header.

## Verification

- No Hermeum operator / `HermesAgent` in GitOps or Bolster reconcile.
- Gateway objects live in Bolster `deploy/` first; gitops-dev is a copy.
- Cursor (or other ACP) is a class/plugin/secret, not a Coder template.
