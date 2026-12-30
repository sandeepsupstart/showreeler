"""The numbered steps behind guide.py and walkthrough.py: one per thing the demo pointed at, with a picture cut from the finished footage."""
from common import *
from PIL import Image, ImageDraw
SAY = dict(  # click, type, look, open
    en=('Click **{0}**.', 'Type “{1}” in **{0}**.', 'Look at **{0}**.', 'Open the page.'),
    es=('Haz clic en **{0}**.', 'Escribe «{1}» en **{0}**.', 'Fíjate en **{0}**.', 'Abre la página.'),
    fr=('Cliquez sur **{0}**.', 'Saisissez « {1} » dans **{0}**.', 'Regardez **{0}**.', 'Ouvrez la page.'),
    it=('Fai clic su **{0}**.', 'Scrivi «{1}» in **{0}**.', 'Osserva **{0}**.', 'Apri la pagina.'),
    pt=('Clique em **{0}**.', 'Digite “{1}” em **{0}**.', 'Veja **{0}**.', 'Abra a página.'),
    hi=('**{0}** पर क्लिक करें।', '**{0}** में “{1}” लिखें।', '**{0}** देखें।', 'पेज खोलें।'),
    ja=('**{0}** をクリックします。', '**{0}** に「{1}」と入力します。', '**{0}** を確認します。', 'ページを開きます。'),
    zh=('点击**{0}**。', '在**{0}**中输入“{1}”。', '查看**{0}**。', '打开页面。'))
def language(d): return LANG.get(d.get('voice', {}).get('lang', 'a'), 'en')

def picture(clip, n):
    """One frame of a take, by its number."""
    f = f'media/{clip}'; x = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, n - .5) / FPS:.4f}', '-i', f, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout
    if not x: return None
    import io; return Image.open(io.BytesIO(x)).convert('RGB')

def collect(d, everything=False):
    """[{title, intro, steps: [{text, kind, picture, rect (parts of the picture's width and height), ...}]}], one per shot with something to do or see."""
    T = read('media/timeline.json') or sys.exit('run timeline.py first'); K = read('media/takes.json', {}); say = SAY[language(d)]; spec = {s['id']: s for s in shots(d)}; out = []; late = []
    for sec in T['sections']:
        for h in sec['shots']:
            s = spec.get(h['id'], {})
            if h.get('card') or s.get('guide') is False: continue
            k = K.get(h['id'])
            if not k or k.get('plan') != filmed_as(d, {**h, 'steps': h['steps']} if 'steps' in h else h): late.append(h['id']); continue
            asked = s.get('steps', s.get('focus', [])); g = dict(id=h['id'], section=sec['title'], title=h['callout'] or sec['title'], intro=s['guide'] if isinstance(s.get('guide'), str) else ' '.join(l['text'] for l in h['lines']), steps=[])
            M = [m for m in k.get('marks', []) if (asked[m['step']] if m['step'] < len(asked) else {}).get('guide') is not False]
            for m in M:
                a = asked[m['step']] if m['step'] < len(asked) else {}; own = a.get('guide')
                if m['kind'] in ('open', 'scroll') and not own and not everything and any(x['kind'] not in ('open', 'scroll') for x in M): continue
                name = m['label'].rstrip(':.') or (a.get('click') or a.get('into') or a.get('text') or ''); name = '' if re.match(r'(css|xpath|role|id)=', name) else name
                t = own or (say[3] if m['kind'] == 'open' or not name else say[0].format(name) if m['kind'] == 'click' else say[1].format(name, a.get('type', '')) if m['kind'] == 'type' else say[2].format(name))
                r = m.get('rect'); r = [max(0, r[0] / k['vw']), max(0, r[1] / k['vh']), min(1, (r[0] + r[2]) / k['vw']), min(1, (r[1] + r[3]) / k['vh'])] if r else None
                if r and (r[2] <= r[0] or r[3] <= r[1]): r = None
                p = picture(k['clip'], min(m['still'], k['frames'] - 1))
                if p: g['steps'].append(dict(text=t, kind=m['kind'], picture=p, rect=r))
            if g['steps']: out.append(g)
    if late: sys.exit('not filmed, or changed since: ' + ' '.join(late) + '. Run film.py for these first')
    return out

def marked(st, n, accent, width=1600):
    """The step's picture with a box round the place and its number beside it."""
    p = st['picture']; p = p.resize((width, round(p.height * width / p.width)), Image.LANCZOS) if p.width > width else p.copy(); r = st['rect']
    if not r: return p
    q = ImageDraw.Draw(p); W, H = p.size; m = 6; b = [max(3, r[0] * W - m), max(3, r[1] * H - m), min(W - 4, r[2] * W + m), min(H - 4, r[3] * H + m)]; R = round(W / 62)
    q.rounded_rectangle(b, 10, outline=accent, width=max(3, W // 360))
    cx, cy = (b[0] - R * .6 if b[0] > R * 1.7 else b[2] + R * .6), (b[1] - R * .6 if b[1] > R * 1.7 else b[3] + R * .6)   # outside a corner, so it never covers the words
    cx, cy = min(W - R - 2, max(R + 2, cx)), min(H - R - 2, max(R + 2, cy))
    q.ellipse([cx - R, cy - R, cx + R, cy + R], fill=accent, outline='white', width=3)
    from PIL import ImageFont; q.text((cx, cy), str(n), fill='white', anchor='mm', font=ImageFont.load_default(R * 1.15)); return p
