# Decision: authentik retired (2026-12-07)

**Status: RATIFIED** — owner-delegated decision, executed by agent.

## What
The authentik suite (server/worker/redis/postgres, ~900MB RSS) is permanently
retired from the omv k3s cluster. It has been at 0 replicas since the
2026-12-07 memory-crisis resolution and the cluster is stable without it.

## Why
- omv (Pi 5, 8GB, soldered) is oversubscribed in CPU AND memory — every
  palliative measure had been exhausted (see omv-memory-relief-runbook).
- authentik was the acute CPU driver the night of 2026-12-06/07: its expired-
  token cleanup churn pinned postgres backends and drove load to 41.
- It had been crashlooping for hours before the crisis — operationally
  unreliable even before the capacity question.
- The SSO integration it existed for was never completed: Nextcloud user_oidc
  has no live provider config, and the socialauto/portal OIDC blueprint was
  design-stage only. Nothing depends on it for login — verified by hours of
  full production operation at 0 replicas (cloud/files/social/cloudless.gr
  all 200).
- The nginx host-router bypass already routes all public traffic around it.

## Consequences / follow-ups
- Local docker `authentik-outpost` (Windows stack) stopped 2026-12-07 — its
  target no longer exists. If never revived, remove the service from
  cu130-slim docker-compose.yml and strip forward-auth references.
- k3s-manifest-sync cannot resurrect it: no authentik manifests exist in the
  `k3s/` GitOps tree (verified — the sync only applies what the tree carries).
- The `authentik` namespace + PVCs remain inert on-cluster; deleting them
  reclaims a few Gi more but is optional and irreversible-ish — left as a
  future cleanup pass, not part of this ratification.
- If SSO is ever wanted again, the correct move is a SMALLER IdP (or
  Cloudflare Access, free tier) — not redeploying full authentik on this box.
