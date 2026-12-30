"""mix.py <project>: lays every line at its exact place, writes out/voice.wav and the subtitles (out/captions.srt and .vtt).
A line too long for its place (a new voice under a finished picture) is sped up, and reported if that is noticeable."""
from common import *
d = project(); T = read('media/timeline.json') or sys.exit('run timeline.py first'); v = d.get('voice', {})
def trim(a):
    n = SR // 100; E = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); loud = np.where(E > 10 ** (-45 / 20))[0]
    if not len(loud): sys.exit('a line is silent')
    if v.get('clean_tail'):   # some voices leave a short hiss after the last word: up to 80 ms of sound after 60 ms of quiet
        cut = np.where(np.diff(loud) > 6)[0]
        if len(cut) and loud[-1] - loud[cut[-1] + 1] < 8: loud = loud[:cut[-1] + 1]; trim.n += 1
    s, e = max(0, loud[0] * n - SR * 3 // 100), min(len(a), (loud[-1] + 1) * n + SR * 6 // 100); a = a[s:e].copy()
    k = SR * 6 // 1000; a[:k] *= np.linspace(0, 1, k); k = SR * 4 // 100; a[-k:] *= np.linspace(1, 0, k) ** 2; return a
trim.n = 0
P = [(s['id'], (sec['start'] + s['from']) / FPS + l['at'], (s['lines'][j + 1]['at'] if j + 1 < len(s['lines']) else s['dur'] / FPS) - l['at'], l)
     for sec in T['sections'] for s in sec['shots'] for j, l in enumerate(s['lines'])]


def pieces(text):
    tight = len(re.findall(CJK, text)) > len(text) / 3; words, most = list(text) if tight else text.split(), 40 if tight else 80
    def cut(room):
        cur, parts = '', []
        for w in words:
            if cur and len(cur) + len(w) + (not tight) > room and w not in '、。，！？': parts.append(cur); cur = ''
            cur = (cur + ('' if tight else ' ') + w).strip()
        return parts + [cur]
    fewest = len(cut(most))
    return next((p for p in map(cut, range(max(1, len(text) // fewest), most + 1)) if len(p) == fewest), cut(most))


total = T['total'] / FPS; out = np.zeros(int(total * SR), np.float32); srt = []; fast = []
R = read('voice/lines.json')
for _, at, room, l in P:
    if R[l['id']]['text'] != l['text']: sys.exit(f"{l['id']}: the script changed after timeline.py")
    f = f"voice/{l['id']}.wav"; a = trim(audio(f)); lim = room - .3
    if len(a) / SR > lim: r = len(a) / SR / lim; a = trim(audio(f, af=f'atempo={min(r, 1.5):.4f}')); fast.append((l['id'], round(r, 2)))
    a *= .1 / (np.sqrt((a ** 2).mean()) + 1e-9); s = int(at * SR); a = a[:len(out) - s]; out[s:s + len(a)] += a
    # captions of two short rows at most, in even pieces so the last one is never a lone word
    parts = pieces(l['text']); c = at
    for p in parts: e = c + len(a) / SR * len(p) / sum(map(len, parts)); srt.append((c, e, p)); c = e
cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-']
if d.get('music'):
    cmd += ['-stream_loop', '-1', '-i', d['music'], '-filter_complex', f'[1:a]loudnorm=I=-38:TP=-6,atrim=0:{total:.3f},afade=t=out:st={max(0, total - 3):.3f}:d=3[m];[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[v];[v][m]amix=inputs=2:duration=first:normalize=0']
else: cmd += ['-af', 'loudnorm=I=-16:TP=-1.5:LRA=11']
subprocess.run(cmd + ['-t', f'{total:.3f}', '-ar', str(SR), '-ac', '2', 'out/voice.wav'], input=out.tobytes(), check=True)
g = lambda x: f'{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(x % 1 * 1000):03d}'
open('out/captions.srt', 'w', encoding='utf-8').write('\n'.join(f'{i}\n{g(a)} --> {g(b)}\n{x}\n' for i, (a, b, x) in enumerate(srt, 1)))
v2 = lambda x: g(x).replace(',', '.')
open('out/captions.vtt', 'w', encoding='utf-8').write('WEBVTT\n\n' + '\n'.join(f'{v2(a)} --> {v2(b)}\n{x}\n' for a, b, x in srt))
write('media/captions.json', [[round(a * FPS), round(b * FPS), x] for a, b, x in srt])
print(f'{len(P)} lines placed, {trim.n} noisy endings removed, {len(fast)} sped up to fit')
if [x for x in fast if x[1] > 1.15]: print('NOTICEABLY FAST, shorten these lines or run timeline.py and film again:', [x for x in fast if x[1] > 1.15])
