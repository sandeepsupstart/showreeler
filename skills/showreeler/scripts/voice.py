"""voice.py <project> [line-id ...]           records new or changed lines, then listens back to each one
   voice.py <project> --samples v1 v2 ["text"]  the same words in several voices, to choose from
To use a person's recording or another voice tool, set voice.engine to "files" and save voice/<line-id>.wav yourself."""
import difflib, hashlib
from common import *
d = project(); v = dict(dict(engine='kokoro', name='af_heart', lang='a', speed=.95, say={}), **d.get('voice', {})); args = sys.argv[2:]
def spoken(t):
    for w, p in v['say'].items():
        if v['lang'] not in 'ab': t = re.sub(rf'(?<!\w){re.escape(w)}(?!\w)', p, t); continue   # other languages: write the word as it should sound
        t = re.sub(rf'\b{re.escape(w)}\b', f'[{w}](/{p.strip("/")}/)', t)
    return t
def record(t, name, out):
    import soundfile as sf
    a = np.concatenate([x.audio.numpy() for x in pipe(spoken(t), voice=name, speed=v['speed'])]); sf.write(out + '.tmp.wav', a, 24000); os.replace(out + '.tmp.wav', out)
if v['engine'] == 'kokoro':
    from kokoro import KPipeline; pipe = KPipeline(lang_code=v['lang'], repo_id='hexgrad/Kokoro-82M')
if args and args[0] == '--samples':
    names = [a for a in args[1:] if re.fullmatch(r'[a-z]{2}_\w+', a)]; own = [a for a in args[1:] if a not in names]
    text = own[0] if own else ' '.join(x for s in shots(d) for _, x in lines(s))[:260].rsplit(' ', 1)[0]
    os.makedirs('voice/samples', exist_ok=True)
    for n in names: record(text, n, f'voice/samples/{n}.wav'); print(os.path.abspath(f'voice/samples/{n}.wav'))
    sys.exit()
L = [x for s in shots(d) for x in lines(s)]; R = read('voice/lines.json', {}); todo = []
if set(args) - {k for k, _ in L}: sys.exit(f'no such line: {set(args) - {k for k, _ in L}}')
for k, t in L:
    f = f'voice/{k}.wav'
    if v['engine'] == 'kokoro':
        key = hashlib.sha1(json.dumps([spoken(t), v['name'], v['lang'], v['speed']]).encode()).hexdigest()
        if k in args or R.get(k, {}).get('key') != key or not os.path.exists(f): record(t, v['name'], f); todo.append((k, t, key)); print('recorded', k, flush=True)
    else:
        if not os.path.exists(f): sys.exit(f'missing recording {f}: "{t}"')
        key = hashlib.sha1(open(f, 'rb').read() + t.encode()).hexdigest()
        if R.get(k, {}).get('key') != key: todo.append((k, t, key))
if todo:
    hear = whisper(d)
    for k, t, key in todo:
        a = audio(f'voice/{k}.wav', 16000); W = hear(a); h = words(' '.join(w[0] for w in W))
        R[k] = dict(key=key, dur=round(len(a) / 16000, 3), text=t, match=round(difflib.SequenceMatcher(None, *map(plain, (words(t), h))).ratio(), 2), words=W)
R = {k: R[k] for k, _ in L}; write('voice/lines.json', R)
low = [k for k in R if R[k]['match'] < .9]
print(f"{len(L)} lines, {sum(r['dur'] for r in R.values()) / 60:.1f} min of speech. Heard differently from the script: {len(low)}")
for k in low: print(f"  {k} {R[k]['match']}\n    script: {R[k]['text']}\n    heard:  {' '.join(w[0] for w in R[k]['words'])}")
