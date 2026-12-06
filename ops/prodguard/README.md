# appflowy-prodguard

Stateless desired-state enforcement for the production `appflowy` namespace
(the contact-form/editorial API backend for cloudless.gr — see
`docs/memory-relief-runbook.md` retraction 2026-12-07).

## Why this exists

The 2026-12-06/07 scale war: a long-running context-compacted agent lane
loop-enforced `replicas=0` on the namespace while following a stale diet doc,
causing production outage windows and fighting a revive lane in the same
minute. Doctrine (serena-ops "Enforcement-lane hazard"): infra enforcement
belongs in stateless automation with policy in git — never interactive lanes.
This timer IS that automation: it makes unauthorized scale-downs
self-healing within 3 minutes, so no lane needs to (or can usefully)
loop-enforce anything in either direction.

## Policy

Every deployment in namespace `appflowy` must run `replicas >= 1`.
The guard only ever scales 0→1; it never scales anything down.

## Maintenance opt-out

`sudo touch /etc/appflowy-prodguard.disabled` — the guard exits silently
while the file exists. Remove the file to re-arm.

## Install (already live on omv since 2026-12-07)

- `/usr/local/bin/appflowy-prodguard.sh` (this script)
- `/etc/systemd/system/appflowy-prodguard.service` + `.timer` (3min cadence)
- Actions logged to journald via `logger -t appflowy-prodguard` —
  audit with `journalctl -t appflowy-prodguard`

## Audit

Any guard restore action means someone/something scaled down — correlate the
timestamp with `~/.local/share/devin/cli/sessions.db` `tool_call_state` on the
Windows host (the fleet lane audit log) to identify the actor.
