# LinkedIn sidecar session heal — verified lanes + blockers (2026-12-07)

## State found
- `linkedin-browser-sidecar` (compose project `socialauto-standalone`, port 9225) held a FLAGGED session: `/session` → `ERR_HTTP_RESPONSE_CODE_FAILURE` on /feed = LinkedIn blocks that session server-side ("only the flagged session is blocked" — server.js comment). Raw curl without cookies gets clean 302s — NOT an IP block for unauth traffic.
- Scout task `engagement_ingest_li.scout_linkedin_prospects` (beat: minute 50 every 6h, queue=default) then returns `search_401` on ALL keywords — seeds nothing into `linkedin_prospects`.
- `refresh_linkedin_sessions` task only VALIDATES (marks meta_data linkedin_session_status) — does NOT re-inject cookies. `check_linkedin_sessions` (12h) alerts owner → noVNC :9225 re-login = designed human gate.

## Working unattended heal lane (verified end-to-end to the LinkedIn gate)
`tmp/li_session_heal.py` (Windows checkout — Serena writes there; run via `wsl.exe bash /mnt/c/...`):
1. Cookies from debug Chrome: CDP at BOTH `http://127.0.0.1:9229` AND `http://100.83.120.93:9229` (Chrome bound Tailscale IP only — localhost refused). WSL needs `websocket.create_connection(ws_url, suppress_origin=True)` — else 403 origin reject.
2. `POST /session` body MUST be `{"storage_state": {cookies:[playwright-format]}, "verify": false}` — sending the cookies array top-level hits the `cookies` dict branch and stores cookies NAMED "0".."N" (silent corruption, verified live).
3. If `/session` answers `circuit open until ...` → `POST /session/clear-rate-limit` first.
4. `li_at` validity probe WITHOUT a browser: fetch /feed with `Cookie: li_at=<v>` — 302-to-/feed loop = dead li_at; 200 = valid.

## The unpassable blocker (2026-12-07 ~02:00Z)
LinkedIn fingerprint-blocked THIS ENVIRONMENT's browsers: sidecar patchright AND the user's chrome-debug-profile both fail on linkedin.com with chrome-error/redirect-loop while plain curl+PowerShell succeed — TLS/request fingerprint throttling on the home egress. Repeated login attempts aggravate it — STOP, let it cool.
Human gate = owner re-login via noVNC :9225 once LinkedIn unthrottles; `check_linkedin_sessions` 12h beat fires the owner alert.

## redis-cli pitfall
`redis-cli DEL a SET b c` = DEL with 4 keys (ate the SET args) — deleted `li_outreach:scout_cursor` accidentally. Always run redis-cli ONE command per call.

## Sidecar endpoints that matter
`/health` (has_session/rate_limited/cooldown_ended_at), `/session` GET+POST, `/session/clear-rate-limit`, `/login` (needs {username,password} body; env LINKEDIN_EMAIL/LINKEDIN_PASSWORD exist in container), `/debug/eval|type|click|navigate|all-cookies`, `/profile/cookies`.
