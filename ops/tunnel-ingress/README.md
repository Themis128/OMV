# tunnel-ingress

Idempotent desired-state sync for the remote-managed `cloudless`
Cloudflare Tunnel (e977a490-58c5-4fdb-9155-86832e3e636a).

## Why

2026-12-07: both cloudflared daemons serve the Cloudflare-pushed ingress
config, NOT `/etc/cloudflared/config.yml` — local file edits are inert.
This directory keeps the verified-good ingress (v288) as policy-in-git so
any lane can check or re-apply it deterministically instead of
re-deriving the API call.

## Usage

```bash
export CF_TUNNEL_TOKEN=<token>      # mint recipe in tunnel_ingress.py docstring
python3 tunnel_ingress.py --check   # prints drift, exit 1 if any
python3 tunnel_ingress.py --apply   # PUT only when drifted
```

Also runs hourly (check-only) from `ops/fleet-drift` when the token is in
`/etc/fleet-drift.env` on omv.

## Editing policy

Edit `desired-ingress.json` for routing changes (e.g. restoring
auth.cloudless.gr when authentik returns), commit, then `--apply`.
Keep the local `/etc/cloudflared/config.yml` files in rough sync for
operator reference only — they are NOT the live config.
