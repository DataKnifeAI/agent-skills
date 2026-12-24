#!/usr/bin/env python3
"""Install Rancher CLI + SSO-only kubeconfig on extra-space Hermes.

Does not copy laptop kubeconfig, RKE2 certs, or ~/.rancher/cli2.json.
Prints sizes/uids/context names only — never tokens.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

CTX = ["kubectl", "--context", "nprd-apps", "-n", "hermes"]
KUBE_NS = "hermes"
CONTAINER = "hermes"
RANCHER_HOST = "rancher.dataknife.net"
AUTH_PROVIDER = "keyCloakProvider"
SKIP_SUFFIXES = ("-local",)


def run(cmd, **kw):
    try:
        return subprocess.run(cmd, check=True, text=True, capture_output=True, **kw)
    except subprocess.CalledProcessError as e:
        err = (e.stderr or "")[-400:]
        print("cmd_fail", e.returncode, err, file=sys.stderr)
        raise


def _five_hex(s: str) -> str | None:
    s = (s or "").strip().lower()
    if len(s) == 5 and all(c in "0123456789abcdef" for c in s):
        return s
    if s.startswith("https://") and ".hermes.dataknife.net" in s:
        host = s.split("//", 1)[1].split("/", 1)[0]
        label = host.split(".", 1)[0]
        if len(label) == 5 and all(c in "0123456789abcdef" for c in label):
            return label
    if s.endswith("-hermes-dataknife-net") and len(s) > 21:
        return _five_hex(s[:5])
    return None


def primary_space() -> str:
    env = os.environ.get("EXTRA_SPACE", "").strip()
    if env:
        hx = _five_hex(env) or env
        return hx
    p = Path.home() / ".hermes/gateway-connections.json"
    data = json.loads(p.read_text())
    hx = _five_hex(str(data.get("primary") or ""))
    if hx:
        return hx
    for c in data.get("connections") or []:
        if not isinstance(c, dict):
            continue
        if str(c.get("id")) != str(data.get("primary")):
            continue
        hx = _five_hex(str(c.get("url") or "")) or _five_hex(str(c.get("id") or ""))
        if hx:
            return hx
    raise SystemExit("no 5-hex extra space in gateway-connections.json")


def rancher_user_and_clusters(kubeconfig: dict):
    user_id = None
    for u in kubeconfig.get("users") or []:
        args = ((u.get("user") or {}).get("exec") or {}).get("args") or []
        if "--user" in " ".join(args):
            pass
        for i, a in enumerate(args):
            if a.startswith("--user="):
                user_id = a.split("=", 1)[1]
                break
            if a == "--user" and i + 1 < len(args):
                user_id = args[i + 1]
                break
        if user_id:
            break
    if not user_id:
        raise SystemExit("no rancher --user= in workstation kubeconfig")

    clusters = []
    for c in kubeconfig.get("clusters") or []:
        name = c.get("name") or ""
        server = ((c.get("cluster") or {}).get("server") or "")
        if name.endswith(SKIP_SUFFIXES):
            continue
        prefix = f"https://{RANCHER_HOST}/k8s/clusters/"
        if not server.startswith(prefix):
            continue
        cid = server[len(prefix) :].split("/")[0]
        if not cid:
            continue
        ns = None
        for ctx in kubeconfig.get("contexts") or []:
            inner = ctx.get("context") or {}
            if inner.get("cluster") == name and (ctx.get("name") or "") == name:
                ns = inner.get("namespace")
                break
        clusters.append((name, cid, ns))
    if not clusters:
        raise SystemExit("no rancher proxy clusters in workstation kubeconfig")
    return user_id, clusters


def render_kubeconfig(user_id: str, clusters: list) -> str:
    clusters_yaml = []
    contexts_yaml = []
    users_yaml = []
    seen_users = set()
    for name, cid, ns in clusters:
        clusters_yaml.append(
            f"""- name: {name}
  cluster:
    server: https://{RANCHER_HOST}/k8s/clusters/{cid}"""
        )
        ns_line = f"\n    namespace: {ns}" if ns else ""
        contexts_yaml.append(
            f"""- name: {name}
  context:
    cluster: {name}
    user: {name}{ns_line}"""
        )
        if name in seen_users:
            continue
        seen_users.add(name)
        users_yaml.append(
            f"""- name: {name}
  user:
    exec:
      apiVersion: client.authentication.k8s.io/v1beta1
      command: rancher
      args:
        - token
        - --server={RANCHER_HOST}
        - --user={user_id}
        - --auth-provider={AUTH_PROVIDER}
      interactiveMode: IfAvailable
      provideClusterInfo: false"""
        )
    current = "nprd-apps" if any(n == "nprd-apps" for n, _, _ in clusters) else clusters[0][0]
    return (
        "apiVersion: v1\nkind: Config\n"
        + f"current-context: {current}\n"
        + "clusters:\n"
        + "\n".join(clusters_yaml)
        + "\ncontexts:\n"
        + "\n".join(contexts_yaml)
        + "\nusers:\n"
        + "\n".join(users_yaml)
        + "\n"
    )


