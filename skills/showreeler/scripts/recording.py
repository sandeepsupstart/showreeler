"""recording.py <project> <video file> [--lang en]: turns an existing recording into a draft to polish.
Writes recording/transcript.md (what is said, and when), recording/sheet-*.jpg (what is on screen, and when) and a draft demo.json."""
import glob, math
import cv2
from PIL import Image, ImageDraw, ImageFont
from common import *
from footage import dims, stream
FILLER = re.compile(r"(?i)(?:,\s*)?(?<!\w)(?:u+[hm]+|e+r+m*|hmm+|you know|i mean|sort of|kind of like)(?!\w),?\s*")
def tidy(t):
    t = FILLER.sub('', t); t = re.sub(r'(?i)\b(\w+)( \1\b)+', r'\1', t); t = re.sub(r'\s+([,.!?])', r'\1', re.sub(r'\s+', ' ', t)).strip(' ,')
    t = re.sub(r'^(?:So|Okay|OK|Alright|Well|Right),?\s+(?=\w)', '', t); return t[:1].upper() + t[1:]
def clock(t): return f'{int(t // 60)}:{t % 60:04.1f}'
def main():
    if len(sys.argv) < 3: sys.exit('usage: recording.py <project-folder> <video file> [--lang en]')
    p, src = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    if not os.path.exists(src): sys.exit(f'no file {src}')
    os.makedirs(f'{p}/recording', exist_ok=True); os.chdir(p); L = seconds(src); w, h = dims(src)
    for f in glob.glob('recording/sheet-*.jpg'): os.remove(f)
    # what is said
    says = []
    has = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip()
    lang = sys.argv[sys.argv.index('--lang') + 1] if '--lang' in sys.argv[:-1] else None
    if has:
        from faster_whisper import WhisperModel
        seg, info = WhisperModel('small', device='cpu', compute_type='int8').transcribe(audio(src, 16000), language=lang, word_timestamps=True, vad_filter=True); W = [x for s in seg for x in s.words]; lang = info.language
        for x in W:   # sentences, or parts of one either side of a pause
            if says and not re.search(r'[.!?。！？]$', says[-1][2]) and x.start - says[-1][1] < 1.2: says[-1][1] = x.end; says[-1][2] += x.word
            else: says.append([x.start, x.end, x.word.strip()])
    # what moves: one small picture twice a second
    sw, sh = 320, max(2, round(320 * h / w / 2) * 2); G = np.array([a[:, :, 1] for a in stream(['-i', src, '-an', '-vf', f'fps=2,scale={sw}:{sh}'], sw, sh)]).astype(np.int16)
    moves = [False] + [np.count_nonzero(np.abs(G[i] - G[i - 1]) > 14) > 2 for i in range(1, len(G))]; cuts = [i / 2 for i in range(1, len(G)) if np.mean(np.abs(G[i] - G[i - 1]) > 14) > .3]
    talk = lambda t: any(a - .6 < t < b + .6 for a, b, _ in says)
    dead, s0 = [], None   # nothing said and nothing moving
    for i in range(len(G) + 1):
        still = i < len(G) and not moves[i] and not talk(i / 2)
        if still and s0 is None: s0 = i / 2
        if not still and s0 is not None:
            if i / 2 - s0 >= 2.5: dead.append([s0, min(i / 2, L)])
            s0 = None
    # pieces: broken at dead stretches first, then at sentence ends, 6 to 25 seconds each
    keep, a = [], 0
    for x, y in dead + [[L, L]]:
        if x - a > 1: keep.append([a, x])
        a = y
    pieces = []
    for a, b in keep:
        ends = [(e + (says[i + 1][0] if i + 1 < len(says) else e + .6)) / 2 for i, (_, e, _) in enumerate(says) if a < e < b]; marks = sorted({round(e, 2) for e in ends if e < b - 2} | ({c for c in cuts if a < c < b and not talk(c)} if not ends else set())); t = a
        for i, m in enumerate(marks):
            nxt = marks[i + 1] if i + 1 < len(marks) else b
            if m - t >= 6 and (any(abs(c - m) < 1.5 for c in cuts) or nxt - t > 20): pieces.append([t, m]); t = m
        pieces.append([t, b])
    pieces = [[round(a, 2), round(min(b, L - .05), 2)] for a, b in pieces if b - a > 1]
    text = lambda a, b: ' '.join(tidy(x) for s, e, x in says if a <= (s + e) / 2 < b).strip()
    # pictures with their times
    n = min(80, max(8, math.ceil(L / 3))); step = L / n; tw = 480; th = round(tw * h / w); at = 0
    ims = list(stream(['-i', src, '-an', '-vf', f'fps=1/{step:.4f}:round=down:start_time=0,scale={tw}:{th}'], tw, th))[:n]
    for k in range(0, len(ims), 20):
        S = Image.new('RGB', (4 * tw, math.ceil(len(ims[k:k + 20]) / 4) * (th + 26)), '#14161c'); q = ImageDraw.Draw(S)
        for j, im in enumerate(ims[k:k + 20]):
            x, y = j % 4 * tw, j // 4 * (th + 26); S.paste(Image.fromarray(im), (x, y + 26)); q.text((x + 8, y + 3), clock((k + j) * step + step / 2), fill='white', font=ImageFont.load_default(18))
        S.save(f'recording/sheet-{k // 20 + 1}.jpg', quality=86)
    with open('recording/transcript.md', 'w', encoding='utf-8') as f:
        f.write(f'# {os.path.basename(src)}\n\n{clock(L)} long, {w} x {h}, spoken language: {lang or "none"}\n\n## What is said\n\n' + ('\n'.join(f'- {clock(a)} to {clock(b)}: {x}' for a, b, x in says) or 'Nothing.') + '\n\n## Nothing said and nothing moving (left out of the draft)\n\n' + ('\n'.join(f'- {clock(a)} to {clock(b)}' for a, b in dead) or 'None.') + '\n\n## The screen changes completely at\n\n' + (', '.join(clock(c) for c in cuts) or 'Never.') + '\n')
    code = {'en': 'a', 'es': 'e', 'fr': 'f', 'hi': 'h', 'it': 'i', 'pt': 'p', 'ja': 'j', 'zh': 'z'}.get(lang, 'a'); from translate import VOICE
    D = {'title': re.sub(r'[-_]+', ' ', os.path.splitext(os.path.basename(src))[0]).strip().capitalize(), 'voice': {'lang': code, 'name': VOICE[code]}, 'privacy': {'replace': [], 'blur': []}, 'sections': [{'title': 'Recording', 'shots': [{'id': f'1.{i}', 'say': text(a, b), 'callout': '', 'clip': {'file': src, 'start': a, 'end': b}} for i, (a, b) in enumerate(pieces, 1)]}]}
    out = 'demo.json' if not os.path.exists('demo.json') else 'recording/draft.json'; write(out, D)
    print(f'{clock(L)} long. {len(says)} sentences, {len(pieces)} pieces, {len(dead)} dead stretches left out ({sum(b - a for a, b in dead):.0f} s).\nDraft: {p}/{out}\nRead {p}/recording/transcript.md and look at {p}/recording/sheet-1.jpg, then rewrite the words and add sections, callouts, zooms and cards.')
if __name__ == '__main__': main()
