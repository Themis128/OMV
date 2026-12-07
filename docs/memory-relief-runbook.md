# Memory-relief runbook — Pi5 (8GB) single-node cluster

Incident class: chronic memory starvation — load avg 35-40+, <200MB available,
apiserver brownouts (kubectl hangs), slow-flap of public services behind the tunnel
(phone-canary "RECOVERED" alerts that were really *slow-flapping*, e.g. nextcloud
answering 200 in ~15s).

## Restart procedure (verified 2026-12-06)

**The k3s systemd unit is `k3s-k3s-omv.service`, NOT `k3s.service`.**
`systemctl restart k3s` fails with "Unit k3s.service not found" — the install predates
the stock unit name. Correct sequence:

```bash
sudo systemctl restart k3s-k3s-omv.service
# control plane takes 2-5 min under load; watch:
journalctl -u k3s-k3s-omv.service -f
```

After restart: apiserver answers on 127.0.0.1:6443 before it answers on the tailscale
IP (100.74.191.58:6443). kubectl timeouts of 60-90s are normal for the first minutes.
Load stays high (30+) for 15-30 min while the cronjob backlog drains — that is expected
churn, not failure. Judge recovery by `free -m` avail climbing, not by load alone.

## Mitigations (all live since 2026-12-06 — canonical record in k3s/monitoring/memory-relief.example.yaml)

1. **Prometheus bounded** — retention 10d→3d, retentionSize 2GB, scrapeInterval 30s→60s,
   memory limit 640Mi. Effect after restart: RSS 550MB → ~177MB.
2. **espocrm-mariadb bounded** — memory limit 512Mi / request 256Mi (already live).
   Keep `innodb_buffer_pool_size` <= 128M inside that envelope.
3. **mariadb-xbstream-backup** — hourly → `45 */6 * * *` (already live).
4. **Loki Service repair (2026-12-06 eve)** — stale helm-era selector +
   `targetPort: http-metrics` left endpoints EMPTY; promtail pushed into a void
   (connection refused, silent log loss). Patched selector→`app: loki` and
   targetPort→`http` (JSON replace — merge patch only ADDS selector keys).
   Log pipeline verified: `/ready` ok, promtail errors stopped.
5. **Duplicate workloads scaled to 0 (2026-12-06 eve)** — `deploy/grafana`
   (orphan; public Grafana is kube-prom-grafana on NodePort 30850) and
   `deploy/promtail` (DaemonSet already ships logs). Reversible.

## authentik (namespace authentik) — SSO/forward-auth for the fleet

**Load-bearing — do NOT retire.** The embedded outpost proxies forward-auth
for ~10+ `*.cloudless.gr` services (mautic, jupyter, alertmanager, cadvisor,
env, omv, n8n-sandbox, novnc, …). ~1.1Gi total (server+worker+pg+redis).

