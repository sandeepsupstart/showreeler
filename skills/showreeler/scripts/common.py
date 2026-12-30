"""Shared by every script: the project folder, demo.json, audio reading and word matching."""
import json, os, re, subprocess, sys
import numpy as np
FPS, SR = 30, 48000
# setup.sh puts private copies of missing programs here
os.environ['PATH'] = os.path.join(os.environ.get('DEMO_VIDEO_HOME') or os.path.expanduser('~/.showreeler'), 'bin') + os.pathsep + os.environ.get('PATH', '')

def project():
    if len(sys.argv) < 2: sys.exit(f'usage: {os.path.basename(sys.argv[0])} <project-folder> ...')
    p = os.path.abspath(sys.argv[1])
    if not os.path.exists(f'{p}/demo.json'): sys.exit(f'no demo.json in {p}')
    os.chdir(p)
    for d in ('voice', 'media/clips', 'out'): os.makedirs(d, exist_ok=True)
    return json.load(open('demo.json', encoding='utf-8'))

def filmed_as(d, shot):
    """Everything that decides what a take shows. If any of it changes, the shot has to be filmed again."""
    p = d.get('privacy', {}); hide = [p.get('replace'), p.get('blur')]
    if 'steps' in shot:   # "guide" is wording for the written guide: it doesn't change the picture
        x = [shot['dur'], [{k: v for k, v in s.items() if k != 'guide'} for s in shot['steps']], d.get('base_url'), d.get('viewport'), d.get('color_scheme'), *hide] + ([d['locale']] if d.get('locale') else [])
    else:
        f = source(shot); x = [shot['dur'], shot.get('clip') or shot['image'], [{k: v for k, v in s.items() if k != 'guide'} for s in shot.get('focus', [])], shot.get('hide'), os.path.getsize(f) if os.path.exists(f) else 0, *hide]
    return json.loads(json.dumps(x))
def source(shot): return shot['clip']['file'] if 'clip' in shot else shot['image']

SHAPES = dict(wide=(1920, 1080), vertical=(1080, 1920), square=(1080, 1080))
def shape(d):
    """The picture's shape: --format on the command line, or "format" in demo.json, or wide."""
    f = sys.argv[sys.argv.index('--format') + 1] if '--format' in sys.argv[:-1] else d.get('format', 'wide')
    if f not in SHAPES: sys.exit(f'format must be one of {", ".join(SHAPES)}')
    return f
def filename(d, f='wide'):
    return (re.sub(r'[^a-z0-9]+', '-', d['title'].lower()).strip('-') or 'demo') + ('' if f == 'wide' else f'-{f}')

def lines(shot):
    """Narration as short lines. A string is split into sentences; a list is used as given."""
    s = shot.get('say', [])
    if isinstance(s, str):
        P, s = [x for x in re.split(r'(?<=[.!?।])\s+|(?<=[。！？])\s*', s.strip()) if x], []
        for x in P:   # a small letter or a bracket after a full stop is the same sentence going on
            if s and not (x[0].isdigit() or x[0] in '"\'“«¿¡「' or x[0].isalpha() and not x[0].islower()): s[-1] += ' ' + x
            else: s.append(x)
    return [(f"{shot['id']}-{i}", t) for i, t in enumerate(s)]

def loose(p):
    """A privacy pattern as text read from a picture may match it: spaces get lost in reading, so they and word edges are optional."""
    return re.sub(r'\\ | ', r'\\s*', p.replace(r'(?<!\w)', '').replace(r'(?!\w)', ''))
def shots(d): return [s for sec in d['sections'] for s in sec['shots']]
def read(path, default=None):
    if not os.path.exists(path): return default
    with open(path, encoding='utf-8') as f: return json.load(f)
def write(path, x):
    with open(path + '.tmp', 'w', encoding='utf-8') as f: json.dump(x, f, indent=1, ensure_ascii=False)
    os.replace(path + '.tmp', path)
def audio(path, rate=SR, af=None):
    c = ['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-ac', '1', '-ar', str(rate), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).copy()
def seconds(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True, check=True).stdout)

CJK = r"[\u3040-\u30ff\u3400-\u9fff]"   # languages written without spaces: every character counts as a word
UNITS = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
TENS = dict(twenty=20, thirty=30, forty=40, fifty=50, sixty=60, seventy=70, eighty=80, ninety=90)
def words(s):
    """Comparable words: lower case, no punctuation, small numbers as digits."""
    s = re.sub(r'(\d),(\d)', r'\1\2', s.lower().replace('’', "'")).replace('-', ' ').replace('%', ' percent')
    w, out, i = re.findall(CJK + r"|(?:(?!" + CJK + r")[^\W_]|[\u0900-\u0963])+(?:'[^\W_]+)?", s), [], 0
    while i < len(w):
        x = w[i]
        if x in TENS:
            v = TENS[x]
            if i + 1 < len(w) and 0 < UNITS.get(w[i + 1], 0) < 10: v += UNITS[w[i + 1]]; i += 1
            x = str(v)
        elif x in UNITS: x = str(UNITS[x])
        out.append(x); i += 1
    return out

def plain(w):
    """The same words without accents, which a listener can't always hear."""
    import unicodedata; return [''.join(c for c in unicodedata.normalize('NFD', x) if not '\u0300' <= c <= '\u036f') for x in w]
LANG = dict(a='en', b='en', e='es', f='fr', h='hi', i='it', p='pt', j='ja', z='zh')
def whisper(d):
    from faster_whisper import WhisperModel
    m = WhisperModel('small', device='cpu', compute_type='int8'); lang = LANG.get(d.get('voice', {}).get('lang', 'a'), 'en')
    # audio goes in as an array: opening files by name inside the library fails on some machines
    def hear(a16):
        seg, _ = m.transcribe(a16, language=lang, word_timestamps=True, vad_filter=len(a16) > 16000 * 30)
        return [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in seg for w in s.words]
    return hear
