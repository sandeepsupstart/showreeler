"""film.py <project> --login            opens a window for the USER to sign in; close the window when done
   film.py <project> [shot-id ...]    films shots without taking over the screen (all of them if none are named)
   film.py <project> --scan           walks through the steps without filming, keeping what each page says for private.py
   --cdp http://127.0.0.1:9222        uses a Chrome the user started and signed in to, when a product refuses the login window
One picture per frame: the pointer and scrolling are placed exactly, so motion stays smooth however slow the machine is."""
import argparse, base64, stat
from playwright.sync_api import sync_playwright, Error
from common import *
d = project(); ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('shots', nargs='*'); ap.add_argument('--login', action='store_true'); ap.add_argument('--cdp'); ap.add_argument('--scan', action='store_true'); A = ap.parse_args()
VW, VH = d.get('viewport', [1440, 810]); BASE = d.get('base_url', '').rstrip('/'); pv = d.get('privacy', {}); AUTH = '.auth.json'
cfg = dict(replace=pv.get('replace', []), blur=pv.get('blur', []), accent=d.get('brand', {}).get('accent', '#4C8DFF'))
JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.js'), encoding='utf-8').read().replace('__CFG__', json.dumps(cfg))
# Buttons that can act at once. A step may pass "allow": true only after the user has agreed to that very action.
ACTS = re.compile(r'\b(approve|accept|reject|send|share|invite|delete|remove|archive|publish|submit|save|confirm|pay|buy|order|purchase|subscribe|upgrade|cancel|generate|run|deploy|create|add|import|export|sync|connect|disconnect|revoke|reset|log ?out|sign ?out)\b', re.I)
FAILED = re.compile('|'.join([r"couldn.t load|could not load|failed to load|something went wrong|internal server error|page not found|check your connection|sign in to continue"] + pv.get('failed', [])), re.I)
ease = lambda t: 4 * t ** 3 if t < .5 else 1 - (2 - 2 * t) ** 3 / 2

