"""footage.py <project> [shot ...]: prepares "clip" shots (a piece of a recording) and "image" shots (a slide, page or picture).
Fits each to its words, hides the private text listed in demo.json, and finds what to zoom in on. The originals are never changed."""
import cv2
from common import *
from look import Looker as Reader
MAX = 2560
def size(w, h):
    k = min(1, MAX / w, MAX / h); return max(2, round(w * k / 2) * 2), max(2, round(h * k / 2) * 2)
def find(lines, text, nth=0):
    q = re.sub(r'\W', '', text.lower()); hits = []
    for l in lines:
        keep = [i for i, c in enumerate(l.text) if re.match(r'\w', c)]; s = ''.join(l.text[i].lower() for i in keep); j = s.find(q) if q else -1
        if j >= 0: hits.append((len(s) != len(q), l.box[1], l.where(keep[j], keep[j + len(q) - 1] + 1)))   # a line that is exactly these words comes first
    hits.sort(key=lambda h: h[:2]); return hits[nth][2] if nth < len(hits) else None
class Hider:
    def __init__(s, d, shot, k, read):
        p = d.get('privacy', {}); s.read = read; s.fixed = [[v * k for v in r] for r in shot.get('hide') or []]
        s.rules = [(re.compile(loose(a), re.I), b) for a, b in p.get('replace', [])] + [(re.compile(loose(a), re.I), None) for a in p.get('blur', [])]
    def boxes(s, im):
        out = []
        for l in s.read(im) if s.rules else []:
            for n, (r, to) in enumerate(s.rules):
                for a, b in l.matches(r):
                    if to is None:   # whole words
                        while a > 0 and l.text[a - 1] != ' ': a -= 1
                        while b < len(l.text) and l.text[b] != ' ': b += 1
                    x, y, w, h = l.where(a, b); g = h * .08; out.append((n, to, [x - g, y - h * .08, w + 2 * g, h * 1.16]))
        return out
    def paint(s, im, now, then, seen=(), edges=()):
        """now, then: what was found just before and just after this picture. Between them the text may be on the move, so everything it passed is covered, and wherever it can be seen again (seen)"""
        still, move = [], track(im, seen)
        for n, to, r in now:
            near = [q for m, _, q in then if m == n]; same = next((q for q in near if max(abs(a - b) for a, b in zip(q, r)) < r[3] * .25), None)
            if same: still.append((to, r)); continue
            q = min(near, key=lambda q: abs(q[0] - r[0]) + abs(q[1] - r[1]), default=r); a, b = min(r[0], q[0]), min(r[1], q[1]); move.append([a, b, max(r[0] + r[2], q[0] + q[2]) - a, max(r[1] + r[3], q[1] + q[3]) - b])
        for n, to, r in then:
            if not any(m == n and max(abs(a - b) for a, b in zip(q, r)) < r[3] * .25 for m, _, q in now): move.append(r)
        move = [r for r in move if not any(share(r, q) > .4 for _, q in still)]
        for r in s.fixed: blur(im, r)
        for r in edges:   # a thin slice leaving or entering at an edge is too little to recognise, so its strip is covered as well
            e = r[3] * .8; H = im.shape[0]
            if r[1] < H / 4: move.append([r[0], 0, r[2], e])
            if r[1] + r[3] > H * 3 / 4: move.append([r[0], H - e, r[2], e])
        for to, r in still: blur(im, r) if to is None else write_over(im, r, to)
        for r in move: blur(im, r)
def share(r, q):
    a = max(0, min(r[0] + r[2], q[0] + q[2]) - max(r[0], q[0])) * max(0, min(r[1] + r[3], q[1] + q[3]) - max(r[1], q[1])); return a / max(1, min(r[2] * r[3], q[2] * q[3]))
