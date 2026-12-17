# Grafana alerting (kube-prom-grafana)

Live Grafana = `kube-prom-grafana` (kube-prometheus-stack sub-chart, Helm
release `kube-prom`, namespace `monitoring`). Reachable at
`https://grafana.tail4ecae1.ts.net` (tailscale ingress) or NodePort
`192.168.1.128:30850` on the LAN. Admin creds: secret `kube-prom-grafana`
(`admin-user` / `admin-password` keys).

The standalone `grafana` Deployment (`grafana.yaml`, grafana.cloudless.gr
ingress) is **deliberately `replicas: 0`** — memory relief on the 8GB Pi
(commit 674833e). Do not scale it up without revisiting that decision; its
zero alert rules are moot while scaled to zero.

## What lives here (provisioned 2026-12-18)

- **Contact point** `telegram-ops` (type `telegram`) — same
  `@Cloudless_newbot` token + chat `7017840434` as the Alertmanager
  `telegram` receiver. Token sourced from `TG_BOT_TOKEN` in
  `cu130-slim/.env` — NEVER commit it (stripped from
  `contact-points.json`; re-inject at apply time).
- **Notification policy** — root receiver `telegram-ops`, group_by
  `grafana_folder`+`alertname`, group_wait 30s, repeat 4h.
- **5 alert rules** (`ruleGroup: cloudless-infra`, folder `general`):
  ScrapeTargetDown, PodCrashLooping, PodOOMKilled, NodeDiskFillingUp,
  NodeMemoryPressure — all on the `prometheus` datasource (uid
  `prometheus`). They cover signals the PrometheusRule CRs already detect
  but route to Alertmanager's `null` receiver — Grafana is the lane that
  actually notifies Telegram.

## Re-apply after a Grafana rebuild

Rules/contact-points/policies were created via the Grafana provisioning
API and persist in the `grafana` PVC — they survive pod restarts but NOT
a PVC wipe or cluster rebuild. To re-apply:

```bash
# admin auth
GPASS=$(kubectl -n monitoring get secret kube-prom-grafana \
  -o jsonpath='{.data.admin-password}' | base64 -d)
GUSER=$(kubectl -n monitoring get secret kube-prom-grafana \
  -o jsonpath='{.data.admin-user}' | base64 -d)
AUTH="http://192.168.1.128:30850"   # or port-forward svc/kube-prom-grafana 3000:80

# contact point (inject token at apply time)
TGTOK=$(grep '^TG_BOT_TOKEN=' ~/cu130-slim/.env | cut -d= -f2-)
jq --arg tok "$TGTOK" '.settings.bottoken=$tok' \
  k3s/monitoring/grafana-alerting/contact-points.json \
  | curl -s -u "$GUSER:$GPASS" -X POST \
      -H 'Content-Type: application/json' \
      --data @- "$AUTH/api/v1/provisioning/contact-points"

curl -s -u "$GUSER:$GPASS" -X PUT -H 'Content-Type: application/json' \
  --data @k3s/monitoring/grafana-alerting/policies.json \
  "$AUTH/api/v1/provisioning/policies"

while read -r rule; do
  echo "$rule" | curl -s -u "$GUSER:$GPASS" -X POST \
    -H 'Content-Type: application/json' --data @- \
    "$AUTH/api/v1/provisioning/alert-rules"
done < <(jq -c '.[]' k3s/monitoring/grafana-alerting/rules.json)
```

Note: `rules.json` / `policies.json` / `contact-points.json` are raw API
GET exports — the contact-point file has `bottoken` stripped; the
re-apply snippet re-injects it.

## Why not file provisioning

The grafana chart is Helm-managed (`kube-prom` release) and only ships
the kiwigrid sidecars for dashboards + datasources — no alerting
provisioning mount. API provisioning was chosen over patching the
Helm-managed Deployment (which would drift on the next helm upgrade).
