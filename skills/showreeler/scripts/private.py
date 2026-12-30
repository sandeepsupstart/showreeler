"""private.py <project>           looks for private text on every page the demo visits, BEFORE filming, and suggests what to hide
   private.py <project> --apply   adds what is left in private.json to demo.json (delete the entries that are fine first)
Finds emails, phone and card numbers, bank numbers, addresses, keys, and likely names. It can miss things: look at the pages too."""
import glob
from common import *
from look import Looker
SURE = {
    'email': r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}',
    'key or token': r'\b(?:sk|pk|rk)[-_](?:live|test|ant|proj)?[-_]?[A-Za-z0-9_-]{16,}|\bAKIA[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}|\bxox[abprs]-[\w-]{10,}|\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]*',
    'card number': r'\b(?:\d[ -]?){12,18}\d\b',
    'bank number': r'\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b',
    'US social security': r'\b\d{3}-\d{2}-\d{4}\b',
    'phone': r'(?<![\w.])(?:\+\d{1,3}[ .-]?(?:\(?\d{1,5}\)?[ .-]?){2,5}\d{2,4}|\(\d{3}\) ?\d{3}[ .-]\d{4}|\d{3}[.-]\d{3}[.-]\d{4})(?![\w])',
    'internet address': r'\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b',
}
MAYBE = {'street address': r'\b\d{1,5} (?:[A-Z][a-z]+ ){1,3}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Boulevard|Blvd|Court|Way|Place|Square)\b'}
STAND = {'email': 'name@example.com', 'phone': '+1 555 0100', 'internet address': '192.0.2.1', 'street address': '1 Example Street'}
PEOPLE = ['Alex Morgan', 'Sam Rivera', 'Jo Bennett', 'Kim Larsen', 'Robin Patel', 'Chris Novak', 'Dana Wells', 'Lee Santos']
def luhn(x):
    n = [int(c) for c in x if c.isdigit()][::-1]; return sum(n[::2]) + sum(sum(divmod(2 * k, 10)) for k in n[1::2])
def sure(text):
    """[(kind, text)] that are private whatever the product is."""
    out = []
    for k, r in SURE.items():
        for m in re.finditer(r, text):
            if k == 'card number' and (luhn(m[0]) % 10 or len(set(m[0])) < 4): continue
            if k == 'email' and re.search(r'@example\.(com|org|net)$', m[0]): continue
            if k == 'internet address' and re.match(r'(127\.|0\.0|192\.0\.2\.)', m[0]): continue
            if not any(m[0] in x for _, x in out): out.append((k, m[0]))
    return out
