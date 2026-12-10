import subprocess

p = subprocess.run(
    ['bash', '-lc',
     'cd /home/tbaltzakis/cloudless.gr && git fetch origin main fix/client-reports-persistence -q 2>&1 | tail -1'
     '; echo BEHIND-COUNT: $(git rev-list --count origin/fix/client-reports-persistence..origin/main 2>/dev/null)'
     '; echo ===UPDATE===; gh pr update-branch 2580 2>&1 | tail -2'
     '; echo ===STATE===; gh pr view 2580 --json state,mergeStateStatus -c 2>&1'],
    capture_output=True, timeout=120)
print(p.stdout.decode())
print('stderr:', p.stderr.decode()[-200:])
