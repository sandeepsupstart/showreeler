"""timeline.py <project>: turns the recorded lines into exact shot lengths. The voice sets the pace, so run this before filming.
Running it again after filming changes the lengths. To swap the voice under a finished picture, do NOT run it: run voice.py, mix.py, check.py."""
from common import *
LEAD, GAP, PAD, CARD = .6, .5, 1.2, 2.5
d = project(); R = read('voice/lines.json') or sys.exit('run voice.py first'); T = []; start = 0
def cue(L, c):
    """Second at which the narration reaches these words: as heard, or estimated from the place in the script."""
    q = words(c)
    for l in L:
        W = [(x, w[1]) for w in R[l['id']]['words'] for x in words(w[0])]
        for i in range(len(W)):
            if [x for x, _ in W[i:i + len(q)]] == q: return l['at'] + W[i][1]
    for l in L:
        W = words(l['text'])
        for i in range(len(W)):
            if W[i:i + len(q)] == q: return l['at'] + l['dur'] * i / len(W)
    sys.exit(f'cue not found: {c}')
for n, sec in enumerate(d['sections'], 1):
    head = 0 if n == 1 else round(CARD * FPS); t = head; out = []
    for s in sec['shots']:
        at = LEAD; L = []
        for k, x in lines(s):
            if R.get(k, {}).get('text') != x: sys.exit(f'{k} has changed since it was recorded: run voice.py')
            L.append(dict(id=k, at=round(at, 3), dur=R[k]['dur'], text=x)); at += R[k]['dur'] + GAP
        c = s.get('clip'); need = (c['end'] - c['start']) / c.get('fastest', 1.4) if c else 0   # a recording may run a little faster, not much
        dur = round(max(at - GAP + PAD if L else 3 if not c else need, s.get('min_seconds', 0), need) * FPS)
        o = dict(id=s['id'], **{'from': t}, dur=dur, callout=s.get('callout', ''), badge=s.get('badge', ''), lines=L)
        if s.get('card'):
            q = json.loads(json.dumps(s['card']))
            for k, i in enumerate(q.get('items', [])): i['at'] = max(0, round(((cue(L, i['cue']) - .15) if i.get('cue') else .5 + k * .5) * FPS))
            o['card'] = q
        elif c or s.get('image'):
            o.update({'clip': c} if c else {'image': s['image']}); o['hide'] = s.get('hide'); o['focus'] = [dict(k, at=max(0, cue(L, k['at']) - .3) if isinstance(k.get('at'), str) else k.get('at', 0)) for k in s.get('focus', [])]
        else: o['steps'] = [dict(k, at=max(0, cue(L, k['at']) - .3)) if isinstance(k.get('at'), str) else k for k in s['steps']]
        out.append(o); t += dur
    T.append(dict(idx=n, title=sec['title'], head=head, start=start, dur=t, shots=out)); start += t
write('media/timeline.json', dict(title=d['title'], brand=d.get('brand', {}), total=start, count=len(T), sections=T))
print(f'{start / FPS / 60:.2f} min, {sum(len(s["shots"]) for s in T)} shots')
