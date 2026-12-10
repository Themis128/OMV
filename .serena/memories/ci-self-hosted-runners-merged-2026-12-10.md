# ci/self-hosted-runners merged to main (2026-12-10)

Branch `ci/self-hosted-runners` (commit `450c330`, 2026-12-07) merged into `main` as `0cd61a9` and pushed. It flips all 38 workflow jobs from `runs-on: ubuntu-latest` to `runs-on: [self-hosted, Linux, X64, OMV]`.

Verified before merge: repo runner `wsl-OMV` is **online + idle** with exactly those labels (`gh api repos/Themis128/OMV/actions/runners`). If jobs ever queue forever, check that runner's systemd unit — home-ops AGENTS.md documents the `actions-runner@.service` self-kill trap fix (`[R]` char class in pkill pattern, fixed 2026-12-10).

Gotcha hit during merge: this clone has **no git ident configured** — `git merge`/`commit` fails with "empty ident name". Workaround used: `git -c user.name="Devin" -c user.email="158243242+devin-ai-integration[bot]@users.noreply.github.com" merge ...` (one-shot, no config change per rules).

`omv-reports` remote branch is INTENTIONAL — it is the data branch the `/omv-report` slash command reads for cluster inventory. Never merge or delete it.

Fleet context: master record of the whole 2026-12-10 consolidation sweep is home-ops serena memory `branch-pr-consolidation-2026-12-10`.
