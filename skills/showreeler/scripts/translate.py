"""translate.py <project> <language>                    writes languages/<language>/words.json: every phrase of the demo, to be translated
   translate.py <project> <language> --apply [--voice V]  builds languages/<language>/demo.json from it, ready for voice, timing, filming and rendering
Languages with a voice: en, en-GB, es, fr, hi, it, pt, ja, zh."""
import copy
from common import *
VOICE = dict(a='am_fenrir', b='bf_emma', e='ef_dora', f='ff_siwis', h='hf_alpha', i='if_sara', p='pf_dora', j='jf_alpha', z='zf_xiaobei')
CODE = {'en': 'a', 'en-GB': 'b', 'es': 'e', 'fr': 'f', 'hi': 'h', 'it': 'i', 'pt': 'p', 'ja': 'j', 'zh': 'z'}
LOCALE = dict(en='en-US', es='es-ES', fr='fr-FR', hi='hi-IN', it='it-IT', pt='pt-BR', ja='ja-JP', zh='zh-CN')
def spots(d):
    """[(where, holder, key, kind)] for every phrase someone sees or hears."""
    out = []
    def add(where, o, k, kind='seen'):
        if isinstance(o.get(k) if isinstance(o, dict) else o[k], str) and (o[k] or '').strip(): out.append((where, o, k, kind))
    for k in ('title', 'guide_title', 'guide_intro'): add(k, d, k)
    for n, q in enumerate(d['sections'], 1):
        add(f'part {n} title', q, 'title')
        for s in q['shots']:
            i = s['id']; say = s.get('say')
            if isinstance(say, list): [add(f'{i} say {k + 1}', say, k, 'spoken') for k in range(len(say))]
            else: add(f'{i} say', s, 'say', 'spoken')
            for k in ('callout', 'badge', 'guide'): add(f'{i} {k}', s, k)
            c = s.get('card') or {}
            for k in c:
                if k != 'type' and isinstance(c[k], str): add(f'{i} card {k}', c, k)
            for m, x in enumerate(c.get('items', []), 1):
                if isinstance(x, str): add(f'{i} card item {m}', c['items'], m - 1); continue
                for k in x: add(f'{i} card item {m} {k}', x, k, 'cue' if k == 'cue' else 'seen')
            for m, x in enumerate((s.get('steps') or []) + (s.get('focus') or []), 1):
                add(f'{i} step {m} at', x, 'at', 'cue'); add(f'{i} step {m} guide', x, 'guide')
                for k in ('click', 'hover', 'scroll_to', 'zoom', 'look', 'type'):
                    if k in x: add(f'{i} step {m} {k}', x, k, 'screen')
    return out
HELP = {'spoken': 'said aloud: natural speech, about as long as the original', 'seen': 'shown on screen or in the guide: short', 'cue': 'must be words copied exactly from the translated narration of the same shot', 'screen': 'a name on the product\'s own screen: leave "to" as it is unless the product itself is shown in this language'}
def main():
    d = project(); lang = sys.argv[2] if len(sys.argv) > 2 else sys.exit(__doc__); here = f'languages/{lang}'; J = f'{here}/words.json'
    if lang not in CODE: sys.exit(f'there is a voice for {", ".join(CODE)} only. See references/voice.md for other languages')
    S = spots(d)
    if '--apply' not in sys.argv:
        old = {(x['where'], x['from']): x['to'] for x in read(J, {}).get('words', [])}; os.makedirs(here, exist_ok=True)
        W = [dict(where=w, kind=k, **{'from': o[key], 'to': old.get((w, o[key]), o[key] if k == 'screen' else '')}) for w, o, key, k in S]; write(J, dict(kinds=HELP, words=W))
        todo = sum(not x['to'] for x in W); print(f'{len(W)} phrases, {todo} to translate, in {os.path.abspath(J)}. Fill in every "to", then run again with --apply.'); return
    W = {(x['where'], x['from']): x['to'] for x in (read(J) or sys.exit(f'run translate.py {sys.argv[1]} {lang} first'))['words']}; new = copy.deepcopy(d); bad = []
    for w, o, k, kind in spots(new):
        to = W.get((w, o[k]))
        if to is None: bad.append(f'{w}: changed in the original since: run translate.py again without --apply')
        elif not to.strip(): bad.append(f'{w}: not translated')
        else: o[k] = to
    for s in shots(new):
        said = words(' '.join(x for _, x in lines(s)))
        for c in [k['at'] for k in (s.get('steps') or []) + (s.get('focus') or []) if isinstance(k.get('at'), str)] + [x['cue'] for x in (s.get('card') or {}).get('items', []) if isinstance(x, dict) and x.get('cue')]:
            q = words(c)
            if not any(said[i:i + len(q)] == q for i in range(len(said))): bad.append(f'{s["id"]}: "{c}" is not in its translated narration')
    if bad: sys.exit('\n'.join(bad))
    was = read(f'{here}/demo.json', {}); v = new.setdefault('voice', {}); code = CODE[lang]; to_here = lambda f: f if os.path.isabs(f) else os.path.relpath(f, here)
    if v.get('lang', 'a') != code and v.get('say'): print(f"LOOK: say how these should sound in {lang}, under voice.say in the new demo.json: {', '.join(v['say'])}"); v['say'] = {}
    v.update(lang=code, name=VOICE[code])
    if was.get('voice', {}).get('lang') == code: v.update(was['voice'])   # a voice or pronunciation chosen for this language stays
    if '--voice' in sys.argv[:-1]: v['name'] = sys.argv[sys.argv.index('--voice') + 1]
    new['locale'] = was.get('locale') or LOCALE.get(lang, lang)
    for s in shots(new):
        if s.get('clip'): s['clip']['file'] = to_here(s['clip']['file'])
        if s.get('image'): s['image'] = to_here(s['image'])
    if new.get('brand', {}).get('logo'):
        g = new['brand']['logo']; a = next((x for x in (g, f'media/{g}') if os.path.exists(x)), None)
        if a: import shutil; b = f'{here}/{os.path.relpath(a)}'; os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy(a, b)
    write(f'{here}/demo.json', new)
    for x in ('remotion', '.auth.json'):
        if os.path.exists(x) and not os.path.lexists(f'{here}/{x}'):
            try: os.symlink(os.path.relpath(x, here), f'{here}/{x}')
            except OSError: print(f'LOOK: copy {x} into {here} yourself')
    print(f'{os.path.abspath(here)}/demo.json is ready. Now run plan, voice, timeline, mix, film or footage, render and check on {here}: the words take a different time in each language, so the screens are filmed again to match.')
if __name__ == '__main__': main()