TITLE = r"[A-Z][a-zà-ÿ'’]+(?:-[A-Z][a-zà-ÿ]+)?"
ROLE = r'(?i:owner|name|contact|assignee|assigned to|manager|created by|updated by|approved by|reviewer|author|user|customer|client|patient|employee|attn|from|to|by|dear|hi|hello|mr|mrs|ms|dr)'
def runs(x): return re.findall(rf'(?<![\w@])({TITLE}(?: [A-Z]\.)?(?: {TITLE}){{1,2}})(?![\w@])', x)
def main():
    d = project(); pv = d.setdefault('privacy', {}); own = [b for _, b in pv.get('replace', [])] + pv.get('fine', []); J = 'private.json'
    if '--apply' in sys.argv:
        A = read(J) or sys.exit('run private.py first'); n = 0
        for x in A:
            if x.get('hide') not in ('replace', 'blur'): sys.exit(f'"hide" must be replace or blur: {x["text"]}')
            r = r'(?<!\w)' + re.escape(x['text']).replace(r'\ ', ' ') + r'(?!\w)'; e = [r, x['with']] if x['hide'] == 'replace' else r; q = pv.setdefault(x['hide'], [])
            if e not in q: q.append(e); n += 1
        write('demo.json', d); os.remove(J); sys.exit(print(f'{n} entries added to demo.json. Run private.py again to check.'))
    if any('steps' in s for s in shots(d)):
        for f in glob.glob('out/scan/*'): os.remove(f)
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film.py'), os.getcwd(), '--scan', *(['--cdp', sys.argv[sys.argv.index('--cdp') + 1]] if '--cdp' in sys.argv else [])])
        if r.returncode: print('LOOK: some shots were not walked through to the end, so their pages were not all read')
    P = read('out/scan/pages.json', []); look = Looker(); blurred = set(); F = {}
    def add(kind, text, where, sureness):
        text = text.strip(' .,;:'); low = text.lower()
        if len(text) < 3 or any(o and (low in o.lower() or o.lower() in low) for o in own) or any(re.search(b, text, re.I) for b in pv.get('blur', [])): return
        f = F.setdefault(low, dict(kind=kind, text=text, sure=sureness, seen=[]));
        if where not in f['seen']: f['seen'].append(where)
    for s in shots(d):   # recordings and pages of slides are pictures: read them too
        if 'image' in s: P.append(dict(shot=s['id'], text='', picture=s['image']))
        if 'clip' in s:
            c = s['clip']; os.makedirs('out/scan', exist_ok=True); t = c['start']
            while t < c['end']:
                p = f"out/scan/{s['id']}-{t:.0f}s.jpg"; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', c['file'], '-frames:v', '1', '-q:v', '3', p]); t += 2
                if os.path.exists(p): P.append(dict(shot=s['id'], text='', picture=p))
    try: import spacy; nlp = spacy.load('en_core_web_sm')
    except Exception: nlp = None; print('LOOK: the name finder is not installed, so names were not looked for')
    names = {}
    for p in P:
        L = p['text'].split('\n'); blurred |= {x[1:].strip().lower() for x in L if x.startswith('\0')}; L = [x.strip() for x in L if x.strip() and not x.startswith('\0')]
        page = ' '.join(L).lower(); extra = [x for l in look(p['picture']) if re.sub(r'\W', '', l.raw.lower()) not in re.sub(r'\W', '', page) for x in [l.tidy] + ([l.raw] if not sure(l.tidy) and sure(l.raw) else [])] if os.path.exists(p['picture']) else []
        for x in dict.fromkeys(L + extra):
            if x.lower() in blurred: continue
            for k, t in sure(x): add(k, t, p['shot'], True)
            for k, r in MAYBE.items():
                for m in re.finditer(r, x): add(k, m[0], p['shot'], False)
            if len(x) < 300: names.setdefault(x, []).append(p['shot'])
    if nlp:
        own += [d['title'], *[s['title'] for s in d['sections']]]
        for x, at in names.items():
            for m in re.findall(rf'\b{ROLE}\b[.:,]? ({TITLE} {TITLE})(?![\w@])', x): [add('name', m, w, False) for w in at]
            for t in [x] + [f'{y} called today.' for y in runs(x)]:
                for e in nlp(t).ents:
                    if e.label_ == 'PERSON' and len(e.text.split()) > 1 and e.text.istitle() and e.text in x and not re.search(r'\d', e.text): [add('name', e.text, w, False) for w in at]
                    if e.label_ == 'ORG' and re.search(r'\b(Inc|Ltd|LLC|GmbH|Corp|PLC|Limited|Group|Bank|Hospital|University|Pvt)\b', e.text) and e.text in x: [add('company', e.text, w, False) for w in at]
    out = sorted(F.values(), key=lambda f: (not f['sure'], f['kind'], f['text'])); who = iter(PEOPLE * 50)
    for f in out:
        f['hide'] = 'replace' if f['kind'] in STAND or f['kind'] == 'name' else 'blur'
        if f['hide'] == 'replace': f['with'] = STAND.get(f['kind']) or next(who)
        print(f"{'FOUND' if f['sure'] else 'MAYBE'} {f['kind']:18} {f['text'][:60]:60} shots {', '.join(f['seen'][:5])}  -> {f['hide']} {f.get('with', '')}")
    if not out: print(f'Nothing found in {len(P)} pictures of the pages. Look at out/scan yourself too: photos, logos and unusual names are not recognised.'); return
    write(J, out); print(f'\n{len(out)} to decide on, in {os.path.abspath(J)}. Show the user, delete what is fine to show, then run again with --apply.')
if __name__ == '__main__': main()
