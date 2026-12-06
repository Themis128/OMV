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

## Mitigations (all live since 2026-12-06 — canonical record in k3s/monitoring/memory-relief.yaml)

1. **Prometheus bounded** — retention 10d→3d, retentionSize 2GB, scrapeInterval 30s→60s,
   memory limit 640Mi. Effect after restart: RSS 550MB → ~177MB.
2. **espocrm-mariadb bounded** — memory limit 512Mi / request 256Mi (already live).
   Keep `innodb_buffer_pool_size` <= 128M inside that envelope.
3. **mariadb-xbstream-backup** — hourly → `45 */6 * * *` (already live).

## Standing contributors to watch

- **tailscaled CPU**: host tailscaled sustained ~17% CPU during the incident window —
  confirmed subnet-router/exit traffic, not a leak: galaxy-s22 alone pushed ~450MB
  (tx 296MB / rx 154MB) through omv in ~6h. This is real phone traffic encryption cost.
  Reassess if the phone's exit-node usage grows; CPU is not the binding constraint
  (memory is), but on a 4-core Pi it is not free either.
- **minio ~234MB / grafana / loki ~220MB** — evaluate footprint if pressure persists.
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
