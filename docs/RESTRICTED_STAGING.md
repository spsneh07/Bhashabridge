# Restricted synthetic staging

Phase 5G.2C provides application controls only. Keep ingress closed until an operator verifies every platform control below. No public or live release is approved.

## Service configuration

Use one reviewed build and set these server variables independently on both services.

| Setting | Required value |
|---|---|
| BRIDGE_ENV | `staging` |
| BRIDGE_RESTRICTED_DEMO | `1` |
| BRIDGE_GATEWAY_TOKEN | Same secret on both servers, generated from at least 32 random bytes and encoded as hex |
| API_BASE_URL (web only) | Canonical private HTTPS origin without trailing slash, credentials, query or path. HTTP loopback is for local tests only. |
| BRIDGE_RUNTIME_DB_URL (API only) | Existing restricted bridge_app DSN with sslmode=verify-full |
| BRIDGE_DB_CA_FILE (API only) | Absolute mounted trusted CA path |

Unset GEMINI_API_KEY, GOOGLE_API_KEY, BRIDGE_ENABLE_OHMS_LAW, BRIDGE_ENABLE_LIMITING_REACTANT and both NEXT_PUBLIC_BRIDGE_ENABLE_* equivalents at build and runtime. Even nonempty disabled strings conflict. Omit Supabase public configuration and live QA flags. Never use a public mode flag or expose the gateway token, DB access or owner credentials to a browser.

With BRIDGE_ENV=staging both services require literal `1`. Missing mode, `0`, malformed values or conflicting restricted settings stop API import or return web 503. Outside staging, `0` or unset still selects normal mode. Both modes now require a matching gateway secret and a reachable, upgraded API for dynamic web requests. A matching normal pair is ready for normal use only. Verify the staging profile and mode on every replica independently.

The API still requires hosted storage at startup. Follow [Phase 4H.1](PHASE4H1.md) for TLS, role, RLS, grants, migration 001–003 state, purge monitoring and isolated restore evidence. No new migration. Never reapply existing migrations blindly. Demo requests use fixed synthetic fixtures without workspace access.

## Startup and readiness

1. Close ingress and drain old replicas. Start the API first and verify private GET `/health` after storage startup. This checks liveness only. Never mix modes, versions or keys in one pool.
2. Start web with the same secret and mode. Require private web GET `/ready` to return 200 on every replica before routing traffic. Restricted web `/health` also checks the pair. Neither probe proves that staging was selected or that hosting controls are active.
3. For each allowed dynamic request web sends a fresh nonce and HMAC challenge to API GET `/internal/mode`. Only a 204 with the expected HMAC over that nonce and mode passes. Web ignores client evidence, refuses redirects and returns 503 on missing, malformed, stale or mismatched proof or timeout (1.5 s). No success is cached. Static assets can load during API failure. The demo data response must also confirm the same mode over the private connection.
4. On failure remove the pair from traffic. Check versions, private DNS, TLS, keys, mode, storage startup and latency. Restart both services after configuration changes and repeat readiness and denial probes. A normal API remains a normal API when mispaired. Web checks cannot block direct origin traffic.

## Ingress checklist

1. Require reviewer identity or a private network at the edge. Pin the canonical host, enforce HTTPS and replace untrusted forwarded and internal routing headers. Deny direct origin access. Permit only the web service to reach FastAPI over verified TLS, plus private health probes. Deny provider egress.
2. Share `/offline-demo` directly. Allow web GET/HEAD only for that page, `/api/offline-demo`, `/icon.svg` and required `/_next/static/` JS, CSS and fonts. Reserve web `/health` and `/ready` for private probes. Strip incoming X-Bridge-* and framework routing headers at public ingress. Reject other paths, ambiguous encodings, traversal, method overrides and request bodies before forwarding. Disable shared caching of HTML/API and purge old cached pages. Restricted API permits GET only on private `/health`, challenge-authenticated `/internal/mode` and gateway-authenticated `/offline-demo`. Preserve server-generated authentication and proof headers on the private hop only.
3. Suggested initial edge limits pending capacity testing are 30 demo data requests/minute per reviewer and IP, 2 concurrent data requests per reviewer and 16 total, zero request body bytes, 2 KiB request target and 8 KiB headers. Rate-limit assets separately. Reject excess with 429 or 413 as appropriate. Set the data proxy deadline above the combined 1.5 s mode and 8 s upstream budgets and below the 10 s browser budget. Verify timeouts under load.
4. Log route templates, status, duration and aggregate counts only. Disable body, query string, cookie, authentication header, token, DSN and raw exception capture at CDN, proxy, servers and monitoring sinks. Restrict log access and retention. Check redaction with synthetic markers.
5. Before opening ingress, verify both service configurations, blocked direct routes and methods, rejected unauthorized clients, browser assets, all 12 fixtures, no session cookies, no provider traffic and zero workspace/resource writes. Check limits, Cron health, backup recovery and rollback. Record evidence separately. Local tests do not prove platform enforcement.

