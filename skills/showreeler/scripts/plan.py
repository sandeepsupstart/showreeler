"""plan.py <project>: checks demo.json and writes SCRIPT.md and SHOTLIST.csv to approve before anything is recorded."""
import csv
from common import *
d = project(); bad = []; ids = set(); t = 0; md = [f"# {d['title']}\n"]; rows = []
STEPS = {'goto', 'click', 'hover', 'scroll', 'scroll_to', 'zoom', 'zoom_out', 'type', 'press', 'wait'}
CARDS = {'title', 'list', 'steps', 'pairs', 'flow', 'end'}
voiced = read('voice/lines.json', {})
for n, sec in enumerate(d['sections'], 1):
    a = t; t += 2.5 if n > 1 else 0   # the part card
    md.append(f"\n## {n}. {sec['title']}\n")
    for s in sec['shots']:
        i = s.get('id'); L = lines(s) if i else []
        if not i or not re.fullmatch(r'[\w.]+', i): bad.append(f'shot without a usable id: {i}'); continue
        if i in ids: bad.append(f'{i}: id used twice')
        ids.add(i); text = ' '.join(x for _, x in L); W = words(text)
        if sum(s.get(k) is not None for k in ('steps', 'card', 'clip', 'image')) != 1: bad.append(f'{i}: needs exactly one of steps, card, clip or image')
        for f in [s['clip'].get('file')] if s.get('clip') else [s['image']] if s.get('image') else []:
            if not f or not os.path.exists(f): bad.append(f'{i}: no such file: {f}')
        if s.get('clip') and not 0 <= s['clip'].get('start', -1) < s['clip'].get('end', 0): bad.append(f'{i}: clip needs start and end in seconds')
        if s.get('card') and s['card'].get('type') not in CARDS: bad.append(f"{i}: card type must be one of {sorted(CARDS)}")
        for k in s.get('steps') or []:
            if len(STEPS & set(k)) != 1: bad.append(f'{i}: each step needs exactly one of {sorted(STEPS)}: {k}')
        for c in [k['at'] for k in (s.get('steps') or []) + s.get('focus', []) if isinstance(k.get('at'), str)] + [x['cue'] for x in (s.get('card') or {}).get('items', []) if x.get('cue')]:
            q = words(c)
            if not any(W[j:j + len(q)] == q for j in range(len(W))): bad.append(f'{i}: cue "{c}" is not in the narration')
        dur = max(s.get('min_seconds', 0), 1.8 + sum(voiced[k]['dur'] if k in voiced else sum(.45 if re.match(CJK, w) else 1 for w in words(x)) / 2.5 for k, x in L) + .5 * max(0, len(L) - 1))
        what = f"Card: {s['card'].get('title', '')}" if s.get('card') else f"Recording: {s['clip'].get('file')} {s['clip'].get('start')} to {s['clip'].get('end')} s" if s.get('clip') else f"Page: {s['image']}" if s.get('image') else '; '.join(' '.join(f'{k} {v}' for k, v in x.items() if k in STEPS) for x in s.get('steps') or [])
        clock = f'{int(t // 60):02d}:{int(t % 60):02d}'
        md.append(f"**{i}** ({clock}, {dur:.0f} s) {what}  \n*On screen:* {s.get('callout', '')}\n\n> {text}\n")
        rows.append([i, clock, round(dur), sec['title'], what, s.get('callout', ''), text]); t += dur
    print(f"{n:2}. {sec['title'][:50]:50} {t - a:5.0f} s")
open('SCRIPT.md', 'w', encoding='utf-8').write('\n'.join(md))
with open('SHOTLIST.csv', 'w', newline='', encoding='utf-8') as f: csv.writer(f).writerows([['Shot', 'Start', 'Seconds', 'Section', 'Picture', 'Callout', 'Narration'], *rows])
print(f'about {t / 60:.1f} min, {len(rows)} shots. Wrote SCRIPT.md and SHOTLIST.csv')
if bad: sys.exit('FIX:\n  ' + '\n  '.join(bad))
