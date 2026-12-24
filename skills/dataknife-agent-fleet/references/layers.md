# Layers (DataKnife agent fleet)

```
Desktop / Laptop / Mobile / Inferge
        │  reconnect / claim / chat
        ▼
   Hermes Gateway (always-on Agent)     ← Bolster StatefulSet
        │  ACP / plugins / tools
        ▼
   Backends: Cursor, GitHub, Codex, Claude Code,
             Antigravity, Hermes, xAI, vLLM, Nous
        ▲
        │  class / sandbox / task
   Bolster (runtime + command)     Inferge (board)     Hamon (observe)
```

| Layer | Product | Job |
|-------|---------|-----|
| Client | Hermes Desktop **Settings → Machines**, Webapp, phone | Attach, switch machine |
| Runtime + command | **Bolster** (`bolster.dataknife.ai`) | Gateway pod, class, fleet, task, sandbox, deps |
| Intake | Inferge | Issues → board → claim → `AgentTask` |
| Observe | Hamon | Status only |
| Inference | Billet / cluster vLLM / cloud | Weights, not workers |
| GitOps | GitHub `main` → GitLab `dk-raas/dkai/agents/bolster` → nprd apply | First gateway on nprd |
| Cluster IaC | rancher-deploy | Not the Hermes overlay |

Do **not** use `hermeum/hermes-agent-operator` or `HermesAgent`.

## Retired (agent path)

| Was | Replacement |
|-----|-------------|
| Coder workspace as agent host | Durable Bolster `Agent` (Hermes gateway) |
| `dkai-agent` (`agent worker start`) | `acp.backend` + plugin on the class |
| `dkai-hermes` | `runtime: hermes` StatefulSet |
| Inferge `CODER_TOKEN` berth | Inferge claim → `AgentTask` |
| `HermesAgent` / Hermeum chart | Bolster-owned gateway objects |

## AgentClass sketch

`runtime` is the pod adapter (`hermes` → Bolster StatefulSet of
`nousresearch/hermes-agent`, `custom` → image). CLI ACP is `acp.backend`, not a
third runtime.

```yaml
spec:
  runtime: hermes          # hermes | custom — never cursor/coder
  acp:
    backend: cursor        # none | cursor | github | codex | claude-code | antigravity | hermes
  model:
    provider: cursor-subscription-directsdk   # or vllm / xai / nous / …
  common:
    gateway:
      apiServer: true
      webapp: true         # required for Desktop Remote machine
```

Desktop attach needs the **Webapp** on port **9120** (`webapp.enabled` +
`public_url`), not API port 8642. Test must pass HTTP **and** WebSocket `/api/ws`.
Public bind fails closed without a sign-in provider — Slice 0 uses Secret
`HERMES_DASHBOARD_SESSION_TOKEN` (`hermes-gateway-env`). Overlay recipe:
`gitops-nprd.md`.

Work continues when every client is gone (cron, Inferge tasks, `delegate_task`).

## Director (self-service)

GitOps once: `AgentClass` + `AgentFleet`. Users never add overlay YAML.

| Surface | Who | Actions |
|---------|-----|---------|
| Spaces | signed-in user | Create, inspect, start/stop, delete, request-increase; **Reset Hermes** restores clone-template config |
| Hermes Web (space) | owner | First-time model/subscription setup |
| Audit | admin | Spaces table, Requests, size templates |
| Fleet | admin | Unattended workers (spin/start/stop/delete); size under Settings |

List / request / start-stop / delete / size hit live STS (1-user until director
SSO). No idle-stop; increases only.

**Create Space** binds `preferred_username` immediately. Do not show Claim.
Warm replicas have no owner until Create takes them. Unclaimed OIDC needs
empty `allowedUsers` to be legal. One Authentik app for the director (group-gated); the operator ensures it
(same public-PKCE path as extra-space). Chrome `me="lee"` is a stub until then.
Unsigned director chrome is one full-page gate (**Unleash Hermes**, one Sign in) — not a pagehead Sign in plus an in-pane Authentik card. After SSO, extra-space OIDC binds the Create owner, not the overlay default.
Each space still gets `hermes-<hash>`.