## Local regression and rollback

Run pytest for test_restricted_demo.py, test_offline_demo.py and test_storage_configuration.py from apps/api. For local browser checks only, use BRIDGE_ENV=test, no DB URL, a temporary matching token, loopback API origin and restricted mode on both servers. Build the web app, then run `python scripts/check_demo_modes.py` from the repository root with API dependencies installed and Node on PATH. This starts temporary loopback services with memory storage. Run Playwright offline-demo.spec.ts and restricted-demo.spec.ts with the same mode and loopback PLAYWRIGHT_BASE_URL. Never point mutation tests at hosted services.

On failure close ingress first, drain both services and restore a previously verified restricted pair. If the previous version lacks these guards, leave ingress closed. Never roll back by switching to normal mode. Preserve schema, original expiries and purge jobs. Recheck both allowlists and clear stale caches before reopening. Follow [Phase 4G](PHASE4G.md) for storage recovery.


## Phase 5G.2D — Independent Acceptance (`d12c36c`)

Independent review accepted **`d12c36c`** (`feat/production-readiness`) for application-level restricted staging controls:

- **Closed locally:** `G1-01`, `G1-03`, and `G1-10` — **4/4** web/API mode matrix, **HMAC / freshness / route isolation** passed, and **25 distinct readiness challenges** verified.
- **Deferred (non-blocking):** `P3` challenge reuse hardening.
- **Gate status:** **Infrastructure preparation — `GO`**; **Ingress — `NO-GO`**. Hosting controls above, coordinated web/API upgrade & rollback requirements, `BUG-004`, educator sign-off, and existing live QA gates remain mandatory before opening ingress or expanding subjects.

## Phase 5G.3B single Azure VM rehearsal

**Ingress remains closed.** Templates under `deploy/` assume a dedicated Linux Docker VM, non-overlapping private IPv4 bridges and no published ports. No Azure resources or Cloudflare settings are created. Deny inbound NSG traffic, restrict administration to the management plane and restrict Docker socket access. Treat host root as trusted. Check the host cannot bypass origin restrictions from another workload.

### Build and pair

Use a clean tracked checkout of one full revision. On a separately approved builder, pin approved Linux base manifest digests (hex only), architecture and package cache snapshot. Node uses package-lock and Python uses the exact runtime versions from the local 3.12 environment. Verify Linux wheels, pip check, dependency provenance and image scans before promotion. The lock has no wheel hashes. A cold builder needs a populated package mirror or network. Bit-identical builds have not been demonstrated.

```sh
export RELEASE=$(git rev-parse HEAD)
docker build --build-arg RELEASE --build-arg PYTHON_DIGEST -t bridge-api:$RELEASE apps/api
docker build --build-arg RELEASE --build-arg NODE_DIGEST -t bridge-web:$RELEASE apps/web
```

Record both final repository manifest digests, base digests, Nginx Alpine with matching njs module, cloudflared digest and immutable config references in a copy of rollback.example. Retain signed current and last accepted manifests separately. Preload matching repository digests on the VM. Verify signatures independently. Export approved manifest values and secret inputs from protected storage. Run `python deploy/check_pair.py` before every start, including rollback. Labels check revision consistency only. Compose pins content and does not enforce label matching itself.

