---
name: dataknife-kubectl-sso
description: "SSO extra-space kubectl via Authentik Rancher SAML."
version: 0.1.0
author: Lee Chapman, Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [dataknife, kubectl, rancher, authentik, extra-space]
    related_skills: [dataknife-agent-fleet, dataknife-gitlab]
---

# Extra-space kubectl SSO

Give extra-space Hermes `kubectl` that logs in through Authentik,
same path as the workstation: Rancher CLI exec plugin → SAML → cached token.
Do **not** copy the laptop kubeconfig, RKE2 admin certs, or `~/.rancher/cli2.json`.
Cluster architecture: `rancher-deploy/docs/CLUSTER_ACCESS_AND_SSO.md`.
Helper: `scripts/install_extra_space_kubectl.py`.

## When to Use

- Extra-space / Remote Hermes needs `kubectl` (`--context nprd-apps` …)
- First-time kubectl on a space, expired cache, or `rancher: executable file not found`
- User asks to auth the remote through Authentik

Don't use for: daily kubectl **on the workstation** (already SSO); GitLab Harbor /
kubectl deploy (`dataknife-gitlab`); copying RKE2 `*-rke2.yaml`; Hermes dashboard
OIDC (`dataknife-agent-fleet`). Unattended CI must not use this personal cache.

## Prerequisites

- Workstation already SSO'd: `kubectl --context nprd-apps get ns` works.
- Extra space is the Desktop **primary** Remote (5-hex STS in `hermes`, container `hermes`).
- Binaries land in `/opt/data/bin` (STS PATH keeps `/opt/hermes/bin` first).
- Files: `/opt/data/.kube/config`, cache `/opt/data/.rancher/cli2.json` (created by login).

## Procedure

1. **Name the space.** Desktop `primary` is often `{hash}-hermes-dataknife-net`.
   STS/pod is the 5-hex (`a25af-0`). Helper parses that. Done when
   `kubectl --context nprd-apps -n hermes get pod {hash}-0` is Running.
2. **Install, no secrets.** From the workstation:
   `terminal` `python3 <this-skill>/scripts/install_extra_space_kubectl.py`
   Copies `rancher` into `/opt/data/bin` if missing; writes SSO-only kubeconfig
   (Rancher proxy URLs + `rancher token --auth-provider=keyCloakProvider`).
   Looks up `--user=` from the workstation kubeconfig. Does not copy tokens,
   kind contexts, `*-local`, or `*-rke2.yaml`. Done when the script prints
   `rancher_ok=` and `kubeconfig_bytes=` (no token values).
3. **Login URL.** `kubectl --context nprd-apps -n hermes exec {pod} -c hermes --`
   `sh -c 'HOME=/opt/data kubectl --context nprd-apps get ns'` with timeout ~20s.
   Capture `Login to Rancher Server at https://rancher.dataknife.net/dashboard/auth/login?cli=true&requestId=…`.
   Show that URL to the user; do not hang a 10-minute poll in the chat turn.
   Done when the user has the URL.
4. **Prove.** After they finish Authentik, same `kubectl get ns` on the pod must
   list namespaces (print names only). `kubectl config view --raw` / `rancher token`
   / `cli2.json` stay unread.

Default context on the space is `nprd-apps`. Other SSO contexts: `prd-apps`,
`poc-apps`, `local`. One Authentik login covers all (cache is not cluster-scoped,
≤ 90 days).

## Pitfalls

- First `rancher token` prints a long `publicKey=` login URL. Transcripts often
  ellipsis JWT-shaped query params — write the URL to a file and `xdg-open` it.
  Keep one poller (`nohup rancher token … > /opt/data/.rancher/login.out`); do not
  `pkill -f "rancher token"` in the same shell that starts it (it kills itself).
- Do not `kubectl cp` the laptop `~/.kube/config` — it can carry kind client certs
  and RKE2-adjacent files. Generate exec-only YAML.
- Do not copy `~/.rancher/cli2.json` from the laptop. That skips Authentik on the
  space and shares a personal token cache.
- Do not copy `~/.kube/*-rke2.yaml` onto the PVC. Those are cluster-admin break-glass.
- Do not add `-local` contexts on the space (`localProvider` needs a TTY; extra-space
  exec is not that). SSO only.
- `rancher` must be named `rancher` on `PATH` (`/opt/data/bin/rancher`). Kubeconfig
  `command: rancher` will not find `rancher-cli`.
- Write files as uid 10000 (`kubectl exec -i … cat >file`). `kubectl cp` often
  lands uid 0 mode 600; NFS cannot `chown`; Hermes cannot read it.
- Do not `kubectl exec hermes chat` (PVC uid 0 vs runAsUser 10000, `unsafe_control_path`).
- Do not print tokens, `cli2.json`, `AUTHENTIK_TOKEN`, or `client_secret`.
- Expired cache: `rancher token delete all` on the space, then step 3 again.
  Scripts that call kubectl after expiry hang on the login URL — fail closed, show URL.
- GitLab `deploy-gateway` uses CI kubeconfig, not this cache.

## Verification

- Extra space: `command -v rancher` → `/opt/data/bin/rancher`; kubeconfig users are
  `exec` / `keyCloakProvider` only (no `token:` / client-certificate-data).
- `HOME=/opt/data kubectl --context nprd-apps get ns` succeeds after Authentik.
- No RKE2 admin kubeconfig and no laptop `cli2.json` on `/opt/data`.
