#!/bin/bash
# appflowy-prodguard — stateless desired-state enforcement for the production
# appflowy namespace (contact/editorial backend for cloudless.gr).
# Policy: every deployment in namespace appflowy must run replicas>=1.
# Opt-out for legitimate maintenance: touch /etc/appflowy-prodguard.disabled
# Doctrine: serena-ops "Enforcement-lane hazard" — enforcement belongs in
# stateless automation with policy in git, never in interactive lanes.
# Installed at /usr/local/bin/appflowy-prodguard.sh on omv, driven by
# appflowy-prodguard.timer (3min). Deployed manually 2026-12-07.
export KUBECONFIG=/home/tbaltzakis/.kube/config
[ -f /etc/appflowy-prodguard.disabled ] && exit 0
LOGGER="logger -t appflowy-prodguard"
for d in $(kubectl get deploy -n appflowy -o name 2>/dev/null); do
  cur=$(kubectl get -n appflowy "$d" -o jsonpath="{.spec.replicas}" 2>/dev/null)
  if [ "$cur" = "0" ]; then
    kubectl scale -n appflowy "$d" --replicas=1 >/dev/null 2>&1 \
      && $LOGGER "restored $d 0->1 (unauthorized scale-down reverted)" \
      || $LOGGER "FAILED to restore $d"
  fi
done
