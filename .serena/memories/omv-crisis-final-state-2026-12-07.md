# OMV memory crisis — final state 2026-12-07

## Resolution state
- authentik FULL suite at 0 replicas (server/worker/redis/postgres) — the stuck server replica eventually scaled. De-facto retired; user decision pending but the bypass router already routes around it (see tunnel-dashboard-managed-truth memory).
- loki at 0. xtrabackup schedule `45 */6 * * *` verified stuck.
- Memory avail recovered to ~1335MB stable; load drained from 41 to single digits.
- omv.cloudless.gr + files.cloudless.gr publicly 200 via the nginx host-router bypass.

## logs/push/signal/otel 404 mystery — HALF SOLVED
The tunnel is NOT the problem. Backends answer HTTP 404 at application level on their own NodePorts (30820 = alert-api in alert-manager ns). The 404 is app-level pathing/routing, not connectivity. ports 7867 (push) + 8090 (signal) have no matching k8s svc — check host-level docker/systemd on omv. logs was probably loki-backed and loki is scaled to 0 now — decide whether logs.cloudless.gr should point at grafana instead (dashboard edit, needs CF access). Per-service investigation deferred.

## Standing human gates
1. CF API tokens ALL dead (401) — rotate in dashboard; zero CF automation works until then.
2. Structural memory decision: authentik permanent retirement (~900MB) recommended — it was crashlooping hours before the crisis and is now bypassed anyway.
3. Meta backup-codes rotation — tooling ready (ig_backup_codes.py + vault lane), phone ADB drive keeps hitting phone-state issues; manual rotation is 2 min in IG app.

## Verification commands
- kubectl on omv needs KUBECONFIG=~/.kube/config (root config unreadable); writes needed --request-timeout=90s during storms, normal timeout fine after.
- cloudflared metrics: localhost:20241/metrics on both tunnel hosts — total_requests delta during probes settles whether traffic arrives at a connector.