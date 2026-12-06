# omv memory-starvation incident — FULL CLOSURE 2026-12-07 ~01:20

All threads of the incident chain closed. Final verified state:
- appflowy 9/9 deployments up, guard timer active, avail 1289MB, load 5.3 and falling — WITH full production workload
- **Zero open PRs on cu130-slim** — the entire chain landed: #3152 (leads CRM reconciliation), #3156 + #3165 + #3167 + #3170 (serena lane discipline series), #3166/#3168 (other lanes)
- Branches + worktrees of merged PRs cleaned (wt-serena-docs removed; wt-skool-vnc is another lane's live work — untouched)

## The closure chain (what future lanes should know happened)
1. Memory starvation RCA + relief runbook (omv-memory-starvation-rca / omv-memory-relief-runbook)
2. Mitigations verified live + gitops provenance committed (OMV 12f3c06)
3. Battle test: boundedness confirmed, avail>2GB structurally unreachable (k3s floor ~900MB) — verdict: boundedness not headroom (omv-memory-relief-battletest-2026-12-06)
4. Step 4 diet revealed appflowy as production load-bearing; scale-to-0 retracted (OMV 4b0812e, omv-step4-appflowy-verdict-2026-12-07)
5. Scale war: phantom re-scaler identified as compacted lane playful-twin via sessions.db forensics (omv-appflowy-scalewar-resolution-2026-12-07)
6. Systemic fix: appflowy-prodguard stateless enforcement live + gitops (OMV 6ba6a9f, omv-appflowy-prodguard-deployed-2026-12-07)
7. Doctrine encoded in serena-ops skill (PR #3170 merged): enforcement-lane hazard + sessions.db forensic method

## Serena platform status at close
- Multi-session build: `session` param required but NOTHING is session-isolated (writes follow globally-last-activated project) — verify-on-disk after every write remains the standing rule
- Activation path: use plain `/home/tbaltzakis/cu130-slim` form — the UNC form double-prefixes in the current build
- Memories for this incident live cross-indexed in BOTH cu130-slim and OMV stores (OMV copies canonical for infra topics)

## Residual watch items (no action needed)
- playful-twin lane still exists but worst case is now a 3-minute blip (prodguard); user may close it in Devin Desktop UI optionally
- avail oscillates 1.2-1.7GB with correct workload — stable, bounded, no storms; real additional headroom would need user-level workload reduction decisions