class Shot:
    def __init__(s, page, need, out):
        s.p, s.need, s.n, s.x, s.y, s.zooms, s.marks, s.last, s.still = page, need, 0, VW * .55, VH * .5, [], [], None, 99
        s.cdp = page.context.new_cdp_session(page)
        s.ff = None if A.scan else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-g', '15', '-pix_fmt', 'yuv420p', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', out], stdin=subprocess.PIPE)
    def js(s, f, *a): return s.p.evaluate(f, list(a))
    def frame(s, moving=True, press=0):
        if A.scan: s.n += 1; return
        s.still = 0 if moving else s.still + 1
        if s.last is None or moving or s.still % 6 == 0:
            for _ in range(3):
                try:
                    s.js('a=>window.__demo.frame(...a)', s.x, s.y, press)
                    s.last = base64.b64decode(s.cdp.send('Page.captureScreenshot', dict(format='jpeg', quality=93))['data']); break
                except Error: s.p.wait_for_timeout(300)   # the page was changing
            else: raise RuntimeError('could not take a picture of the page')
        s.ff.stdin.write(s.last); s.n += 1
    def hold(s, sec, moving=False):
        for _ in range(round(sec * FPS)): s.frame(moving)
    def settle(s):
        """Loading happens off camera."""
        s.p.wait_for_timeout(500)
        try: s.p.wait_for_load_state('networkidle', timeout=6000)
        except Error: pass
        if re.search(r'/(log-?in|sign-?in|auth)\b', s.p.url, re.I) and not d.get('films_login'): raise RuntimeError(f'signed out: the page went to {s.p.url.split("?")[0]}')
        s.last = None
    def find(s, t, nth=0, press=False):
        if re.match(r'(css|xpath|role|text|id|data-testid)=', t): c = [s.p.locator(t)]
        else:
            c = [s.p.get_by_role(r, name=t, exact=e) for e in (True, False) for r in ('button', 'link', 'tab', 'menuitem')] if press else []
            c += [s.p.get_by_text(t, exact=True), s.p.get_by_text(t), s.p.get_by_label(t), s.p.get_by_placeholder(t)]
        for _ in range(25):
            for l in c:
                v = [l.nth(i) for i in range(min(l.count(), 40)) if l.nth(i).is_visible()]
                if len(v) > nth: return v[nth]
            s.p.wait_for_timeout(200)
        raise RuntimeError(f'not found on the page: {t}')
    def scroll(s, dy, sec=None):
        a, m = s.js('a=>window.__demo.grab(...a)', VW * .6, VH * .5); b = max(0, min(m, a + dy)); n = round((sec or max(.7, min(2.2, abs(b - a) / 450))) * FPS)
        if abs(b - a) > 2:
            for i in range(1, n + 1): s.js('a=>window.__demo.scroll(a[0])', a + (b - a) * ease(i / n)); s.frame()
    def go(s, e, sec=.75, below=False):
        b = e.bounding_box()
        if b['y'] < 70 or b['y'] + min(b['height'], VH / 2) > VH - 30: s.scroll(b['y'] - VH * .3); b = e.bounding_box()
        if b['y'] < 0 or b['y'] > VH - 5: e.scroll_into_view_if_needed(); b = e.bounding_box()   # inside another scrolling area
        x0, y0, x1, y1 = s.x, s.y, b['x'] + min(b['width'] / 2, 120), b['y'] + (b['height'] + 14 if below else min(b['height'] / 2, 40)); n = round(sec * FPS)
        for i in range(1, n + 1): t = ease(i / n); s.x, s.y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; s.p.mouse.move(s.x, s.y); s.frame()
    def guard(s, k):
        h = s.js('a=>window.__demo.hit(...a)', s.x, s.y)
        name = h['text'] or h['label']
        if (h.get('submit') or h.get('toggle') or (h.get('button') and not name) or ACTS.search(h['text']) or ACTS.search(h['label'])) and not k.get('allow'): raise RuntimeError(f'refused to press "{name or "a button with no name"}": it may change something. Ask the user; if they agree, add "allow": true to this step')
    def mark(s, kind, e, at, k):
        """Remembers what a step pointed at: guides, walkthroughs and tall videos are made from this."""
        b = e.bounding_box() if e else None; label = '' if not e else (e.evaluate('e=>(e.innerText||e.getAttribute("aria-label")||e.placeholder||(e.labels&&e.labels[0]?e.labels[0].innerText:"")||"").trim().split("\\n")[0].slice(0,70)'))
        s.marks.append(dict(kind=kind, at=at, still=max(0, s.n - 1), label=label, rect=[round(b[x]) for x in ('x', 'y', 'width', 'height')] if b else None, x=round(s.x), y=round(s.y), step=s.step))
    def press(s):
        for i in range(10):
            if i == 3: s.p.mouse.click(s.x, s.y)
            s.frame(True, (i + 1) / 10)
    def do(s, k):
        if isinstance(k.get('at'), (int, float)):
            while s.n / FPS < k['at']: s.frame(False)
        if 'goto' in k:
            if k['goto'] != 'stay': s.p.goto(k['goto'] if '://' in k['goto'] else BASE + k['goto'], wait_until='load')
            s.settle(); s.mark('open', None, s.n, k); s.marks[-1]['still'] = s.n + 6
        elif 'click' in k: a, e = s.n, s.find(k['click'], k.get('nth', 0), True); s.go(e); s.mark('click', e, a, k); s.guard(k); s.press(); s.settle(); s.hold(.4)
        elif 'hover' in k: a, e = s.n, s.find(k['hover'], k.get('nth', 0)); s.go(e); s.mark('look', e, a, k)
        elif 'scroll' in k: s.scroll(k['scroll'], k.get('seconds'))
        elif 'scroll_to' in k: a, e = s.n, s.find(k['scroll_to'], k.get('nth', 0)); s.scroll(e.bounding_box()['y'] - VH * .2, k.get('seconds')); s.mark('scroll', e, a, k)
        elif 'zoom' in k: e = s.find(k['zoom'], k.get('nth', 0)); s.go(e, below=True); s.zooms.append(dict(at=s.n, rect=e.evaluate('e=>window.__demo.box(e)'))); s.mark('look', e, s.n, k)
        elif 'zoom_out' in k: s.zooms.append(dict(at=s.n, rect=None))
        elif 'type' in k:
            a, e = s.n, s.find(k['into']) if k.get('into') else None
            if e: s.go(e); s.guard(k); s.p.mouse.click(s.x, s.y)
            if re.search(r'[\r\n]', k['type']): raise RuntimeError('refused to type a line break: it may submit something. Use a press step')
            for ch in k['type']: s.p.keyboard.type(ch); s.frame(); s.frame()
            if e: s.mark('type', e, a, k)
        elif 'press' in k:
            if re.search('enter|return|space|^ $', k['press'], re.I) and not k.get('allow'): raise RuntimeError('refused to press this key: it may submit something. Ask the user; if they agree, add "allow": true')
            s.p.keyboard.press(k['press']); s.settle()
        s.hold(k.get('wait', .5 if 'goto' not in k else 0))

