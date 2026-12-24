# Live OpenRouter model pins

## When to Use

User asks which models DataKnife uses with OpenRouter, or which LLM a live
service is calling.

When the user asks which models DataKnife uses with OpenRouter, read **live**
cluster env/config. Git `DEFAULT_*`, README tables, and gitops **base**
ConfigMaps are boot/docs only — report them as defaults when they differ, never
as what is running.

This Desktop session is not OpenRouter unless `~/.hermes/auth.json`
`active_provider` says so (Slice 0 Friday is SuperGrok **xai-oauth** on the PVC).

Do not print keys, tokens, or `auth.json`. Select env names matching
`MODEL|BASE_URL|OPENROUTER|OPENAI_BASE` and skip `key|token|secret|password`.

## Where to look

| Service | Context / ns | Live source |
|---|---|---|
| Sayagaki | `nprd-apps` / `sayagaki` | Deploy env `SAYAGAKI_SCOUT_A`, `SAYAGAKI_SCOUT_B`, `SAYAGAKI_ADJUDICATOR`, `OPENAI_BASE_URL`. Overlay `$SAYAGAKI_STATE_DIR/config.json` (`scout_a` / `scout_b` / `adjudicator`) **wins** without a restart. |
| Inferge | `nprd-apps` / `inferge` | ConfigMap `inferge-config`: `INFERGE_TRIAGE_MODEL`, `INFERGE_TRIAGE_ESCALATE_MODEL`, `INFERGE_ACT_MODEL`, `OPENAI_BASE_URL`. The gitops **base** map can still name OpenAI ids; the nprd overlay is OpenRouter. |
| Freya | `prd-apps` / `freya` | Deploy `freya-api` `FREYA_CHAT_MODEL`, `FREYA_IMAGE_MODEL`, `FREYA_ROUTER_MODEL`, optional video env, `OPENROUTER_BASE_URL`. Studio pickers can use any catalog id the user pins. |
| Pulseblade | `prd-apps` / `pulseblade` | ConfigMap `pulseblade-hub` `pulseblade.toml` `[[pilot.tiers]]`. Git `deploy/k8s/prod/hub.yaml` is not live — replace only the tiers block so extra `allowed_hosts` and nodes stay. Node CMs `pulseblade` / `pulseblade-prod` have no models. Restart the hub; prove the mounted file in `pilot`. |
| Hermes gateway | `nprd-apps` / `hermes` | No OpenRouter model env on the STS. Do not infer OpenRouter from a local chat. |
| High Command | `prd-apps` / `high-command` | Ready API color (`Service` selector `version:`). Env `HIGH_COMMAND_MODEL`, `HIGH_COMMAND_FALLBACK_MODEL`, `OPENAI_BASE_URL`. `/api/config` is `llmEnabled` + `model` (not `claudeEnabled`). Poller is collector — skip. Git `k8s/` is examples. |

## Freya Auto (docs, not env)

When an env value is `auto`:

- Agent/chat → `openrouter/auto`
- Router → `meta-llama/llama-3.1-8b-instruct`
- Video unset → `bytedance/seedance-2.5-flash` (docs default; confirm env before treating it as a pin)

Image is usually an explicit Flux id on the Deployment, not Auto.

## Commands

```bash
kubectl --context nprd-apps -n sayagaki get deploy sayagaki -o json \
  | python3 -c 'import json,sys,re; d=json.load(sys.stdin)
for e in d["spec"]["template"]["spec"]["containers"][0].get("env") or []:
  n=e["name"]
  if re.search(r"MODEL|SCOUT|ADJUDICATOR|BASE_URL", n, re.I) and not re.search(r"key|token|secret", n, re.I):
    print(n, e.get("value","<fromRef>"))'

kubectl --context nprd-apps -n sayagaki exec deploy/sayagaki -- \
  python3 -c 'import json; d=json.load(open("/data/config.json")); print({k:d.get(k) for k in ("scout_a","scout_b","adjudicator") if k in d})'
```

Same filter on Inferge ConfigMap data and Freya/Pulseblade objects. Do not
`cat` `tokens.json` or Secret data.