def half(a): return cv2.cvtColor(cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
def looks(im, boxes):
    """What each piece of private text looks like, whole and cut in half, to find it again while it moves or is partly off the page."""
    g = half(im); out = []
    for _, _, r in boxes:
        x, y, X, Y = cut(g, [v / 2 for v in r]); p = g[y:Y, x:X]; h = Y - y
        if h < 6 or X - x < 12 or p.std() < 4: continue
        k = round(h * .55); out.append([(p, 0, .7), (p[:k], 0, .8), (p[h - k:], h - k, .8)])
    return out
def moving(reads, n):
    """Private text that is on the move around picture n."""
    out = []; R = [b for m, b, _ in reads if abs(m - n) <= FPS // 2]
    for p, q in zip(R, R[1:]):
        for A, B in ((p, q), (q, p)): out += [r for m, _, r in A if not any(k == m and max(abs(u - v) for u, v in zip(r, w)) < r[3] * .25 for k, _, w in B)]
    return out
def track(im, near):
    out = []; g = half(im) if near else None
    for L in near:
        W, H = L[0][0].shape[1], L[0][0].shape[0]
        for p, dy, least in L:
            if p.shape[0] > g.shape[0] or p.shape[1] > g.shape[1]: continue
            m = np.nan_to_num(cv2.matchTemplate(g, p, cv2.TM_CCOEFF_NORMED), nan=0, posinf=0, neginf=0)
            for _ in range(40):
                y, x = np.unravel_index(m.argmax(), m.shape)
                if m[y, x] < least: break
                out.append([2 * x - 4, 2 * (y - dy) - 4, 2 * W + 8, 2 * H + 8]); m[max(0, y - H // 2):y + H // 2 + 1, max(0, x - W // 2):x + W // 2 + 1] = 0
    return out
def cut(im, r):
    H, W = im.shape[:2]; x, y = max(0, int(r[0])), max(0, int(r[1])); return x, y, min(W, int(r[0] + r[2]) + 1), min(H, int(r[1] + r[3]) + 1)
def blur(im, r):
    x, y, X, Y = cut(im, r)
    if X <= x or Y <= y: return
    a = im[y:Y, x:X]; b = max(6, min(Y - y, 60) // 2)   # averaged into coarse squares first, so the letters can't be worked back out
    a = cv2.resize(cv2.resize(a, (max(1, (X - x) // b), max(1, (Y - y) // b)), interpolation=cv2.INTER_AREA), (X - x, Y - y), interpolation=cv2.INTER_LINEAR); im[y:Y, x:X] = a
def write_over(im, r, to):
    from PIL import Image, ImageDraw, ImageFont
    x, y, X, Y = cut(im, r)
    if X <= x or Y <= y: return
    a = im[y:Y, x:X]; edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); back = np.median(edge, 0); far = np.abs(a.astype(float) - back).sum(2); ink = np.median(a[far >= np.percentile(far, 97)], 0)
    p = Image.new('RGB', (X - x, Y - y), tuple(int(v) for v in back)); s = (Y - y) * .74
    f = ImageFont.load_default(s); w = f.getlength(to)
    if w > X - x: f = ImageFont.load_default(max(6, s * (X - x) / w))
    ImageDraw.Draw(p).text((max(0, (Y - y) * .05), (Y - y) / 2), to, fill=tuple(int(v) for v in ink), font=f, anchor='lm'); im[y:Y, x:X] = np.asarray(p)
def stream(cmd, w, h):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', *cmd, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    try:
        while len(b := p.stdout.read(w * h * 3)) == w * h * 3: yield np.frombuffer(b, np.uint8).reshape(h, w, 3).copy()
    finally: p.kill(); p.wait()
def dims(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout   # a real picture, so phone rotation is counted
    a = cv2.imdecode(np.frombuffer(r, np.uint8), 1)
    if a is None: raise RuntimeError(f'cannot read {f}')
    return a.shape[1], a.shape[0]
def make(d, h, read):
    f = source(h)
    if not os.path.exists(f): raise RuntimeError(f'no file {f}')
    w0, h0 = dims(f); w, hh = size(w0, h0); N = h['dur'] + 5; hide = Hider(d, h, w / w0, read); out = f"media/clips/{h['id']}.mp4"
    F = h.get('focus') or []; want = {}
    for i, k in enumerate(F): want.setdefault(min(h['dur'] - 1, round(k['at'] * FPS) + (0 if 'image' in h else 12)), []).append(i)   # look for the words a moment later, once they are there
    if 'clip' in h:
        c = h['clip']; long = c['end'] - c['start']
        if not 0 <= c['start'] < c['end'] <= seconds(f) + .5: raise RuntimeError(f'"clip" {c["start"]} to {c["end"]} is not inside {f}')
        v = max(1, min(c.get('fastest', 1.4), long / (h['dur'] / FPS))); cmd = ['-ss', str(c['start']), '-t', str(long), '-i', f, '-an', '-vf', f'setpts=(PTS-STARTPTS)/{v:.5f},fps={FPS},scale={w}:{hh}:flags=lanczos']
    else: cmd = ['-i', f, '-frames:v', '1', '-vf', f'scale={w}:{hh}:flags=lanczos']
    def pictures():
        last = None; src = stream(cmd, w, hh)
        try:
            for n in range(N):
                a = next(src, None)
                if a is None and last is None: raise RuntimeError(f'no pictures in {f}')
                last = last if a is None else a; yield n, last.copy()
        finally: src.close()
    small = lambda a: cv2.cvtColor(cv2.resize(a, (640, max(2, round(640 * hh / w))), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.int16)
    # First time through: find what to zoom in on, and read each picture that differs from the last one read, at most ten a second.
    rects, when, before, reads, spans, wait, seen = {}, {}, {}, [], [], 0, None
    for n, a in pictures():
        for i in want.get(n, []):
            k = F[i]; t = k.get('zoom', k.get('look'))
            if k.get('zoom_out'): rects[i] = None
            elif isinstance(t, list): rects[i] = [q * w / w0 for q in t]
            else:
                r = find(read(a), t, k.get('nth', 0)); p = before.get(i); end = n + 5 >= h['dur']
                if r and ('image' in h or end or p and max(abs(u - v) for u, v in zip(r, p)) < 5): rects[i] = r; when[i] = max(round(k['at'] * FPS), n - 17)
                elif 'image' in h or end: raise RuntimeError(f'"{t}" cannot be read on the picture {"" if "image" in h else f"from {k["at"]:.1f} s on"}: use other words, or a box [x, y, width, height]')
                else: want.setdefault(n + 5, []).append(i); before[i] = r   # not there yet, or still moving
        if not hide.rules: continue
        g = small(a); wait += 1; new = seen is None or np.count_nonzero(np.abs(g - seen) > 10) > 1
        if not new and wait == 1: spans.append((len(reads) - 1,) * 2); wait = 0
        elif seen is None or n - reads[-1][0] >= 3 or n == N - 1:
            b = hide.boxes(a); reads.append((n, b, looks(a, b))); k = len(reads) - 1; spans += [(max(0, k - 1), k)] * wait; wait = 0; seen = g
    # Second time: hide, and write.
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{hh}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-g', '15', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    held = None
    try:
        for n, a in pictures():
            if not spans: hide.paint(a, [], [])
            else:
                i, j = spans[n]
                if i == j and held and held[0] == i: a = held[1]   # nothing has changed
                else:
                    near = {}
                    for m, _, L in reads:
                        if abs(m - n) <= FPS:
                            for x in L: near.setdefault((x[0][0].shape, x[0][0].tobytes()), x)
                    hide.paint(a, reads[i][1], reads[j][1], list(near.values()), moving(reads, n)); held = (i, a) if i == j else None
            enc.stdin.write(a.tobytes())
    finally: enc.stdin.close(); enc.wait()
    if enc.returncode: raise RuntimeError('ffmpeg failed')
    zooms, marks = [], []
    for i, k in enumerate(F):
        at = when.get(i, round(k['at'] * FPS)); r = rects.get(i)
        if 'zoom' in k or k.get('zoom_out'): zooms.append(dict(at=at, rect=r))
        if r: marks.append(dict(kind='look', at=at, still=min(h['dur'] - 1, at + 14), label=t if isinstance(t := k.get('zoom', k.get('look')), str) else h['callout'], rect=r, x=r[0] + r[2] / 2, y=r[1] + r[3] / 2, step=i))
        if at > round(k['at'] * FPS) + 20: print(f"  {h['id']}: the words of focus {i + 1} are said at {k['at']:.1f} s but show at {at / FPS:.1f} s: start the clip later, or say them later")
    zooms.sort(key=lambda z: z['at'])
    if not marks: marks = [dict(kind='look', at=0, still=h['dur'] // 2, label=h['callout'], rect=None, x=w / 2, y=hh / 2, step=0)]
    return dict(clip=f'clips/{h["id"]}.mp4', vw=w, vh=hh, zooms=zooms, marks=marks, frames=N, plan=filmed_as(d, h))
def main():
    d = project(); T = read('media/timeline.json') or sys.exit('run timeline.py first'); K = read('media/takes.json', {}); pick = sys.argv[2:]; bad = []; R = Reader()
    todo = [s for q in T['sections'] for s in q['shots'] if ('clip' in s or 'image' in s) and (not pick or s['id'] in pick)]
    if set(pick) - {s['id'] for s in todo}: sys.exit(f"not clip or image shots: {set(pick) - {s['id'] for s in todo}}")
    if not todo: print('no clip or image shots in demo.json')
    for h in todo:
        try: K[h['id']] = make(d, h, R); print(h['id'], f"{h['dur'] / FPS:.1f} s ok", flush=True)
        except (RuntimeError, OSError) as e: bad.append(h['id']); K.pop(h['id'], None); print(h['id'], 'FAILED:', e, flush=True)
        write('media/takes.json', K)
    if bad: sys.exit(f'fix and run again: {" ".join(bad)}')
if __name__ == '__main__': main()
