#!/usr/bin/env python3
"""tunnel-ingress — desired-state sync for the `cloudless` Cloudflare Tunnel.

The tunnel (e977a490-58c5-4fdb-9155-86832e3e636a) is REMOTE-MANAGED: daemons on
omv + omv-ha load the Cloudflare-pushed ingress config, NOT local
/etc/cloudflared/config.yml. This script treats desired-ingress.json as policy
in git and syncs it idempotently via the Cloudflare API.

Usage:
  CF_TUNNEL_TOKEN=<token> python3 tunnel_ingress.py --check   # report drift, exit 1 if any
  CF_TUNNEL_TOKEN=<token> python3 tunnel_ingress.py --apply   # PUT only on drift

CF_TUNNEL_TOKEN: alias of the cu130-slim .env CLOUDFLARE_API_TOKEN value
(token id 2242aa2b80ab "Workers AI"), granted Cloudflare Tunnel Read/Write
on account fb7dc7b6... 2026-12-08 via PUT /user/tokens by CF_ACCESS_TOKEN
(which holds API Tokens Write). Also set on omv in /etc/fleet-drift.env.
If it ever needs re-granting, see docs/memory-relief-runbook.md.
"""
import json
import os
import sys
import urllib.request

ACCOUNT = "fb7dc7b69b662480cd5961a4d1913c78"
TUNNEL = "e977a490-58c5-4fdb-9155-86832e3e636a"
API = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/cfd_tunnel/{TUNNEL}/configurations"
HERE = os.path.dirname(os.path.abspath(__file__))


def req(method, token, body=None):
    r = urllib.request.Request(API, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(r, timeout=30) as resp:
        d = json.load(resp)
    if not d.get("success"):
        sys.exit(f"CF API error: {d.get('errors')}")
    return d["result"]


def main():
    token = os.environ.get("CF_TUNNEL_TOKEN") or os.environ.get("CLOUDFLARE_TUNNEL_TOKEN")
    if not token:
        sys.exit("CF_TUNNEL_TOKEN not set — see docstring for the one-time mint recipe.")
    desired_full = json.load(open(os.path.join(HERE, "desired-ingress.json")))
    live = req("GET", token)
    live_cfg = live.get("config", {})
    live_ingress = live_cfg.get("ingress", [])

    def by_host(rules):
        return {r.get("hostname", "<catch-all>"): r for r in rules}
    live_m, want_m = by_host(live_ingress), by_host(desired_full["ingress"])

    drift = []
    for h, want in want_m.items():
        got = live_m.get(h)
        if got is None:
            drift.append(f"MISSING {h} -> {want['service']}")
        elif got.get("service") != want["service"]:
            drift.append(f"DIFF {h}: live={got['service']} want={want['service']}")
    for h in live_m:
        if h not in want_m:
            drift.append(f"EXTRA {h} -> {live_m[h]['service']} (not in desired)")

    if not drift:
        print(f"no drift (live version={live.get('version')})")
        return 0
    for d in drift:
        print(d)
    if "--apply" in sys.argv:
        out = req("PUT", token, {"config": desired_full})
        print(f"applied -> version={out.get('version')}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
