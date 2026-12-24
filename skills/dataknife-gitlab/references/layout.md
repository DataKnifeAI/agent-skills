# GitLab path layout

Parent: `dk-raas/dkai` (public). GitHub slug equals the last path segment.

| Path | Contents |
| --- | --- |
| `dk-raas/dkai/gitlab-profile` | Group README (root project; do not nest) |
| `dk-raas/dkai/mcp-servers/` | MCP servers (`high-command-mcp`, UniFi, Proxmox, Rancher manager) |
| `dk-raas/dkai/high-command/` | `high-command-api`, `high-command-ui` |
| `dk-raas/dkai/devops/` | gitops-*, rancher-deploy, coder-templates, truenas-csi, sunobe (CI catalog) |
| `dk-raas/dkai/tools/` | Pulseblade, Nojutsu, DockFire, Stoat (chat operator; not Freya) |
| `dk-raas/dkai/freya/` | `freya-web`, `freya-worker`, `freya-api`, `freya-mcp`, `freya-operator` |
| `dk-raas/dkai/game-servers/` | Game dedicated-server operators |
| `dk-raas/dkai/agents/` | Bolster, Inferge, Sayagaki |

Canonical docs live in DataKnifeAI `.github` (`docs/NAMING.md`, `gitlab-profile/README.md`) and mirror to `gitlab-profile`. After a layout change, retouch that table on a docs worktree — do not leave Freya listed under `tools/`.

GitHub `main` `gitlab_mirror_path` / `GITLAB_MIRROR_PATH` must equal the live GitLab `path_with_namespace`. Operators often set `env.GITLAB_MIRROR_PATH` in `mirror-gitlab.yml` rather than the reusable input name.

CI catalog lives in `dk-raas/dkai/devops/sunobe` (mirrored from `DataKnifeAI/sunobe`). Callers include `/gitlab/publish.yml` and `/gitlab/deploy.yml`. GitHub `DataKnifeAI/github-workflows` stays as a frozen second repo until families retarget `uses:` — it is not a rename redirect. Confirm GitLab with `GET projects/90502104` `path_with_namespace`; a GET of a stale GitLab slug can still 200 via redirect.