No Catalog pane. No Models pane. No ACP setup on the director. First-time
model/subscription setup is Hermes Web on that space. Inspect is Connect (`details.adv` caret, flush) only, except during start/restart/image update: hide packs, stats, metrics, and folds and show `upgradePanel` (create bouncing bar is first Create Space only). **Reset Hermes** is a
confirm-pack icon next to Start/Stop/Delete — not a labeled button at inspect
bottom-right and not an Advanced fold. Hermes Web owns TTS and every other
config option (personality, approvals, YAML). Do not add a TTS fold, Save TTS,
Save config, or an Advanced fold. Any Bolster rewrite of `{name}-config` (model,
OIDC, image) must keep mapping-indent `tts:` and `voice:`.
Do not stamp per-space TTS keys onto overlay `hermes-gateway-env`. Hermes does
not read yaml `tts.api_key`. Overlay clone template stays Edge. Load `ui-mock`
before shipping inspect chrome.

Clients vs quota: Desktop Machines can hold many remotes (one Primary). Many
clients may hit one space URL. A second **cluster** space for the same user is
`AgentFleet` `maxPerUser`, not a Desktop limitation. Isolation is one owner per
space. This wave proves one user / one space unless quota is raised.
Fleet workers are a different class: unattended Hermes (no Desktop) for Tang RSI
jobs (Inferge / Hamon / Tang). Do not treat that as Freya FACELESS_CONFIG.

Hermes Desktop `hermes://open/<path>` opens in-app routes. There is no
add-machine deep link — pairing is paste `https://hermes.dataknife.net` (no
port). Mobile has no custom scheme. Inspect CTAs: **Hermes Web** and Copy machine URL at the top; no inspect Hermes
Desktop deeplink (Connect still has Get Desktop). Spaces title is **Hermes <hash>**
(space, no dash) with a phase dot (green pulse = running, dead red = stopped) —
not **Hermes Gateway**, not `gateway`, and not `Hermes - <hash>`.
Default model is not a director select; Hermes Web is first-time setup. Reset
Hermes restores clone-template Hermes config on that space only (PVC stays).

Second space URL: nested `<hash>.hermes.dataknife.net` (hash = 5 hex; UniFi
Host A `*.hermes.dataknife.net`). TLS is overlay Certificate DNS-01
`*.hermes.dataknife.net` (SAN, not CN), not `*.dataknife.net`. Apex
`hermes.dataknife.net` is Slice 0 until cutover. Director HTTP is operator-
owned at `bolster.dataknife.net`. Recipe: `gitops-nprd.md` (Ingress, Director).

Chrome: Hermes Webapp IA (left sidebar, Mona Sans / Oswald). Light is Desktop
nous-alt (`#F8FAFF`, accent `#0053FD`). Dark is deeper navy than `#0D2F86`:
canvas `#06102A`, chrome `#040C1F`, card `#0A1A42`, accent `#4a84fe`. Not
dashboard Teal when they asked blue. Org products do not share a DS.

## Household extra space (phone)

Bolster is the always-on gateway (STS + PVC + hash HTTPS). It does **not** cap
Nous, Grok, or Gemini tokens. Inference is Hermes Web on that space: **that owner's**
OAuth-attach or **that owner's** OpenAI-compatible `/v1` key. Isolation is one
owner per space (own STS, PVC, Authentik `hermes-<hash>`).