Use secrets.example for variable names only. Never commit populated files or print expanded Compose config. Gateway and DSN are visible to Docker administrators. Mount individual files from /etc/bridge, read-only to their consumer UID. API 10001 reads api.key, api.crt and db.ca, web 1000 and API read api.ca. Proxy 101 reads origin.key and origin.crt. Connector 65532 reads origin.ca, tunnel.json and tunnel.yml. Use distinct private issuers, SAN api and proxy.internal respectively, full chains, monitored expiry and coordinated rotation. Check DSN hostname and port against extra_hosts and firewall. No storage startup against hosted systems during offline tests.

### Network and identity gates

1. Render egress.nft outside Git. Replace the database address and populate only reviewed connector and Access key destinations. Empty sets deny traffic. Validate with `nft -c -f` and load atomically before containers or Docker restarts. Persist boot ordering and refuse startup on missing rules. The inet forward hook precedes normal Docker filter accepts. Check actual interface names, bridge netfilter, IPv6, host input, Docker DNS forwarding and established flows after changes. Apply equivalent upstream restrictions. Restrict resolver forwarding to required names separately. Shared CDN IPs cannot guarantee hostname isolation. Require a destination-aware control where addresses overlap. Test allowed DB TLS and tunnel traffic and blocked alternate ports, host, metadata, provider, external DNS and arbitrary IPs from each namespace with synthetic local endpoints and rule counters before approval.
2. Replace demo.example.invalid consistently in Nginx, tunnel and acceptance script. Create a dedicated human-only Access application with explicit reviewer policy, no bypass, service tokens or alternate ingress. Render tunnel.example.yml with the exact team, tunnel ID and application audience. Validate config and test missing, expired, forged and wrong-audience tokens. Require HTTPS, raw path rejection before normalization, cache bypass and replacement of CF-Connecting-IP and Cf-Access-Jwt-Assertion. Prove client duplicates and Workers cannot change either. Tunnel validates the JWT. Nginx only decodes the validated assertion for stable sub, ignores email and trusts only the loopback hop from the peer-filtering relay. If that trust chain cannot be demonstrated, leave ingress closed.
3. Use `docker compose -f deploy/compose.yaml --profile ingress config --quiet` and validate nginx -t in the pinned image on the isolated network. After separate staging approval and storage preflight, start the default profile with up --wait. Verify API, web and proxy health independently. Monitor connector readiness separately when authorized. Only the ingress profile starts the connector. Health dependencies govern startup only. Close the tunnel on subsequent failure.
4. Nginx client_max_body_size 0 disables checking. The template uses 1 byte as a backstop, rejects nonzero lengths and transfer framing, disables HTTP/2 on the origin hop and discards request bodies and incoming headers. Edge rejection is still required for bodies consumed or reframed upstream. Verify raw chunked, conflicting lengths, HTTP/2 DATA, overrides, header and target boundaries. Parsed header sizes approximate wire bytes. Verify 8 KiB at the edge. Rate zones use a leaky bucket with one excess request, not a rolling window. Exercise same subject across IPs, multiple subjects behind NAT, 2/16 active limits, asset bursts and 429s.
5. The deadline service shares only the proxy network namespace. It checks the fixed connector peer before forwarding encrypted bytes to loopback Nginx. Keep 8444 loopback-only, HTTP/2 disabled and keepalive off. Only the relay and Nginx may occupy this namespace. A 9.7 s monotonic timer starts at relay handling, including TLS, header receipt, upstream connect and stream. It aborts both transports even if bytes continue. An interrupted response can end in EOF instead of an HTTP error. The Nginx read timeout is an idle backstop. The timer excludes prior edge and kernel backlog time. Measure end-to-end under target load before approval. Monitor relay health and recreate it with the proxy. Keep application and connector logs disabled, check rotated proxy logs and every external sink with synthetic markers.
6. After authorization only, inject a short-lived REVIEWER_JWT via secure environment and run `python deploy/accept.py`. It uses verified HTTPS, no redirects, GET/HEAD/OPTIONS only. Check browser navigation and upstream observations separately, including spoofed headers, cookies, direct-origin denial, zero writes and zero provider traffic. Remove the token afterwards.

