"""check.py <project> [--quick] [--format vertical|square]: checks the finished video: playback, length, black or silent stretches, loudness, words, sync, private text.
Writes out/check/sheet*.jpg to look at. --quick skips reading the text in the picture."""
import difflib, glob, shutil
from common import *
d = project(); T = read('media/timeline.json'); F = shape(d); VW, VH = SHAPES[F]; V = f'out/{filename(d, F)}.mp4'; bad = []
if not os.path.exists(V): sys.exit(f'no {V}: run render.sh')
C = 'out/check' + ('' if F == 'wide' else '-' + F); shutil.rmtree(C, ignore_errors=True); os.makedirs(C)
def say(ok, x):
    print('ok  ' if ok else 'LOOK', x, flush=True)
    if not ok: bad.append(x)
ff = lambda *a: subprocess.run(['ffmpeg', '-hide_banner', *a], capture_output=True, text=True).stderr
e = ff('-v', 'error', '-i', V, '-f', 'null', '-').strip(); say(not e, 'plays through cleanly' if not e else 'playback errors: ' + e[:200])
L = seconds(V); say(abs(L - T['total'] / FPS) < .2, f"length {int(L // 60)}:{L % 60:04.1f}")
o = ff('-i', V, '-af', 'silencedetect=n=-45dB:d=7,ebur128', '-vf', 'blackdetect=d=0.5:pix_th=0.02', '-f', 'null', '-')
black = re.findall(r'black_start:([\d.]+)', o); say(not black, f'black stretches at {black}' if black else 'no black stretches')
quiet = re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', o); say(not quiet, f'over 7 s of silence, ending at {quiet}' if quiet else 'no long silences')
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]); say(-18.5 < I < -13.5, f'loudness {I} LUFS (aim for -16)')
# words and sync, from the finished file
W = whisper(d)(audio(V, 16000)); write(C + '/heard.json', W); H = [(x, w[1]) for w in W for x in words(w[0])]; S = []; first = {}
for q in T['sections']:
    for s in q['shots']:
        for l in s['lines']: first[len(S)] = ((q['start'] + s['from']) / FPS + l['at'], l['id']); S += [(x, l['id']) for x in words(l['text'])]
if S:
    m = difflib.SequenceMatcher(None, plain([x for x, _ in S]), plain([x for x, _ in H]), autojunk=False); B = m.get_matching_blocks(); r = sum(b.size for b in B) / len(S); say(r > .95, f'{r:.1%} of the script heard in the video')
    lag = sorted((H[b.b + i][1] - first[b.a + i][0], first[b.a + i][1]) for b in B for i in range(b.size) if b.a + i in first)
    if lag: med = lag[len(lag) // 2][0]; say(abs(med) < .5, f'voice starts {med:+.2f} s from its place (middle value)')
    for op, a, b, c, e_ in m.get_opcodes():
        if op != 'equal' and max(b - a, e_ - c) > 1: print(f"       {S[min(a, len(S) - 1)][1]}: script \"{' '.join(x for x, _ in S[a:b])}\", heard \"{' '.join(x for x, _ in H[c:e_])}\"")
step = max(1, L / 160) if F == 'wide' else max(1, L / 168)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', V, '-vf', f'fps=1/{step:.3f},scale={480 if F == "wide" else 270}:-1,tile={"4x5" if F == "wide" else "7x4"}:padding=6', '-q:v', '3', C + '/sheet%02d.jpg'], check=True)
print('     look at', *[os.path.abspath(x) for x in sorted(glob.glob(C + '/sheet*.jpg'))])
if '--quick' not in sys.argv:
    from look import Looker
    look = Looker(); pv = d.get('privacy', {}); own = [b for _, b in pv.get('replace', [])] + pv.get('fine', [])
    R = re.compile('|'.join([r'[\w.+-]+@[\w-]+\.\w{2,}', r'not filmed'] + [loose(x) for x in [a for a, _ in pv.get('replace', [])] + pv.get('blur', []) + pv.get('watch', [])]), re.I); found = {}; seen = 0
    # one picture a second, plus ten a second at the start of each shot, where unmasked text can flash past
    fast = [((q['start'] + s['from']) / FPS, 1.5) for q in T['sections'] for s in q['shots'] if 'card' not in s]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', V, '-vf', 'fps=10', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE); prev = None; k = 0
    while len(b := p.stdout.read(VW * VH * 3)) == VW * VH * 3:
        t = k / 10; k += 1
        if (k - 1) % 10 and not any(a <= t < a + n for a, n in fast): continue
        a = np.frombuffer(b, np.uint8).reshape(VH, VW, 3); g = a[::3, ::3, 1].astype(np.int16)
        if prev is not None and (np.abs(g - prev) > 24).sum() < 40: continue
        prev = g; seen += 1
        for x in [x for l in look(a) for x in dict.fromkeys([l.text, l.raw, l.tight])]:
            for y in own: x = re.sub(r'\s*'.join(re.escape(q) for q in y if q != ' '), '…', x, flags=re.I)   # stand-in text is fine, whatever is beside it is not
            if R.search(x): found.setdefault(x[:90], []).append(t)
    say(not found, f'read {seen} different pictures: ' + ('private text visible' if found else 'none of the private text you listed was found'))
    for x, t in found.items(): print(f'       {t[0]:.1f} s to {t[-1]:.1f} s: {x}')
print('\nALL CHECKS PASSED. A person still needs to watch and listen to it once.' if not bad else f'\n{len(bad)} TO LOOK AT'); sys.exit(bool(bad))