- Do **not** share Slice 0 / Friday PVC, session token, or SuperGrok grant.
- Mobile: **Connect to a Self-Hosted Server** and paste `https://<hash>.hermes.dataknife.net`.
  No Tailscale if Authentik allows only that user. Fleet workers are unattended
  (no phone). Spoken replies are gateway TTS, not the phone — the app plays
  audio from that hash URL. Overlay `gateway-config` `tts:` / `voice:` clones to
  **new** extra spaces (`strip_cloned_model` drops only mapping-indent `model:`).
  Existing extras keep birth yaml until a dedicated `{name}-config` patch.
  `config.yaml` is a read-only ConfigMap subPath: `hermes config set` in the pod
  does not persist; remount **that** space after a TTS CM save (operator SHA
  rolls do not remount). Director must not wipe `tts:` / `voice:` when rewriting
  that ConfigMap for model, OIDC, or image. Hermes does not read yaml `tts.api_key`;
  it wants `ELEVENLABS_API_KEY` / `XAI_API_KEY` in process env or PVC `.env`, or
  nested `tts.elevenlabs.api_key`. Do not put per-space keys in overlay `envFrom`
  `hermes-gateway-env`. Default all-spaces TTS is Edge (`tts.provider: edge`,
  `voice.auto_tts: true`) — no extra secret. SuperGrok `xai-oauth` is chat, not
  TTS. Skip Nous Tool Gateway TTS unless they want Portal billed on that space.
  Custom / cloned voices (ElevenLabs `voice_id`, xAI Console clone +
  `XAI_API_KEY`, Piper `.onnx`, NeuTTS `ref_audio`) are per-space, not the clone
  template. Do not train on copyrighted film audio. A character-like assistant is
  ElevenLabs Voice Design of an **original** voice (or a clip the owner recorded),
  not a catalog Edge voice. Drive speak with native `tts.provider: elevenlabs`
  + `ELEVENLABS_API_KEY` (scopes Text to Speech + Voices: Read) — not ElevenLabs
  MCP. List voices with Hermes `find_voices` `source: account` (premade + clones
  + Voice Design) or `library` (public, paid); raw `GET https://api.elevenlabs.io/v2/voices`
  (`xi-api-key`); `/v1/voices` is deprecated. `find_voices` does not rewrite
  `tts.elevenlabs.voice_id`.  Load `hermes-agent` `references/configuration.md` (Voice).
- Screen: default `computer_use` is the **pod** (headless; slim Hub `vX.Y.Z` has no
  Xvnc). For the extra-space agent to drive **this** laptop, use Desktop
  **Execution on this computer** so `computer_use(..., device="user")` runs
  cua-driver here — Web dashboard does not offer that. Do not answer with an
  in-pod `-desktop` image unless they want Agent Screen that outlives the laptop:
  director Hub `parse_release_tag` only matches `vX.Y.Z` (suffix `-desktop` is
  none), extras are UID 10000 with no sudo, `terminal.backend: local` (no
  docker.sock), and Small is 4Gi. Load `computer-use` (which machine) and docs
  `/user-guide/features/execution-on-this-computer`. Marketplace Tether pairs extra
  Mac/Windows boxes; it is not this first-party `device=user` path.
- If the goal is to stop a Nous burn: do not pin Portal on that space and do
  not enable Nous Tool Gateway. Pin Gemini Flash (API key + cap) or a Grok
  OAuth that has already completed a test chat on **this** pod. Lock browser /
  terminal / image / delegation. Load `hermes-agent` `references/providers-and-models.md`
  (consumer attach).
- You become SRE for that space (down, OAuth expiry, "why can't I log into the
  bank"). Keep those tools off so the agent cannot freelance logins.

## Ship order

1. Bolster docs if the north star moved
2. Slice 0 on **nprd-apps**: overlay + GitLab CI (or `kubectl apply -k`) + **one** Desktop Remote Test
3. Optional Cursor/xAI plugin on that instance
4. Multi-user only after (2): one `Agent` (STS+PVC) per person, each with its
   own Authentik application when `spec.auth.mode: oidc`. Operator ensure is
   `bolster-operator authentik-ensure`. No extra ports or path prefixes
5. Inferge claim on the gateway; drop Coder client when unused
6. Bolster M1–M4 CRDs; M3 owns the same StatefulSet (delete the hand-rolled copy)
