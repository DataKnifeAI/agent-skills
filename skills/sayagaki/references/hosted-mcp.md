# Hosted MCP for Sayagaki

Stdio MCP wraps the same engine as `POST /v1/review`. There is no separate HTTP MCP endpoint on the review server. Keep `command` as the checkout's `sayagaki mcp`; put hosted routing in the subprocess env.

## Env

| Name | Value |
|------|--------|
| `SAYAGAKI_URL` | HTTPS ingress (`https://sayagaki.dataknife.net`). Not the in-cluster Service URL. |
| `SAYAGAKI_API_TOKEN` | `${SAYAGAKI_API_TOKEN}` via `manage_connections` `env_keys`. Never paste a value into `config.yaml`. |

Hosted path is used only when **both** are set. Either missing → local engine.

## Install / update

`manage_connections` action `install`, `mcp: true`, `name: sayagaki`:

- `command`: `<checkout>/.venv/bin/sayagaki`
- `args`: `["mcp"]`
- `cwd`: the checkout
- `env.SAYAGAKI_URL`: the HTTPS ingress
- `env_keys`: `["SAYAGAKI_API_TOKEN"]`

Then `hermes config set mcp_servers.sayagaki.timeout 300`.

File tools refuse writes to `~/.hermes/config.yaml`. Do not `patch` that file; `hermes config set` and `manage_connections` are the only mutations that land.

Do not copy the token from `gh secret`, `kubectl get secret`, another checkout, sibling `.env`, or `hermes config get mcp_servers.sayagaki` (that command prints the secret into tool output — treat a leak as redacted and do not reuse it).

## Laptop vs GitHub vs cluster

These are three stores. Same env names do not make them the same secret.

| Store | What to set | How |
|-------|-------------|-----|
| Laptop MCP | HTTPS ingress + MCP token | `manage_connections` `env_keys`. Blank / "leave blank to keep" keeps the MCP `.env` only. |
| GitHub org CI | In-cluster URL **variable** + API **secret** | `gh variable set SAYAGAKI_URL --org DataKnifeAI --visibility all --body 'http://sayagaki.sayagaki.svc.cluster.local'`. `gh secret set SAYAGAKI_API_TOKEN --org DataKnifeAI --visibility all` only after the user typed a value for GitHub. |
| Cluster | `sayagaki-api-token` Secret | Operator injects `SAYAGAKI_API_TOKEN` into reviewer pods. Do not scrape it. |

`manage_connections` never writes GitHub org secrets. After the user skips the token card, do not re-prompt and do not scrape the cluster. Wait for a paste or an explicit GitHub-purpose value. If they ask why the org secret is still missing, say the card keep-existing path is MCP-only and ask them to paste for `gh secret set` — one explanation, not another card. Write the org (and repo, if it overrides) secret by piping that typed value into `gh secret set NAME --org DataKnifeAI --visibility all` stdin. Do not read `os.environ["SAYAGAKI_SET_TOKEN"]` — the card is not exported.

Hosted auth is hashed caller tokens (`tokens.json` on the review volume). Cluster Secret `sayagaki-api-token` is bootstrap admin; after the first `review` token exists it cannot `POST /v1/review`. After the review image rolls, mint from `https://sayagaki.dataknife.net/admin` (Use token + bootstrap until an admin password is injected) or `SAYAGAKI_STATE_DIR=/data sayagaki token create --name github-org --channel github` (plaintext once). Put that minted value in GitHub org `SAYAGAKI_API_TOKEN` and a **different** minted value in laptop MCP. Do not copy the cluster bootstrap into either store.

## Probe without leaking the token

Unauthenticated `curl` to `https://sayagaki.dataknife.net` should return 401 JSON `unauthorized`. That proves ingress is up. Do not send the token in chat or in command output you will quote. After an env_keys card, set timeout 300 and prove the token with Bearer status codes only — never `hermes config get mcp_servers.sayagaki`.

`review_local` with `gates_only` always reports `source: local` even when URL and token are set (no hosted hop). Do not treat that JSON as a missing MCP token or re-prompt the card. A review principal is `POST /v1/review` 200 and `GET /v1/tokens` 403 `admin credentials are required`. 401 on review means mint from `/admin`; do not scrape the cluster. Print only the status codes.

If a **non-gates** `review_local` returns hosted `503` / `no available server`, curl `https://sayagaki.dataknife.net/healthz` without a token. Retry the appraisal only after `{"ok": true}`. A Ready pod is not enough while ingress still 503s.

If a **non-gates** `review_local` returns hosted `code` 3 `unauthorized`, the MCP token is not an active **review** principal (bootstrap after the first `review` token exists, or a store that never received a minted review token). Mint from `/admin`; do not scrape the cluster. Do not hammer the identical `review_local` args while MCP is paused after three rejects — wait until repo, base, URL, or token changes. The same args can succeed after that pause without minting a second token.

Provider **402 in-flight credits** (scout or adjudicator) is the same class as a spend cap: stop `again=true`, do not launch a second hosted round in parallel on a sibling checkout, and do not treat coverage-gate findings (`path: sayagaki`) as product defects even when `confirmed: true` if this round's `calls[]` already show that scout/adjudicator `ok: true`. After a credit top-up, retry **sequentially** with `full: true` so the incremental checkpoint is ignored — then still grep the evidence snippet; `full` does not prove HEAD-accurate fingerprints.

A successful model `review_local` JSON has `"source": "hosted"` and a `verdict`. Hosted `code` 4 is a model-round failure, not a missing token — retry once after a short wait; if the retry is 402/incomplete, stop. On a non-gates call, `"source": "local"` means URL or token never reached the MCP subprocess (filtered env is the usual cause — Hermes does not inherit shell secrets unless listed in `env`).

## review_diff payload

`diff` is the unified-diff **text** inlined in the MCP argument. Do not pass `file://…` or a filesystem path — the hosted tool does not open local files and stamps a coverage miss. Exclude large binaries from the text; they remain on HEAD for GitHub. Always send `repository: owner/name` so spend binds to the product, not the sayagaki checkout.
