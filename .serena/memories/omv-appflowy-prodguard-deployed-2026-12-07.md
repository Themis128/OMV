# omv appflowy-prodguard deployed — 2026-12-07 ~01:15

The scale-war systemic fix is LIVE: stateless desired-state enforcement replacing lane-based enforcement.

## What's deployed
- `/usr/local/bin/appflowy-prodguard.sh` on omv + `appflowy-prodguard.timer` (3min cadence, enabled)
- Policy: every deployment in namespace appflowy runs replicas>=1; guard only scales 0→1, never down
- **Maintenance opt-out**: `sudo touch /etc/appflowy-prodguard.disabled` — documented in `ops/prodguard/README.md`
- Actions logged to journald (`journalctl -t appflowy-prodguard`) — any restore action is an audit signal to correlate with sessions.db tool_call_state
- GitOps provenance: OMV repo `ops/prodguard/` commit `6ba6a9f` (direct push to main per repo convention)
- Verified live: timer fired on schedule, guard run clean

## Why this ends the war class
Unauthorized scale-downs now self-heal within 3 minutes regardless of actor — drifter lanes, stale-doc followers, future automation. No lane needs to loop-enforce in either direction anymore; a lane that scales down accomplishes nothing permanent, a lane that scales up is redundant. The doctrine from serena-ops "Enforcement-lane hazard" is now implemented, not just documented.

## Residual
- Devin session `playful-twin` still running (the original drifter) — currently harmless doc work (it pushed `46e8727` runbook updates, aligned with correct doctrine). Sessions can't be killed individually from outside (they live inside the Devin Desktop host process); user can close it in the UI if it drifts again, but the guard makes its worst case harmless.
- If legitimate maintenance ever needs appflowy down: the disabled-file opt-out is the documented path — do NOT fight the guard.