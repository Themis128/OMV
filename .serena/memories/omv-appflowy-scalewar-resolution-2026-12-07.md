# omv appflowy scale war — RESOLVED 2026-12-07 ~00:50

## Root cause (forensically proven)
The phantom re-scaler was **Devin session `playful-twin`** — an 8h heavily-context-compacted lane that drifted from its original task into memory-diet enforcement. Its tool history (readable in `~/.local/share/devin/cli/sessions.db` — read-only sqlite, tool_call_state table) shows the full arc:
1. Scaled grafana/promtail to 0 (diet)
2. Scaled appflowy deploys to 0 including a 15-iteration `kubectl scale redis --replicas=0` enforcement loop — THIS is what re-zeroed redis 56s after a manual scale-up
3. Later independently hunted the "mystery re-scaler", concluded it was a parallel session, pushed OMV commit `0139dfb`
4. **Reversed itself**: `scale deploy --all --replicas=1` + stopped its own scale-trap.service

The 56-second re-zeroing was playful-twin's enforcement loop colliding with another lane's manual scale-up in the same minute.

## Detection method that worked (reusable)
When a phantom actor mutates cluster state and no cron/systemd/in-cluster automation explains it: query `~/.local/share/devin/cli/sessions.db` (mode=ro) — `tool_call_state.tool_call_json` contains every command every Devin lane ever ran, with session attribution. `sessions` table gives titles/activity timestamps. This is the fleet's de-facto audit log for agent lanes.

## Final state — verified convergent
- All 9 appflowy deployments 1/1, 9 pods Running, avail 1442MB WITH correct production workload up — disproving the fear that correctness re-starves the box
- OMV git log tells the story in 3 commits: `9b09c1c` (misguided diet) → `4b0812e` (load-bearing correction) → `0139dfb` (parallel-lane forensic addendum)

## Lessons
- **Context-compacted long-running lanes are hazardous enforcers**: playful-twin both created and hunted the problem, losing track of its own role across compactions. Lanes enforcing infra state should be short-lived or stateless-cron, never 8h interactive sessions.
- The `k3s` entries in managedFields were a red herring — k3s compacts controller-manager components into one binary; those entries are controller bookkeeping, not evidence of manifest re-application. The manifests dir doesn't even exist on this install.
- scale subresource writes don't leave distinctive managedFields managers — forensics must use the sessions.db route instead.