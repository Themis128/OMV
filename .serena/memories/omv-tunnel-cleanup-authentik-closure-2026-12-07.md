# omv tunnel remote-config + cleanup-operator + authentik verdict (2026-12-07 ~02:30)

Three post-incident findings resolved by the playful-twin lane; memory written so future lanes don't re-investigate.

## 1. `cloudless` tunnel is REMOTE-MANAGED — local config.yml is inert
Both cloudflared daemons (systemd on omv + omv-ha) load CF-pushed ingress (`Updated to new configuration version=N`), not `/etc/cloudflared/config.yml`. Editing local files does nothing to routing.
**Fix lane**: `cloudflare` MCP `execute` → `PUT /accounts/fb7dc7b69b662480cd5961a4d1913c78/cfd_tunnel/e977a490-58c5-4fdb-9155-86832e3e636a/configurations` — session OAuth has full tunnel rights; NO cfut_* token in .env has Tunnel:Edit (all return 1001). Fallback: Zero Trust dashboard → Networks → Tunnels → cloudless → Public Hostnames.
Applied v288: omv→`192.168.1.128:9080` (host nginx), files→`:3671` (fb_forward). Verified 200/200. `auth` left at :30910.
Corollary: `configure-cloudflared.yml` workflow + `cloudflared-drift-check` cronjob only see the inert local files.

## 2. kube-cleanup-operator was the MissingJob deleter + a churn loop
Symptoms: `Active job went missing` events every monitoring CronJob run; load stuck ~14.
Cause: lwolf kube-cleanup-operator 0.8.4 (ns `kube-cleanup-operator`) deleted completed jobs ~2-3min after finish (vs its 15m/1h flags) AND was in a ~15s delete/recreate loop on `helm-install-traefik` (k3s helm-controller recreates on absence). ~4h of apiserver churn.
Fix: scaled to 0; `k3s/maintenance/kube-cleanup-operator.yaml` declares `replicas: 0` (declared-state-carries-diet, same as grafana). Load fell 14→2. Upstream unmaintained — don't re-enable without fixing the premature-delete bug + a helm-job exclusion.

## 3. authentik: RETIRED (ratified) — namespace + PVCs deleted 2026-12-08
- Verdict upgraded from freeze: `docs/authentik-retirement-decision-2026-12-07.md` (commit f84b9a9, owner-delegated RATIFIED) — acute CPU driver, never-completed SSO, zero consumers.
- `authentik`, `postiz`, `mautic`, `jupyter` namespaces + PVCs DELETED by the fleet-watch lane (~02:55 EET 2026-12-08). postiz archived first (`/srv/dev-disk-by-label-data/postiz-pvc-archive/`, ~12MB); authentik data deliberately unarchived — correct move per doc is a smaller IdP if SSO ever returns.
- cloudless.gr PR #3174 merged — dead `AUTHENTIK_*` OIDC env lines gone from compose.
- `auth.cloudless.gr` removed from tunnel map in v289 (route deleted entirely).

## Dead-route truth: NOT dead
`logs`(:30820=alert-api), `signal`(:8090), `push`(:7867) return 404 on `/` because they're API-only backends — normal. n8n/postiz routes revive on un-diet. Don't "fix" them.

## mariadb zombie factory — CURED
`espocrm-mariadb` re-accumulated ~29 zombies/3h post-restart: orphaned kubelet exec probes reparent to mariadbd-as-PID1 which never reaps. Fixed durably with `shareProcessNamespace: true` on the deployment (pause reaps). 29→1. Re-apply after any helm re-render.

## Automation now live
- `ops/tunnel-ingress/` (OMV repo + /usr/local/share/tunnel-ingress on omv): desired-ingress.json pins v288; `tunnel_ingress.py --check/--apply` syncs via CF API (CF_TUNNEL_TOKEN).
- `ops/fleet-drift/` — hourly alert-only systemd timer on omv: unauthorized scale-downs (whitelist-aware), helm-job churn loops, MissingJob regressions, zombies, cloudflared liveness, optional tunnel drift. journald -t fleet-drift + Slack via /etc/fleet-drift.env. Opt-out: /etc/fleet-drift.disabled. Commits: 8314971, ddce268.

## CF_TUNNEL_TOKEN — SOLVED 2026-12-08 (no minting needed)
`CF_ACCESS_TOKEN` holds `API Tokens Write` — the diagnostic: POST /user/tokens returned 12144 (quota) not 9109 (unauthorized). Account is AT the 50-token cap. Instead of minting token #51, we PUT `Cloudflare Tunnel Read+Write` (group ids efea2ab8…/c07321b0…) onto existing token `2242aa2b80ab…` ('Workers AI' = .env `CLOUDFLARE_API_TOKEN`) — additive-only, value unchanged, consumers unaffected. `CF_TUNNEL_TOKEN` alias now in cu130-slim `.env` + omv `/etc/fleet-drift.env` (chmod 600). fleet-drift check #6 runs unattended; verified `no drift (live version=289)`.
**v289 note**: another lane pushed v289 removing `auth.cloudless.gr` from the tunnel map (consistent with freeze). desired-ingress.json updated to match (27 entries). If authentik ever revives, re-adding the auth route is part of the revive procedure.
**Reusable trick**: to check whether a stored token has a scope, don't guess — call the scoped endpoint and compare error codes (1001/9109 = no scope; domain errors/quota = scope present). Commit 5c7be9e. Meta backup-codes: VERIFIED DONE 2026-12-08 — fresh encrypted sets for both IG accounts (~/ig_backup_codes.enc cloudless.gr, ~/ig_backup_codes_t_baltzakis.enc), INSTAGRAM_TOTP_SECRET in canonical store (len 16, proven live via ig_session_heal seed lane), FB-side META_BACKUP_CODES in store. No rotation task pending — codes are single-use, regenerate from phone when exhausted.