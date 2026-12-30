"""walkthrough.py <project>: makes out/<name>-walkthrough.html, one file people click through themselves. It opens in any browser, needs no server and loads nothing from the internet."""
import base64, io
from steps import *
d = project(); B = {**dict(background='#0E1320', panel='#1A2236', text='#F4F6FB', muted='#A9B4CC', accent='#4C8DFF'), **{k: v for k, v in d.get('brand', {}).items() if v}}; S = []
def pic(p):
    if p.width > 1600: p = p.resize((1600, round(p.height * 1600 / p.width)), Image.LANCZOS)
    b = io.BytesIO(); p.save(b, 'jpeg', quality=82); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
for g in collect(d):
    for i, s in enumerate(g['steps']): S.append(dict(title=g['title'], intro=g['intro'] if i == 0 else '', text=s['text'], rect=s['rect'], click=s['kind'] == 'click', w=s['picture'].width, h=s['picture'].height, pic=pic(s['picture'])))
if not S: sys.exit('nothing to show: the demo has no filmed steps')
data = json.dumps(dict(title=d.get('guide_title') or d['title'], url=B.get('url', ''), steps=S), ensure_ascii=False).replace('<', '\\u003c')
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'walkthrough.html'), encoding='utf-8').read()
for k in ('background', 'panel', 'text', 'muted', 'accent'): page = page.replace(f'__{k}__', B[k])
f = f'out/{filename(d)}-walkthrough.html'; open(f, 'w', encoding='utf-8').write(page.replace('__lang__', language(d)).replace('__DATA__', data))
print(f'{len(S)} steps, {os.path.getsize(f) / 1e6:.1f} MB: {os.path.abspath(f)}')
