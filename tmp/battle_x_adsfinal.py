import json, urllib.request, urllib.parse, websocket, time
BASE = 'http://192.168.1.23:9229'

def new_tab(url):
    u = BASE + '/json/new?' + urllib.parse.quote(url, safe='')
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, method='PUT'), timeout=10).read())
    except Exception:
        return json.loads(urllib.request.urlopen(u, timeout=10).read())

new_tab('https://ads.x.com/manager/18ce55z35jm/campaigns')
time.sleep(9)
tabs = json.loads(urllib.request.urlopen(BASE + '/json/list', timeout=8).read())
cand = [t for t in tabs if 'ads.x.com' in (t.get('url') or '') and t.get('type') == 'page']
if not cand:
    print('tab-missing')
    raise SystemExit(1)
tt = cand[0]
print('final-url:', tt['url'][:120])
ws = None
for a in range(3):
    try:
        ws = websocket.create_connection(tt['webSocketDebuggerUrl'], timeout=15, suppress_origin=True)
        break
    except Exception:
        time.sleep(2)
if not ws:
    print('ws-fail'); raise SystemExit(1)
mid = [0]
def ev(expr):
    mid[0] += 1
    ws.send(json.dumps({'id': mid[0], 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == mid[0]:
            return m.get('result', {}).get('result', {}).get('value')
print('title:', ev('document.title'))
body = (ev('document.body?document.body.innerText.slice(0,400):""') or '')
print('body:', body[:350].replace(chr(10), ' | '))
if 'onboarding' in tt['url'] or 'Set up your account' in body:
    print('VERDICT: onboarding-incomplete')
elif 'Sign in' in body[:200] or 'log in' in body[:200].lower():
    print('VERDICT: login-wall')
elif 'campaign' in body.lower() or 'Ads Manager' in body:
    print('VERDICT: manager-live')
else:
    print('VERDICT: unclear')
ws.close()
