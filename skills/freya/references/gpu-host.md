# External GPU host worker

Use when the live worker is Docker on the GPU machine (`placement: external`), not an in-cluster Deployment.

## Who can roll the image

| Actor | What it does |
|-------|----------------|
| GitLab `deploy` | Patches `FreyaDiffusionWorker.spec.image` only |
| Operator | `incluster`: rolls the Deployment. `external`: sets `status.endpoint` = `spec.externalEndpoint` |
| Studio | Cannot restart an external URL |
| GPU host | Must pull/recreate `freya-local-worker` |

Do not add a sidecar on api/web pods, remote into the host from the cluster, or Watchtower/` :latest`. Follow the CR `repository:tag`.

## Preferred companion: systemd `--user`

Install from **`setup-local-worker.sh`** after the container starts (default). `--no-watch` skips. Standalone reinstall: `install-worker-updater.sh --from-cr <name>`.

- Product unit name `freya-worker-updater` (user session). Enable linger so it survives logout. Do not `After=docker.service` on a **user** unit (that target is system-scope).
- Poll `kubectl get freyadiffusionworkers` (get-only RBAC). Compare desired `spec.image.repository:tag` to running `Config.Image`. Recreate only when they differ via `update-local-worker.sh`.
- Fail closed if repository or tag is missing — do not invent Harbor `...:0.1.0` and roll onto it.
- Token from the host env file written by setup. Do not dump that file or container environment. When the env file is missing, copy keys from the running container with a script that writes the file and prints only key names.
- `--no-start` skips the inline `docker run`, not the unit. `--no-watch` skips the unit. Fail-open if `kubectl`/`systemctl` is missing so Docker setup still succeeds. Fail-closed if any companion script is missing after copy/https fetch — skip the whole watcher rather than a mixed script dir.
- A docker.sock companion is root-equivalent; use it only if the user refuses systemd.

Piped Worker-tab setup has no git checkout: copy sibling scripts from the script directory when they exist, else fetch from **https** `--api-url` `/scripts/` (`curl --proto '=https' --tlsv1.2`) into the host Freya config `scripts/` directory (stage in a temp dir, then move). Refuse plain http. Do not re-exec `$0` on GPU fallback — that path is not the script when setup is piped from Studio. One `start_worker` function must build the full `docker run` argv (mounts, token, optional `FREYA_API_URL`) and remove the existing container name before each attempt; a second hand-built ARGS list drops flags and a failed GPU start leaves the name occupied. Pass `--name` from setup through `install-worker-updater.sh` into `ExecStart` of `watch-local-worker.sh` — the unit does not source the env file, so a custom container name is otherwise lost. After rewriting the unit file, `systemctl --user enable` then `restart` (not `enable --now`): `--now` is a no-op when the unit is already active, so a re-run with new `--from-cr`/`--namespace`/`--name` would keep the old ExecStart.

Keep `setup-local-worker.sh` (and companions: `install-worker-updater.sh`, `watch-local-worker.sh`, `update-local-worker.sh`, `worker_image.py`) in **freya-worker** and recopy them into **freya-web** `public/scripts/` after every worker setup commit in the same branch name (merge worker first). A first copy before post-review patches ships the old script on Studio.

Host install without waiting for Studio Harbor: `git show origin/main:scripts/<name>` into `${XDG_CONFIG_HOME:-$HOME/.config}/freya/scripts`, then `install-worker-updater.sh --from-cr --namespace --name`. Point ExecStart at that copy, not a scratch worktree. `update-local-worker.sh` only remounts SwarmUI checkpoints when `FREYA_SWARMUI_CHECKPOINTS` or `$ROOT/swarmui/models/Stable-Diffusion` exists — a config-dir `ROOT` has no swarmui tree, so set the env from the live container mounts before the first poll. The loop rolls on the first iteration whenever `Config.Image` ≠ CR `repository:tag` (a git-sha tag can roll onto an older SemVer CR tag). Confirm kubectl `current-context` is the cluster that owns the CR before enable.

## Harbor vs host

Engine image changes are not live until Harbor `library/freya-diffusion-worker` publishes **and** the host container is recreated. GitHub Push-to-GitLab success is not that. A watcher that has not been installed yet leaves the old tag running even after the CR updates.

Keep engine pins compatible with Harbor `pip`: `diffusers==0.40.0` requires `safetensors>=0.8.0`. A `ResolutionImpossible` publish job is that conflict.
