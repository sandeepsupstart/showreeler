"""slides.py <project> <file.pdf | file.pptx | file.docx | pictures...> [--notes deck.pptx]: turns slides or a document into a draft to narrate.
Writes pages/page-01.png and so on, pages/text.md (the words on each page) and a draft demo.json. Speaker notes become the first draft of the narration."""
import glob, shutil, tempfile
from common import *
WIDTH = 2560
def pdf_pages(f):
    import pypdfium2 as P
    d = P.PdfDocument(f); out = []
    for i in range(len(d)):
        g = d[i]; g.render(scale=min(WIDTH / g.get_width(), 2560 / g.get_height())).to_pil().convert('RGB').save(f'pages/page-{i + 1:02d}.png'); out.append(re.sub(r'\r\n?', '\n', g.get_textpage().get_text_bounded()).strip())
    return out
def deck(f):
    from pptx import Presentation
    out = []
    for s in Presentation(f).slides:
        if s._element.get('show') == '0': continue
        t = s.shapes.title; out.append(((t.text_frame.text if t is not None else '').strip(), '\n'.join(x.text_frame.text for x in s.shapes if x.has_text_frame and x.text_frame.text.strip()), s.notes_slide.notes_text_frame.text.strip() if s.has_notes_slide and s.notes_slide.notes_text_frame else ''))
    return out
def to_pdf(f):
    """PowerPoint pictures need LibreOffice. Without it, the person exports a PDF."""
    o = shutil.which('soffice') or next((x for x in ('/Applications/LibreOffice.app/Contents/MacOS/soffice', r'C:\Program Files\LibreOffice\program\soffice.exe') if os.path.exists(x)), None)
    if not o: return None
    t = tempfile.mkdtemp(); subprocess.run([o, f'-env:UserInstallation=file://{t}/p', '--headless', '--convert-to', 'pdf', '--outdir', t, f], capture_output=True, timeout=240); r = glob.glob(t + '/*.pdf'); return r[0] if r else None
def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    A = sys.argv[2:]; notes = None
    if '--notes' in A: i = A.index('--notes'); notes = os.path.abspath(A[i + 1]); del A[i:i + 2]
    F = [os.path.abspath(x) for x in A]; p = os.path.abspath(sys.argv[1])
    for f in F + ([notes] if notes else []):
        if not os.path.exists(f): sys.exit(f'no file {f}')
    os.makedirs(f'{p}/pages', exist_ok=True); os.chdir(p); kind = os.path.splitext(F[0])[1].lower(); name = os.path.splitext(os.path.basename(F[0]))[0]
    if kind in ('.docx', '.md', '.txt'):
        if kind == '.docx':
            from docx import Document
            D = Document(F[0]); L = [('#' * int(x.style.name[-1]) + ' ' if re.match(r'Heading \d$', x.style.name) else '# ' if x.style.name == 'Title' else '- ' if x.style.name.startswith('List') else '') + x.text for x in D.paragraphs if x.text.strip()]
            for t in D.tables: L += ['| ' + ' | '.join(c.text.strip() for c in r.cells) + ' |' for r in t.rows]
        else: L = open(F[0], encoding='utf-8').read().split('\n')
        with open('pages/text.md', 'w', encoding='utf-8') as f: f.write('\n\n'.join(L) + '\n')
        print(f'{sum(len(x.split()) for x in L)} words in {p}/pages/text.md.\nA document has no pictures worth filming page by page: read it, then write demo.json with title, bullets and flow cards, and screens of the product. To show its pages as they are, save it as a PDF and run this on that.'); return
    for f in glob.glob('pages/page-*.png'): os.remove(f)
    N = deck(notes or F[0]) if notes or kind == '.pptx' else []
    if kind == '.pptx':
        q = to_pdf(F[0])
        if not q: sys.exit('Pictures of the slides need LibreOffice (free), which is not on this computer. Either install it, or open the deck, export it as a PDF, and run:\n  slides.py <project> <deck>.pdf --notes <deck>.pptx')
        T = pdf_pages(q)
    elif kind == '.pdf': T = pdf_pages(F[0])
    else:
        from PIL import Image, ImageOps
        T = [''] * len(F)
        for i, f in enumerate(F, 1): ImageOps.exif_transpose(Image.open(f)).convert('RGB').save(f'pages/page-{i:02d}.png')
    if N and len(N) != len(T): print(f'LOOK: {len(N)} slides in the deck but {len(T)} pages: check that the notes sit with the right page')
    heads = [(N[i][0] if i < len(N) else '') or next((x.strip() for x in t.split('\n') if len(x.strip()) > 2), '') for i, t in enumerate(T)]; said = [N[i][2] if i < len(N) else '' for i in range(len(T))]
    with open('pages/text.md', 'w', encoding='utf-8') as f:
        for i, t in enumerate(T): f.write(f'## Page {i + 1}: {heads[i]}\n\n{t or "(a picture: look at it)"}\n\n' + (f'Speaker notes: {said[i]}\n\n' if said[i] else ''))
    D = {'title': re.sub(r'[-_]+', ' ', name).strip().capitalize(), 'voice': {'lang': 'a', 'name': 'am_fenrir'}, 'privacy': {'replace': [], 'blur': []}, 'sections': [{'title': 'Slides', 'shots': [{'id': f'1.{i + 1}', 'say': ' '.join(said[i].split()), 'callout': heads[i][:60], 'image': f'pages/page-{i + 1:02d}.png'} for i in range(len(T))]}]}
    out = 'demo.json' if not os.path.exists('demo.json') else 'pages/draft.json'; write(out, D)
    print(f'{len(T)} pages, {sum(map(bool, said))} with speaker notes.\nDraft: {p}/{out}\nLook at every page in {p}/pages, read text.md, then write what the voice says: explain the page, do not read it out. Leave out pages that add nothing.')
if __name__ == '__main__': main()