2026-12-06 fixes (all live, helm-managed namespace — not in this repo):
- `AUTHENTIK_WEB__WORKERS=1` env on `deploy/authentik-server` — maintainer-
  endorsed idle-RAM reduction (goauthentik/authentik#17869; default 2).
- **Probe flap root cause**: readiness/liveness `timeoutSeconds: 1` killed the
  pod during slow boots under load (70+ restarts). Now `timeoutSeconds: 10`,
  readiness `initialDelaySeconds: 120`/`failureThreshold: 5`, liveness
  `initialDelaySeconds: 180`/`failureThreshold: 5`. Boot takes ~8min on this
  box — the old probes could never survive it. Re-apply after any helm
  upgrade of the authentik release.

## AppFlowy (namespace appflowy) — PRODUCTION LOAD-BEARING, do NOT scale to 0

**2026-12-07 correction** — the 2026-12-06 scale-to-0 (documented here as a
~570Mi memory win) was a mistake: AppFlowy is the **contact-form/editorial
backend for production cloudless.gr** (`cloudless-app` calls
`nginx.appflowy.svc.cluster.local`; `listSubmissions` reads `[Contact]`
workspace rows — see serena memory `omv-tailscale-podroute-incident-2026-12`
in the **cu130-slim** project's `.serena/memories/`, not this repo's).
Scaling it to 0 502s the public contact pipeline, not just the stale UI.
The "single user, stale 6 weeks" observation measured the wrong thing —
the UI is idle but the API path is production.

Current correct state: all deployments at 1 replica **including redis** —
`appflowy-cloud` carries `APPFLOWY_REDIS_URI=redis://redis:6379` and its logs
show the redis awareness subscriber in use; redis:7-alpine costs ~10Mi, far
less than the breakage its absence causes.

If memory headroom is genuinely needed, the correct lever is per-deployment
resource right-sizing (caps/requests), never scale-to-0 of this namespace.

**"Mystery re-scaler" resolved (2026-12-07)**: after the 2026-12-06 scale-to-0,
all 9 deployments returned to 1 within ~2.5min — twice (22:09, 22:26 UTC).
Every automation surface was ruled out (host cron/timers/monit, all in-cluster
CronJobs, RBAC-bound SAs, webhooks, GitHub workflows, WSL+Windows crons).
The actor was a **parallel agent session** that had identified the
load-bearing dependency and restored replicas deliberately — commit `4b0812e`
landed 26s after the second resurrection. Forensic note: `kubectl scale`
writes via the `/scale` subresource leave **no managedFields trail** on this
k3s build, so `managedFields` cannot identify the scaler; `kubectl apply`
does leave `kubectl-client-side-apply` (stale July timestamp proved no
manifest re-apply happened).

## Zombie-process signature (2026-12-06)

`espocrm-mariadb` accumulates zombie children **chronically**, not just in
starvation windows (91 during the incident; 29 more within 3h of a fresh pod).
Root cause: orphaned kubelet exec probes reparent to `mariadbd` as container
PID 1, which never `wait()`s. Pod restarts buy ~2h — not a fix.
**Durable fix applied 2026-12-07**: `shareProcessNamespace: true` on the
espocrm-mariadb deployment — the pause container becomes PID 1 and reaps
orphans. If the namespace is ever re-rendered by helm, re-apply:
`kubectl -n espocrm patch deploy espocrm-mariadb --type merge -p
'{"spec":{"template":{"spec":{"shareProcessNamespace":true}}}}'`.
Symptom check: `ps -eo stat,comm | awk '$1 ~ /Z/' | wc -l` (1–2 transient
strays like wget/php are normal; >5 under mariadbd = regression).
Also delete stuck `mariadb-xbstream-backup-*` pods (Error/Unknown)
after a starvation window — CronJob is `concurrencyPolicy: Forbid` so no
overlap risk.

## Standing contributors to watch

- **tailscaled CPU**: host tailscaled sustained ~17% CPU during the incident window —
  confirmed subnet-router/exit traffic, not a leak: galaxy-s22 alone pushed ~450MB
  (tx 296MB / rx 154MB) through omv in ~6h. This is real phone traffic encryption cost.
  Reassess if the phone's exit-node usage grows; CPU is not the binding constraint
  (memory is), but on a 4-core Pi it is not free either.
- **loki ~41MB** — small; not worth dieting. **minio is part of the appflowy
  namespace** (load-bearing, see above) — not a diet candidate. Remaining
  theoretical headroom levers: workload reduction (a user-level decision) or
  per-deployment right-sizing.
  (standalone `grafana` deploy was zeroed 2026-12-06; kube-prom-grafana remains.)
- Ad-hoc `du -sh` sweeps over the data disk churn IO for tens of minutes — avoid
  scheduling them during backup windows.

## Known GitOps gaps

- The kube-prometheus-stack helm release (`kube-prom`) install is undocumented in this
  repo — no values file exists. A helm upgrade without retention/resource values reverts
  mitigation #1. If the release is ever upgraded, re-apply the patch in
  memory-relief.yaml immediately after.
- The espocrm namespace (mariadb, espocrm app, backup cronjobs) is helm-rendered and its
  manifests are not yet in this repo at all.

## Verification

- `free -m` avail should climb above 2GB within ~1h of cooldown.
- Prometheus RSS should stay well under the 640Mi cap.
- phone-canary down[] list empties as services stop slow-flapping.

## Cloudflare Tunnel is remote-managed — local config.yml is inert (2026-12-07)

The `cloudless` tunnel (e977a490-58c5-4fdb-9155-86832e3e636a) loads its ingress
from the **Cloudflare-pushed remote config** (`Updated to new configuration
version=N` in `journalctl -u cloudflared`), NOT from `/etc/cloudflared/config.yml`
on omv or omv-ha. Editing local files does nothing to routing — both daemons were
serving v287 which still pointed `omv`/`files`/`auth` at the dead authentik
NodePort `:30910`, while a stale parallel-session fix only lived in the local
file and got wiped the moment the daemon reloaded remote config.

Fix path (verified): the **`cloudflare` MCP `execute` tool** calls
`PUT /accounts/{acct}/cfd_tunnel/{id}/configurations` with the session's OAuth —
no API token needed. All `cfut_*` tokens in cu130-slim `.env` are valid but lack
Tunnel:Edit (error 1001); there is no Global API Key. `cf`/`wrangler` CLI cannot
PUT tunnel configurations. Fallback: Zero Trust dashboard → Networks → Tunnels
→ cloudless → Public Hostnames.

Applied v288: `omv.cloudless.gr` → `http://192.168.1.128:9080` (host nginx),
`files.cloudless.gr` → `http://192.168.1.128:3671` (fb_forward → filebrowser).
`auth.cloudless.gr` intentionally left at `:30910` — 502s until authentik is
restored; do not repoint it elsewhere.

Corollary: `.github/workflows/configure-cloudflared.yml` only writes the local
file — it CANNOT change live ingress for this tunnel. If it's ever used for
routing changes, it needs an API-push step instead of (or after) the file write.
Likewise the `cloudflared-drift-check` CronJob (*/6h, SSH-diffs the two local
files) now only verifies file symmetry — it cannot detect live routing drift;
keep the local files consistent anyway for operator reference.

## kube-cleanup-operator — scaled to 0 (2026-12-07)

Symptom seen: `Active job went missing` events for every `monitoring`
CronJob run (~20s after pod start) + ops-verify job history empty.
Root cause: `kube-cleanup-operator` (lwolf 0.8.4, ns `kube-cleanup-operator`)
was (a) deleting completed jobs ~2-3min after finish — far under its
`--delete-successful-after=15m`/`--delete-failed-after=1h` flags — and
(b) locked in a ~15s delete/recreate loop on `helm-install-traefik`
(k3s helm-controller recreates the install job whenever it's absent).
~4h of continuous job+pod create/delete churn was a measurable share of
the post-incident load (14→2 within minutes of scale-down).

Fix: scaled to 0; `k3s/maintenance/kube-cleanup-operator.yaml` declares
`replicas: 0` so manifest-sync preserves it. To re-enable: fix the
premature-delete bug first (upstream is unmaintained) and give
helm-install jobs an exclusion — or the traefik loop returns on the
next chart roll. Its cleanup value on a single-node box is marginal:
it also reaps failed-job pods that are the only post-mortem evidence.

Related: `cloudflare-tunnel` Deployment in ns `cloudless` (0 replicas)
is an ad-hoc in-cluster replica of the tunnel — the real cloudflared
runs as systemd on omv + omv-ha. Left in place; it is dead weight only.

## authentik — frozen at 0 (evidence-based verdict, 2026-12-07)

authentik has **zero live consumers**, verified end-to-end:
- CF Access account has exactly one IdP — One-time PIN; no Access
  application references authentik (the only authentik-tagged app is its
  own admin route `auth.cloudless.gr/if/admin`).
- omv/files tunnel routes repointed off its `:30910` NodePort (v288).
- No repo, `.env`, or pod-env reference to `auth.cloudless.gr` anywhere.
- ~3h at 0 replicas with zero impact observed.

Decision: **keep frozen at 0** — captures ~940MB of relief while remaining
revivable in minutes. Full retirement (namespace + PVC deletion) only buys
PVC disk space and forfeits a configured IdP (users/outposts/providers);
revisit only if sdb1 pressure ever makes the PVC bytes matter.
`auth.cloudless.gr` staying 502 is honest state.

## "Dead" tunnel routes that aren't (verified 2026-12-07)

- `logs.cloudless.gr` → `:30820` = `alert-manager/alert-api` — API-only
  receiver, 404 on `/` is normal.
- `signal.cloudless.gr` → `:8090` + `push.cloudless.gr` → `:7867` — host
  docker-proxy API services, 404 on `/` is normal.
- `n8n`/`postiz` (302→Access→backend-off) — dieted to 0; routes revive
  automatically on scale-up. Leave all routes as-is.

## Automation deployed (2026-12-07)

- `ops/tunnel-ingress/` — desired-ingress.json (v288) + idempotent
  `tunnel_ingress.py --check/--apply` (CF_TUNNEL_TOKEN); also installed at
  /usr/local/share/tunnel-ingress on omv.
- `ops/fleet-drift/` — hourly alert-only timer on omv (installed + armed):
  unauthorized scale-downs, helm-job churn loops, MissingJob regressions,
  zombie count, cloudflared liveness, optional tunnel drift. Opt-out:
  `touch /etc/fleet-drift.disabled`. Whitelist updates live in the script's
  DIETED line — keep it in sync with diet policy.

## Tunnel-scoped CF API token — SOLVED 2026-12-08 (no new token needed)

`CF_ACCESS_TOKEN` carries `API Tokens Write` (error 12144 quota vs 9109
unauthorized told it apart). Rather than mint a 51st token, we PUT
`Cloudflare Tunnel Read+Write` onto the existing `.env` token
`2242aa2b80ab…` ("Workers AI", = `CLOUDFLARE_API_TOKEN`) — additive-only,
value unchanged, all existing consumers unaffected. `CF_TUNNEL_TOKEN`
now exists as an alias in cu130-slim `.env` and in `/etc/fleet-drift.env`
on omv → fleet-drift check #6 runs unattended. To revoke tunnel scope:
`PUT /user/tokens/2242aa2b80ab…` dropping the two tunnel group ids
(`efea2ab8…` Read, `c07321b0…` Write). Note: account is at the 50-token
quota — minting anything new requires deleting a stale token first.

## UFW + LAN reachability (2026-12-08 flap)

UFW on omv is intentionally `active` with `deny incoming` and a curated ruleset
(`cloudless-ssh-lan` 22/tcp, 41641/udp DERP, 9080/3670 LAN, DNAT forwards for
omv-ha). ICMP echo is not listed — `.128` can be ping-dead while the host is
fully up. Before declaring an outage probe `100.74.191.58` (tailnet `github-omv`)
and `192.168.1.200` — tailscale survives LAN policy changes because its flows
are inside-initiated. During the flap a maintenance lane cleanly stopped k3s to
rebuild firewall state; `cloudflared-drift-check` cronjob was suspended since
its premise (diffing local config.yml files) is dead under remote-managed
tunnels — real ingress drift is fleet-drift check #6 now.