On failure stop the connector first, drain, restore prior config and paired digests, recheck signatures, pair, private health, TLS, denial probes and fixtures. Keep ingress closed until reaccepted. Never change storage or downgrade guards during rollback.


## Phase 5G.3B.2 — Local Container Rehearsal Status

- **`deploy/identity.js`:** Fixed `njs` `for...of` incompatibility using an indexed loop (all framing, duplicate-header, and JWT semantics preserved).
- **Local Docker Desktop rehearsal:** Verified `nginx.conf` syntax `ok` and **30/30 live container probes passed** across `bridge-api`, `bridge-web`, and `nginx:alpine` (private TLS, egress isolation, direct-origin `403`, JWT rejections, route allowlist, method/override/body/header/URI limits, header stripping, rate limit `429`, mismatched gateway `503`).
- **Linux-host-only (not verified on Windows Docker Desktop):** `deploy/egress.nft` enforcement, live Cloudflare Access/Tunnel (`cloudflared`) JWT signature verification, and hosted PostgreSQL `verify-full` connectivity from the target VM. Keep ingress closed until those checks pass on the target host.


## Phase 5G.3B.4 local replay and signing

Use Python 3.12 with cryptography and a Docker engine supporting multiple networks on docker run. From the repository root run `python deploy/rehearse.py`. It requires the five cached digest references in the script and free edge/front subnets. It creates disposable internal networks, a temporary certificate, synthetic clients and a streaming web fixture. It runs the real relay and Nginx, checks both app labels without starting the apps, prints sanitized evidence and removes its resources on exit. No tunnel or external storage is used. See [local evidence](G3_REHEARSAL.txt). Raw cases 1 through 9 cover zero length, repeated zero, conflicting lengths, transfer plus length, repeated transfer encoding, empty chunked, one byte, duplicate client IP and duplicate assertion.

Before promotion, export all seven values from the protected rollback record. Use an isolated signing machine and an externally managed Ed25519 PEM key accessible only to the signer. Keep both key and artifacts outside Git. On the verifier pin the public key independently of the manifest. Use a trusted checkout and the same exact config bytes on each side.

```sh
python deploy/manifest.py sign "$SIGNER_KEY" "$RELEASE_MANIFEST"
# Transfer the manifest and adjacent .sig through the approved release channel.
python deploy/manifest.py verify "$RELEASE_PUBLIC_KEY" "$RELEASE_MANIFEST"
python deploy/check_pair.py
```

Export RELEASE_PUBLIC_KEY and RELEASE_MANIFEST for check_pair. It requires a valid signature and compares the current environment and six config hashes before inspecting both image revision labels. Repeat on rollback. Never source an unverified manifest. The signed hashes cover the Compose file, relay, Nginx, identity module, firewall and tunnel templates. Separately attest rendered host files and secret version references. Local rehearsal images do not establish base provenance or supply a cloudflared digest. Require approved build provenance, the connector digest and a separately signed release before host use. Run `python deploy/test_manifest.py` for disposable signing, tamper and drift checks.

## Phase 5G.3B.6 — Formal Local Deployment Closeout (`92e685f`)

Independent acceptance recorded at **`92e685f55c96f0454b8a9e4dc34dcee7ac68bf08`** (`feat/production-readiness`):

- **Closed locally:** `G3-02`, `G3-04`, and `G3-05`.
- **Reused verified evidence:** **155/155** probes, **17/17** cancellations, and **1,316** backend passes (see [G3_REHEARSAL.txt](G3_REHEARSAL.txt)).
- **P2 (required before ingress):** Trusted-path readiness verification.
- **P3 (deferred):** Rehearsal readiness barrier.
- **Gate status:** **Private provisioning — `GO`**; **Startup — conditional**; **Ingress — `NO-GO`**.
- **Retained blockers:** Host-only enforcement (`egress.nft`/DNS isolation, Cloudflare Access identity & edge framing, hosted PostgreSQL `verify-full` TLS from target VM, log inspection, load, and paired rollback), approved build provenance/signed release, `BUG-004`, qualified educator sign-off, and live Gemini QA gates.