def exec_sh(pod: str, script: str) -> str:
    r = run(CTX + ["exec", pod, "-c", CONTAINER, "--", "sh", "-c", script])
    return r.stdout


def exec_stdin(pod: str, dest: str, data: bytes, mode: str = "600"):
    script = f"cat > {dest} && chmod {mode} {dest} && stat -c 'uid=%u gid=%g mode=%a bytes=%s' {dest}"
    r = subprocess.run(
        CTX + ["exec", "-i", pod, "-c", CONTAINER, "--", "sh", "-c", script],
        input=data,
        check=True,
        capture_output=True,
    )
    return r.stdout.decode().strip()


def main():
    space = primary_space()
    pod = f"{space}-0"
    print(f"space={space} pod={pod}")

    phase = exec_sh(pod, "echo HOME=$HOME; id -u; command -v kubectl || true; command -v rancher || true")
    print("remote", " ".join(phase.split()))

    kube_path = Path(os.environ.get("KUBECONFIG") or (Path.home() / ".kube/config"))
    local = yaml.safe_load(kube_path.read_text())
    user_id, clusters = rancher_user_and_clusters(local)
    print("rancher_user", user_id)
    print("contexts", " ".join(n for n, _, _ in clusters))

    remote_rancher = exec_sh(pod, "command -v rancher || true").strip()
    if not remote_rancher:
        src = shutil.which("rancher") or str(Path.home() / ".local/bin/rancher")
        src_p = Path(src)
        if not src_p.is_file():
            raise SystemExit("rancher CLI missing on workstation (~/.local/bin/rancher)")
        print(f"copy_rancher src_bytes={src_p.stat().st_size}")
        exec_sh(pod, "mkdir -p /opt/data/bin")
        statline = exec_stdin(pod, "/opt/data/bin/rancher", src_p.read_bytes(), mode="755")
        print("rancher", statline)
    else:
        print(f"rancher_ok={remote_rancher}")

    exec_sh(pod, "mkdir -p /opt/data/.kube && chmod 700 /opt/data/.kube")
    body = render_kubeconfig(user_id, clusters)
    if "token:" in body or "client-certificate" in body or "client-key" in body:
        raise SystemExit("generated kubeconfig grew a credential field")
    statline = exec_stdin(pod, "/opt/data/.kube/config", body.encode(), mode="600")
    print("kubeconfig", statline)
    print("kubeconfig_bytes", len(body.encode()))

    # sanity: no token keys on remote file (print counts only)
    counts = exec_sh(
        pod,
        "python3 - <<'PY'\n"
        "from pathlib import Path\n"
        "t=Path('/opt/data/.kube/config').read_text()\n"
        "print('has_token_key', 'token:' in t)\n"
        "print('has_cert_data', 'client-certificate-data' in t)\n"
        "print('has_keycloak', 'keyCloakProvider' in t)\n"
        "PY",
    )
    print(counts.strip())


if __name__ == "__main__":
    main()
