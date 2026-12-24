# DataKnife org portfolio (`dataknife.ai`)

## When to use

Updating `https://dataknife.ai` featured work, in-motion, or the projects catalog — or adding a public product to those surfaces.

Repo `DataKnifeAI/dataknife.ai` (Pages + CNAME `dataknife.ai`). Clone
`dataknife.ai checkout`. Identity stays org branding
(`DataKnifeAI/.github` `docs/ORG_BRANDING.md` + `docs/NAMING.md`). Titanfall
Data Knife is an org wink, not product branding. Load `ui-mock` before any
visual change; do not PR or deploy the site until the mock is approved.

## Two surfaces

1. **Featured work** is static HTML in `index.html`. Hand-edit it. Regenerating
   the catalog does not change those blocks.
2. **In motion** (`home.js`) and **Projects** (`projects.html` / `catalog.js`)
   read `projects.json`. Refresh with `python3 scripts/sync_catalog.py` (`gh`
   auth or `GITHUB_TOKEN`). Category, status, and live-URL maps live at the
   **top of that script** — update those maps when a new public product should
   show a status or a public homepage. Pages also regenerates on push and daily;
   committed JSON is the fallback.

Local preview: `python3 -m http.server 8765` from the site clone (bind a free
port if 8765 is taken).

## Honest catalog

- Source of truth is `gh repo list DataKnifeAI`. Omit forks, private, and
  archived. Do not invent workers, metrics, or products.
- Freya featured home is `freya-web` (plus `freya-api` / `freya-worker` /
  `freya-operator` / `freya-mcp`). Do not hero archived `DataKnifeAI/freya`.
- Bolster is the live agent control plane (Hermes spaces on owned k8s). Do not
  leave it as Design if the catalog still says that. Do not describe live
  Agent/AgentClass/AgentFleet CRs.
- Status **Live** only when a **public** URL exists. Otherwise **Active** (or
  omit) and link GitHub.

## Public URLs vs GitHub

Only attach a product URL when the host is public:

- Public: `https://dataknife.ai`, `https://hc.dataknife.ai/`,
  `https://ds.dataknife.ai/`, `https://dataknifeai.github.io/<repo>/`, GitHub
  (and GitLab when the mirror is public).
- Not public: Authentik/homelab `*.dataknife.net` (Hermes, Sayagaki, Nojutsu,
  Dockfire, and similar). Those cards and catalog rows link the GitHub repo
  only — no “Open …” to the gated host.

## Featured layout

Restyle the existing IA (hero, north star, featured, four layers, in motion,
principles, projects catalog). Do not replace it with a generic SaaS landing.
Cinematic README stills are full-width 16:9 `contain` banners, not tall cropped
columns. Feature pairs match height and structure. North star copy stays.
