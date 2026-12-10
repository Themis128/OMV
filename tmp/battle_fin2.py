import subprocess, json, os, base64

sec = subprocess.run(['bash', '-lc', 'ssh tbaltzakis@omv "sudo k3s kubectl -n cloudless get secret cloudless-secrets -o json" 2>/dev/null'],
                     capture_output=True, timeout=60).stdout.decode()
data = json.loads(sec)['data']
exports = ''
for k in ['CF_ACCOUNT_ID', 'CLOUDFLARE_ACCOUNT_ID', 'CLOUDFLARE_API_TOKEN', 'CLOUDFLARE_D1_DATABASE_ID', 'AUTH_DB_NAME']:
    if k in data:
        exports += f'export {k}={base64.b64decode(data[k]).decode()}\n'

script = exports + '''
cd /home/tbaltzakis/cloudless.gr
mkdir -p tmp-battle
echo 'const m = await import("../src/lib/reports");const r = await m.createReport({clientName:"BattleD1",dateStart:"2026-11-01",dateEnd:"2026-11-30",includeSections:["pipeline"]} as never);await m.updateReport(r.id,{status:"ready",sections:[{id:"p",title:"P",data:{totalDeals:7}}]});console.log("WROTE",r.id);' > tmp-battle/w.mts
echo 'const m = await import("../src/lib/reports");const id=process.argv[2];const all=await m.listReports();const f=all.find(x=>x.id===id);console.log("RESULT:",f?"SURVIVED":"LOST","| store-total:",all.length);if(f){await m.deleteReport(id);console.log("cleanup:deleted")}process.exit(f?0:1);' > tmp-battle/r.mts
OUT=$(timeout 90 node_modules/.bin/tsx tmp-battle/w.mts 2>/dev/null)
echo "A: $OUT" | tail -c 150
RID=$(echo "$OUT" | grep -oE 'report_[a-z0-9-]+' | head -1)
echo "rid: $RID"
if [ -n "$RID" ]; then
  timeout 90 node_modules/.bin/tsx tmp-battle/r.mts "$RID" 2>/dev/null | tail -2
fi
rm -rf tmp-battle
'''
open('/tmp/battle_run.sh', 'w').write(script)
p = subprocess.run(['bash', '/tmp/battle_run.sh'], capture_output=True, timeout=220)
print(p.stdout.decode()[-500:])
print('err:', p.stderr.decode()[-100:])
subprocess.run(['bash', '-lc', 'rm -f /tmp/battle_run.sh'], capture_output=True, timeout=10)