with sync_playwright() as pw:
    def launch(headless):
        for ch in ('chrome', None):
            try: return pw.chromium.launch(headless=headless, channel=ch)
            except Error as e: err = e
        raise err
    if A.login:
        os.umask(0o077)   # the sign-in file is readable by its owner only
        b = launch(False); c = b.new_context(viewport=dict(width=VW, height=VH)); p = c.new_page(); p.goto(BASE or 'about:blank'); print('Sign in, then close the window.', flush=True)
        while c.pages:
            try: write(AUTH, c.storage_state(indexed_db=True)); os.chmod(AUTH, stat.S_IRUSR | stat.S_IWUSR); c.pages[0].wait_for_timeout(1500)
            except (Error, IndexError): break
        print('Sign-in kept in the project folder. Delete .auth.json when the video is finished.'); sys.exit()
    if A.cdp: b = pw.chromium.connect_over_cdp(A.cdp); c = b.contexts[0]
    else: b = launch(True); c = b.new_context(viewport=dict(width=VW, height=VH), device_scale_factor=2, storage_state=AUTH if os.path.exists(AUTH) else None, color_scheme=d.get('color_scheme', 'light'), locale=d.get('locale'))
    page = c.new_page(); page.add_init_script(JS)
    if d.get('read_only'): page.route('**/*', lambda r: r.continue_() if r.request.method in ('GET', 'HEAD', 'OPTIONS') else (print('  blocked', r.request.method, r.request.url.split('?')[0]), r.abort()))
    if A.cdp: c.new_cdp_session(page).send('Emulation.setDeviceMetricsOverride', dict(width=VW, height=VH, deviceScaleFactor=2, mobile=False))
    page.on('dialog', lambda x: x.dismiss())   # a browser question is always answered "no"
    if A.scan:
        os.makedirs('out/scan', exist_ok=True); W = []; seen = {}; bad = []
        for i, h in enumerate(x for x in shots(d) if 'steps' in x and (not A.shots or x['id'] in A.shots)):
            s = Shot(page, 0, '')
            try:
                if i == 0 and (not h['steps'] or 'goto' not in h['steps'][0]): page.goto(BASE or 'about:blank'); s.settle()
                for j, k in enumerate(h['steps']):
                    s.step = j; s.do({**k, 'at': None, 'wait': 0}); page.wait_for_timeout(150)
                    t = page.evaluate("()=>{const r=[document.title,document.body.innerText];document.querySelectorAll('input:not([type=password]),textarea').forEach(n=>r.push(n.value||n.placeholder||''));document.querySelectorAll('[style*=\"blur(7px)\"]').forEach(n=>{for(const l of (n.innerText||n.value||'').split('\\n'))if(l.trim())r.push('\\u0000'+l)});return r.join('\\n')}")
                    p = f'out/scan/{h["id"]}-{j}.jpg'; page.screenshot(path=p, type='jpeg', quality=90); W.append(dict(shot=h['id'], step=j, text=t, picture=p))
            except (RuntimeError, Error, TypeError) as e: bad.append(h['id']); print(h['id'], 'could not be walked through:', str(e).split('\n')[0])
        write('out/scan/pages.json', W); print(f'{len(W)} moments looked at'); sys.exit(bool(bad))
    T = read('media/timeline.json') or sys.exit('run timeline.py first'); K = read('media/takes.json', {}); bad = []; todo = [s for q in T['sections'] for s in q['shots'] if 'steps' in s and (not A.shots or s['id'] in A.shots)]
    if set(A.shots) - {s['id'] for s in todo}: sys.exit(f"not screen shots: {set(A.shots) - {s['id'] for s in todo}}")
    for i, h in enumerate(todo):
        f = f"media/clips/{h['id']}.mp4"; s = Shot(page, h['dur'], f); err = ''
        try:
            if i == 0 and (not h['steps'] or 'goto' not in h['steps'][0]): page.goto(BASE or 'about:blank'); s.settle()
            for s.step, k in enumerate(h['steps']): s.do(k)
            late = s.n - h['dur']
            while s.n < h['dur'] + 5: s.frame(False)
            m = FAILED.search(page.evaluate('document.body.innerText'))
            if m: err = f'the page shows "{m[0]}"'
            if late > 3: err = f'the steps run {late / FPS:.1f} s longer than the words: cut steps, or set min_seconds and run timeline.py'
        except (RuntimeError, Error, TypeError) as e: err = str(e).split('\n')[0]
        s.ff.stdin.close(); s.ff.wait()
        if s.ff.returncode: err = err or 'ffmpeg failed'
        if err: bad.append(h['id']); K.pop(h['id'], None)
        else: K[h['id']] = dict(clip=f'clips/{h["id"]}.mp4', vw=VW, vh=VH, zooms=s.zooms, marks=s.marks, frames=s.n, plan=filmed_as(d, h))
        write('media/takes.json', K); print(h['id'], f'{s.n / FPS:.1f} s', 'FAILED: ' + err if err else 'ok', flush=True)
    page.close()
    if not A.cdp: b.close()
if bad: sys.exit(f'film again: {" ".join(bad)}')
