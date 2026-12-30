"""look.py: reads the text in a picture, with the spaces put back where the gaps really are (the reader drops and adds some)."""
import cv2, re
import numpy as np
class Line:
    """One line of text: .text (spaces repaired), .raw (as first read), .box [x, y, w, h], .where(a, b) the box around letters a to b of .text"""
    def __init__(s, im, quad, raw, letters):
        X, Y = [p[0] for p in quad], [p[1] for p in quad]; H, W = im.shape[:2]; x, y = max(0, int(min(X))), max(0, int(min(Y))); w, h = min(W, int(max(X)) + 1) - x, min(H, int(max(Y)) + 1) - y
        s.box, s.raw, s.text, s.edges = [x, y, w, h], raw, raw, None
        c = [(t, (a[0][0] + a[1][0]) / 2) for t, a in letters if t.strip()]
        if len(c) < 2 or w < 4 or h < 4 or ''.join(t for t, _ in c) != re.sub(r'\s', '', raw): return
        # columns with nothing written in them
        g = cv2.cvtColor(im[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(np.int16) if im.ndim == 3 else im[y:y + h, x:x + w].astype(np.int16); d = np.abs(g - np.median(g)); ink = d > max(18, d.max() * .3); rows = np.flatnonzero(ink.any(1)); tall = max(4, rows[-1] - rows[0] + 1) if len(rows) else h
        col = ink.any(0); gaps, a = [], None
        for i, on in enumerate(col):
            if not on and a is None: a = i
            if on and a is not None: gaps.append((x + a, x + i)); a = None
        inner = [q for q in gaps if q[0] > x + 1]; mid = np.median([b - a for a, b in inner]) if inner else 1; wide = [q for q in inner if q[1] - q[0] > max(.2 * tall, 1.7 * mid, 2)]
        had = set(); n = 0   # letters that had a space before them in the first reading
        for i, t in enumerate(raw):
            if t.isspace(): had.add(n)
            else: n += 1
        turn = lambda i: i in had or c[i - 1][0].islower() and c[i][0].isupper() or c[i - 1][0].isdigit() != c[i][0].isdigit() or c[i - 1][0] in ':,;'
        step = w / len(raw); at = {}
        for q in wide:   # the letter positions are a little off, so of the places close by take one that looks like the start of a word
            m = sum(q) / 2; k = min(range(1, len(c)), key=lambda i: abs((c[i - 1][1] + c[i][1]) / 2 - m) - (.8 * step if turn(i) else 0)); at.setdefault(k, m)
        s.text = ''.join((' ' if i in at else '') + t for i, (t, _) in enumerate(c)); s.edges = []
        for i in range(len(c) + 1):   # the edge before each letter
            e = x if i == 0 else x + w if i == len(c) else at.get(i)
            if e is None:
                m = (c[i - 1][1] + c[i][1]) / 2; near = min(gaps, key=lambda q: abs(sum(q) / 2 - m), default=None); e = sum(near) / 2 if near and abs(sum(near) / 2 - m) < .6 * step else m
            if i in at: s.edges.append(at[i])   # the space has an edge of its own
            s.edges.append(e)
    @property
    def tight(s): return re.sub(r'\s', '', s.text)
    @property
    def tidy(s): return re.sub(r'(?<=[\w.]) ?@ ?(?=\w)', '@', re.sub(r'(?<=[a-z0-9])\. (?=[a-z0-9]+[ .]?[\w.]* ?@)|(?<=[a-z0-9]) \.(?=[a-z])', '.', s.text))   # emails back in one piece
    def where(s, a, b):
        x, y, w, h = s.box; E = s.edges or [x + w * i / max(1, len(s.text)) for i in range(len(s.text) + 1)]; l, r = E[a], E[min(b, len(E) - 1)]; return [l, y, max(2, r - l), h]
    def matches(s, r):
        """(a, b) in .text for everything r finds, whether or not the spaces were read right"""
        out = [m.span() for m in r.finditer(s.text) if m[0]]
        A = [i for i, t in enumerate(s.text) if not t.isspace()]   # and with no spaces at all
        for m in r.finditer(s.tight):
            if m[0] and not any(a <= A[m.start()] and A[m.end() - 1] < b for a, b in out): out.append((A[m.start()], A[m.end() - 1] + 1))
        return out
class Looker:
    def __init__(s): s.r = None
    def __call__(s, im):
        if isinstance(im, str): im = cv2.imread(im)
        if s.r is None:
            from rapidocr_onnxruntime import RapidOCR
            s.r = RapidOCR()
        return [Line(im, x[0], x[1], [(t, q) for t, q in zip(x[4], x[3])]) for x in s.r(im, return_word_box=True)[0] or []]
