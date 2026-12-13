# MCP fleet audit — 2026-12-13 ~19:0x local

Method: per-server logs at `%APPDATA%/devin/logs/<ts>/window*/exthost/codeium.windsurf/MCP <name>.log` + `mcp_cred_scan.py` + live `mcp_list_tools` probes + manual spawn tests.

## Verified healthy (connected on demand)
postgres, docker-hosts, docker-omv, github, gitlab, gmail-local, gmail, cloudless-mail, ssh-remote, nextcloud, serena, linear, cloudflare, greptile, context7, firebase, trivy, free-maps, serial, ms365, google-workspace, google-workspace-themis, google-calendar, playwright, playwright-external, grafana-local, redis, kubernetes, terraform, linkedin, docker-mcp (:8013 listening).

## Broken — auth required (plugin marketplace connectors)
These live in `%APPDATA%/devin/cli/plugins*` (managed/account-upload scope), NOT `mcp_config.json`. Devin logs "No OAuth tokens found" → "Auth required". The native oauth store (`mcp/oauth/*.json`) has entries for figma-remote (exp 2027-03), sentry (exp 2026-12-30), gamma/canva/calendly (EXPIRED) — but plugin connectors do NOT read that store; fix = Connect click in MCP panel (human) or upstream fix.
- **slack-remote** — `mcp.slack.com/mcp`, xoxp Bearer header IS in mcp_config.json but Slack still 401s (known broken user-token OAuth; workaround = slack-mcp skill Web API bot-token path at `~/.zcode/tools/slack-mcp`).
- **vercel, gamma, canva, figma-remote, sentry, calendly** — same auth-required class.
- **google-analytics** — "cannot find binary path" (plugin connector, different failure).

## Transient — self-healed
Mass stdio spawn failures at 18:20:4x (postgres, redis, terraform, grafana-local, kubernetes, playwright, linkedin, docker-mcp, nextcloud) = vsock dead window; all verified connecting on demand afterwards. Lazy reconnect means no action needed — BUT a window-wide outage means every stdio MCP is dead simultaneously; check vsock first when ALL stdio servers fail at once.

## Config drift (harmless)
~15 servers have MCP logs but are NOT in mcp_config.json — plugin connectors not actively used: metabase, polar, slack, slack-cloudless, google-photos, infrastructure, fleet, chrome-devtools, cloudflare-api, cloudflare-docs, serena-cloudless. They fail description-fetch but aren't in the active server list.

## Coverage gaps — no MCP exists for
Telegram, ntfy, ADB/phone, win_agent :8765, Devin CLI itself. OMV partially covered (ssh-remote profiles + docker-omv).

## Tooling notes
- `serena memories check` needs `PYTHONUTF8=1` on this host (cp1252 crash) — see `mem:serena-cli-windows-utf8`.
- kubernetes MCP chain verified manually: `mcp-k8s-fix.pyw` proxy + `docker.exe run pfcurtis/kubernetes-mcp` initialize works — "cannot find binary path" was transient, not config.
- mcp_cred_scan.py inventories credman + oauth store + declared servers (skill dir: devin-mcp-auth-ops/scripts/).
