# Hosted auth (tokens, sessions, Authentik)

Hashed caller records live at `$SAYAGAKI_STATE_DIR/tokens.json`. Bootstrap `SAYAGAKI_API_TOKEN` is admin and can review only until the first active `review` token exists. Mint with `/admin`, `sayagaki token create`, or `POST /v1/tokens`. Do not copy bootstrap into GitHub or laptop MCP — mint a review token per caller.

## Sessions

`POST /v1/auth/login` and `GET /v1/auth/sso` issue HMAC sessions (`sgs.{b64}.{mac}`), 8h, not `tokens.json` rows. Signing material is bootstrap or admin password; if both are empty, persist `session.key` on the volume so Authentik-only hosts still mint. `Principal.kind` is `session`. `last_used` on hashed tokens rewrites only when the hour prefix changes.

Authenticate the Authorization header before 503-on-empty-bootstrap — minted tokens must review when the env secret is unset. A 503 `SAYAGAKI_API_TOKEN is not configured` is only valid when there is no bootstrap, no admin password, and no stored tokens; otherwise 401. Non-ASCII `Authorization` must return 401, not raise.

## Authentik JWT

`GET /v1/auth/sso` is off until `SAYAGAKI_AUTHENTIK=1`. `SAYAGAKI_AUTHENTIK_GROUP` is required. Verify `X-authentik-jwt` in code:

- HMAC-SHA256 with `SAYAGAKI_AUTHENTIK_JWT_SECRET`, or
- RS256 against `SAYAGAKI_AUTHENTIK_JWKS` (optional `SAYAGAKI_AUTHENTIK_ISSUER`)

If Authentik is on and neither secret nor JWKS is set, SSO is 401. Unsigned or three-part shape-only tokens are 401. Bind `X-authentik-username` to JWT `preferred_username` / `nickname` / `sub`. Prefer JWT `groups`; fall back to `X-authentik-groups` only when the claim is absent.

When a review finding is forged Authentik headers, close it with signature verification in the review engine. Do not leave SSO fail-open as a leftover, and do not tell the user SSO is verified while the handler still checks dotted shape. ForwardAuth attach and NetworkPolicy stay operator work on a separate branch — JWT verify is review-engine.

Browser SSO (`Accept: text/html`) embeds session JSON in a script: after `json.dumps`, replace `<` `>` `&` with `\u003c` `\u003e` `\u0026`. XSS tests must not assert `</script>` is missing from the whole page (the page's own closer matches).

`/` and `/admin` are public HTML. Until operator injects `SAYAGAKI_ADMIN_PASSWORD`, sign-in is **Use token** with the bootstrap bearer. `/admin` is not live on ingress until the image rolled — `gh pr list --state open` and the Deployment image before saying the UI is up. Restyle `/admin` to Dragonwilds Server Manager chrome (Sora, Source Sans 3, bone/ember, hero, trail tabs, paper cards). Tabs are Dashboard / Metrics / Config / Tokens — APIs and overlay rules in `references/admin.md`. Keep Freya's login chooser (SSO button, divider, admin fields, token). Hide the SSO button unless `/v1/status` `methods` includes `authentik`.

## Operator attach (nprd)

Sayagaki runs on nprd-apps; Authentik runs on prd-apps. Do not point ForwardAuth at `http://authentik-server.authentik.svc.cluster.local/…` from nprd — that Service does not exist there. Public `https://auth.dataknife.net/outpost.goauthentik.io/auth/traefik` 404s because the outpost looks up the provider by app Host. Deploy `docs/authentik-outpost.yaml` (proxy outpost + Secret `sayagaki-authentik-outpost`) and ForwardAuth to `http://authentik-outpost.sayagaki.svc.cluster.local:9000/outpost.goauthentik.io/auth/traefik`. Sample YAML is `docs/authentik-forward-auth.yaml` (Middleware + IngressRoute `ingressClassName: traefik` for `/outpost.goauthentik.io` and Path `/v1/auth/sso` with ForwardAuth). nprd Traefik (`--providers.kubernetescrd.ingressClass=traefik`) only watches IngressRoutes with that class — without it, Ingress Prefix `/` wins and unauth SSO is app 401 `"Authentik session missing"` instead of Authentik 302. Do not use Gateway HTTPRoute for the outpost path — those backends are plaintext HTTP. Delete an ExternalName Service before replacing it with ClusterIP; kubectl will not convert the type in place. Do not apply until (1) an Authentik Proxy provider exists for `sayagaki.dataknife.net`, (2) Secret `sayagaki-authentik` holds the provider JWT/cookie key, (3) the nprd outpost token Secret exists, and (4) the operator has injected `spec.authentik` (`enabled`, `group`, `jwtSecretRef`) plus optional `spec.adminCredentialsSecretRef` (`username` / `admin-password`, Freya keys). Enabling `SAYAGAKI_AUTHENTIK=1` without a JWT secret/JWKS makes the SSO button appear and then 401.

## Enable Authentik (API + secrets)

Clone Freya's Proxy shape (`forward_single`, same authorization / invalidation / unauthenticated flows, `external_host` `https://sayagaki.dataknife.net`). Create an Application slug `sayagaki` and bind group `dataknife`. Attach the provider to a **dedicated nprd proxy Outpost**, not only the Embedded outpost on prd (prd `authentik-server` cannot serve nprd Traefik).

Authentik bootstrap Bearer may GET providers; outpost create/patch is 403. Use a superuser session. CSRF needs `Referer` and `Origin` `https://auth.dataknife.net/` — without both, POSTs 403 `CSRF Failed: Referer checking failed`.

JWT secret is OAuth2 `client_secret` from `GET /api/v3/providers/oauth2/{pk}/` into Secret `sayagaki-authentik` key `jwt`. Do not read it from the Proxy object (`has_client_secret` is False there). JWKS can be empty when `signing_key` is None — HS256 of that secret is the CR path. Outpost token/host go in `sayagaki-authentik-outpost`. Use `ghcr.io/goauthentik/proxy` at the same tag as `authentik-server`. Do not print any of those values.

Prove routing with unauth `GET /v1/auth/sso` → 302 to `/application/o/authorize/` (`x-powered-by: authentik`). Authentik 404 HTML on `/outpost.goauthentik.io` means ForwardAuth still points at the public IdP Host. First login hits `default-provider-authorization-explicit-consent` — expected, not a missing Flow UUID. After consent, 401 `"Authentik jwt is not verified"` is review-engine HMAC vs RS256, not operator routing.

## Fixtures

Keep `AuthConfig` construction positional (`AuthConfig("root-token", "admin", "admin-secret", tmp_path, True, "sayagaki-admin", jwt_hmac)`). Keyword `bootstrap_token=` / `admin_password=` matches the assigned-secret gate. Grep `_handler(` before requiring `AuthConfig` — MCP and server tests still pass the bootstrap as a string. Signed SSO tests use `tests/sso_jwt.py`; the forge test keeps an unsigned three-part token. `GET /v1/tokens` returns a JSON array of records, not `{"tokens": [...]}`.
