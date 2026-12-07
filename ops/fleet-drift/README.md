# fleet-drift

Hourly **alert-only** drift detection for the omv k3s fleet — the monitoring
complement to prodguard's enforcement. Never scales or deletes anything.

## Why

2026-12-07 post-incident: three failure classes needed an interactive lane to
notice them — (a) kube-cleanup-operator in a ~15s delete/recreate loop on
`helm-install-traefik` for ~4h, (b) premature reaping of completed cronjob
objects (`MissingJob` events), (c) the mariadb zombie factory. Each is now a
checked signal so detection is automatic instead of incidental.

## Checks (hourly via fleet-drift.timer)

1. Deployments at `replicas=0` outside the embedded DIETED whitelist →
   unauthorized scale-down (same hazard prodguard covers for appflowy,
   but alert-only elsewhere — a guard that auto-scales fights legit diets)
2. `helm-install-*` Job creations >10/hour → churn loop
3. Any `MissingJob` events in last hour → premature reaping regression
4. >5 zombie processes on host → reaping failure signature
5. `cloudflared.service` inactive → tunnel down
6. Optional live tunnel-ingress drift (`CF_TUNNEL_TOKEN` in env file)

## Alerts

journald `-t fleet-drift` always; Slack too when
`/etc/fleet-drift.env` sets `SLACK_WEBHOOK_URL`.

## Install (already live on omv since 2026-12-07)

`sudo ./install.sh` on the box. Opt-out: `sudo touch /etc/fleet-drift.disabled`.
Audit: `journalctl -t fleet-drift`.
