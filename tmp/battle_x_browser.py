"""Battle test part 2: browser-side surfaces + production pod health."""
import json, urllib.request, websocket, time, subprocess

BASE = 'http://192.168.1.23:9229'
ok = {'cdp': False, 'x_ads_manager': '?', 'tiktok_biz': '?', 'pod': '?'}

try:
    tabs = json.loads(urllib.request.urlopen(BASE + '/json/list', timeout=8).read())
    ok['cdp'] = True
    print('cdp: UP, tabs:', len(tabs))
except Exception as e:
    print('cdp: DEAD', str(e)[:60])
    raise SystemExit(1)

def connect_ws(url_substr):
    tabs = json.loads(urllib.request.urlopen(BASE + '/json/list', timeout=8).read())
    cand = [t for t in tabs if url_substr in (t.get('url') or '') and t.get('type') == 'page']
    if not cand:
        return None, None
    tt = cand[0]
    for a in range(3):
        try:
            return websocket.create_connection(tt['webSocketDebuggerUrl'], timeout=15, suppress_origin=True), tt
        except Exception:
            time.sleep(2)
    return None, tt

def make_ev(ws):
    mid = [0]
    def ev(expr):
        mid[0] += 1
        ws.send(json.dumps({'id': mid[0], 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get('id') == mid[0]:
                return m.get('result', {}).get('result', {}).get('value')
    return ev

# --- X ads manager: navigate and verify we're past onboarding
ws, tt = connect_ws('ads.x.com')
if ws:
    ev = make_ev(ws)
    mid = [0]
    def send(method, params=None):
        mid[0] += 1
        ws.send(json.dumps({'id': mid[0], 'method': method, 'params': params or {}}))
        while True:
            m = json.loads(ws.recv())
            if m.get('id') == mid[0]:
                return m
    send('Page.navigate', {'url': 'https://ads.x.com/manager/18ce55z35jm'})
    time.sleep(7)
    u = ev('location.href') or ''
    body = (ev('document.body?document.body.innerText.slice(0,300):""') or '')
    print('x-ads url:', u[:100])
    if 'onboarding' in u:
        print('x-ads-manager: STILL ONBOARDING (incomplete)')
    elif 'ads.x.com/manager' in u:
        print('x-ads-manager: LIVE — account accessible')
    else:
        print('x-ads-manager: unexpected redirect:', u[:80])
    print('  body-head:', body[:120].replace(chr(10), ' | '))
    ws.close()
else:
    print('x-ads tab: not found')

# --- TikTok business session: check ads.tiktok.com is authed now
import urllib.parse
def new_tab(url):
    u = BASE + '/json/new?' + urllib.parse.quote(url, safe='')
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, method='PUT'), timeout=10).read())
    except Exception:
        return json.loads(urllib.request.urlopen(u, timeout=10).read())

new_tab('https://ads.tiktok.com/')
time.sleep(8)
ws2, tt2 = connect_ws('ads.tiktok.com')
if ws2:
    ev2 = make_ev(ws2)
    u2 = ev2('location.href') or ''
    print('tiktok-biz url:', u2[:110])
    if 'login' in u2:
        print('tiktok-biz: session NOT persisted (login wall)')
    else:
        print('tiktok-biz: AUTHED (no login redirect)')
    print('  body-head:', (ev2('document.body?document.body.innerText.slice(0,150):""') or '').replace(chr(10), ' | ')[:150])
    ws2.close()
else:
    print('tiktok-biz: tab failed')

# --- production pod health
p = subprocess.run(['ssh', 'tbaltzakis@omv',
    'sudo k3s kubectl -n cloudless get pods -l app=cloudless-app --no-headers 2>/dev/null | head -2'],
    capture_output=True, timeout=40)
print('pod:', p.stdout.decode().strip().replace(chr(10), ' / ')[:150])
