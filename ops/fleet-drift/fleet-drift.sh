#!/bin/bash
# fleet-drift — hourly stateless drift detection for the omv k3s fleet.
# ALERT-ONLY: never scales/deletes anything (prodguard owns appflowy
# enforcement; everything else is human-dieted or helm-managed — a guard that
# auto-scales would fight legitimate diets). Doctrine: serena-ops
# "Enforcement-lane hazard". Opt-out: touch /etc/fleet-drift.disabled.
# Alerts: journald (-t fleet-drift) + optional Slack via
# /etc/fleet-drift.env SLACK_WEBHOOK_URL.
# Installed at /usr/local/bin/fleet-drift.sh, driven by fleet-drift.timer.
set -u
export KUBECONFIG=/home/tbaltzakis/.kube/config
[ -f /etc/fleet-drift.disabled ] && exit 0
[ -f /etc/fleet-drift.env ] && . /etc/fleet-drift.env
LOGGER="logger -t fleet-drift"
ALERTS=""

alert() {
  ALERTS="${ALERTS}\n• $1"
  $LOGGER "$1"
}

# --- Deployments intentionally dieted to 0 (update when diet policy changes)
DIETED=" authentik-server authentik-worker authentik-redis authentik-postgres authentik-embedded-outpost n8n postiz postiz-postgres postiz-redis grafana promtail cloudflare-tunnel kuma-slack-bridge kube-cleanup-operator "

# 1. Unauthorized scale-downs: any deployment at replicas=0 outside the dieted set
while IFS=' ' read -r ns name rep; do
  [ "$rep" != "0" ] && continue
  echo "$DIETED" | grep -q " $name " \
    || alert "unauthorized scale-down: $ns/$name at replicas=0 (not in dieted whitelist)"
done < <(kubectl get deploy -A -o json 2>/dev/null \
    | jq -r '.items[] | select(.spec.replicas==0) | .metadata.namespace + " " + .metadata.name + " 0"')

# 2. helm-install job churn loop (the 2026-12-07 kube-cleanup-operator incident)
count=$(kubectl get jobs -A -o json 2>/dev/null \
  | jq --argjson min "$(date -d '1 hour ago' +%s)" -r '
      [.items[] | select(.metadata.name | test("helm-install-"))
       | select((.metadata.creationTimestamp | sub("\\.[0-9]+Z$";"Z") | fromdateiso8601) > $min)] | length')
[ "${count:-0}" -gt 10 ] \
  && alert "helm-install job churn: $count creations in last hour (cleanup-operator-style loop?)"

# 3. MissingJob events in the last hour (premature job reaping regression)
mj=$(kubectl get events -A -o json 2>/dev/null \
  | jq --argjson min "$(date -d '1 hour ago' +%s)" -r '
      [.items[] | select(.reason=="MissingJob")
       | select((.lastTimestamp | fromdateiso8601) > $min)] | length' 2>/dev/null)
[ "${mj:-0}" -gt 0 ] \
  && alert "$mj MissingJob events in last hour (premature job reaping — cleanup operator regression?)"

# 4. Zombie accumulation (mariadb signature; shareProcessNamespace cured 2026-12-07)
z=$(ps -eo stat 2>/dev/null | awk '$1 ~ /Z/' | wc -l)
[ "${z:-0}" -gt 5 ] && alert "$z zombie processes on host (check espocrm-mariadb reaping)"

# 5. cloudflared daemon alive + recent remote-config load
systemctl is-active --quiet cloudflared \
  || alert "cloudflared.service NOT active (tunnel down — public 5xx wave)"

# 6. Optional: tunnel ingress drift vs desired-ingress.json (needs CF_TUNNEL_TOKEN)
if [ -n "${CF_TUNNEL_TOKEN:-}" ] && [ -f /usr/local/share/tunnel-ingress/desired-ingress.json ]; then
  python3 /usr/local/share/tunnel-ingress/tunnel_ingress.py --check >/tmp/tun-drift.out 2>&1 \
    || alert "tunnel ingress drift vs desired-ingress.json: $(head -3 /tmp/tun-drift.out | tr '\n' ';')"
fi

# --- Dispatch
if [ -n "$ALERTS" ] && [ -n "${SLACK_WEBHOOK_URL:-}" ]; then
  payload=$(printf ':warning: *fleet-drift* (omv k3s)%b' "$ALERTS" \
    | python3 -c 'import json,sys; print(json.dumps({"text": sys.stdin.read()}))')
  curl -sS -m 10 -X POST -H 'Content-Type: application/json' \
    -d "$payload" "$SLACK_WEBHOOK_URL" >/dev/null 2>&1 \
    || $LOGGER "slack webhook post failed"
fi
exit 0
