"""guide.py <project>: writes a step-by-step guide from the filmed demo: out/guide/ (Markdown, web page and pictures), plus Word and PDF.
Wording comes from the narration and from each step. Better words go in demo.json as "guide" on a step or a shot; "guide": false leaves it out."""
import html, shutil
from steps import *
d = project(); G = collect(d)
if not G: sys.exit('nothing to write: the demo has no filmed steps')
B = d.get('brand', {}); accent = B.get('guide_accent') or B.get('accent', '#2F6FED'); name = filename(d); D = 'out/guide'; shutil.rmtree(D, ignore_errors=True); os.makedirs(f'{D}/pictures'); n = 0
for g in G:
    for s in g['steps']: n += 1; s['n'] = n; s['file'] = f'pictures/step-{n:02d}.jpg'; marked(s, n, accent).save(f'{D}/{s["file"]}', quality=88)
title, plain = d.get('guide_title') or d['title'], lambda t: t.replace('**', ''); intro = d.get('guide_intro', '')
md = [f'# {title}\n'] + ([intro + '\n'] if intro else [])
for g in G:
    md += [f"## {g['title']}\n", g['intro'] + '\n'] + [f"**{s['n']}.** {s['text']}\n\n![{plain(s['text'])}]({s['file']})\n" for s in g['steps']]
open(f'{D}/guide.md', 'w', encoding='utf-8').write('\n'.join(md))
rich = lambda t: re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html.escape(t))
page = f'''<!doctype html><html lang="{language(d)}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(title)}</title><style>
@page{{size:A4;margin:18mm 17mm}}body{{font:16px/1.55 Inter,system-ui,"Noto Sans","Noto Sans CJK SC",sans-serif;color:#1b2333;max-width:860px;margin:40px auto;padding:0 20px}}h1{{font-size:34px;line-height:1.15;letter-spacing:-.6px;margin:0 0 14px}}h2{{font-size:22px;margin:38px 0 6px;break-after:avoid}}
p{{margin:0 0 12px}}h2+p{{break-after:avoid}}.s{{break-inside:avoid;margin:18px 0 26px}}.t{{display:flex;gap:12px;align-items:baseline;margin-bottom:10px}}.n{{flex:none;width:28px;height:28px;border-radius:50%;background:{accent};color:#fff;font-weight:700;font-size:14px;line-height:28px;text-align:center}}img{{box-sizing:border-box;width:100%;border:1px solid #d9dee8;border-radius:8px;display:block}}
@media print{{body{{margin:0;padding:0;max-width:none;font-size:11pt}}img{{max-height:105mm;width:auto;max-width:100%}}}}</style><h1>{html.escape(title)}</h1>''' + (f'<p>{rich(intro)}</p>' if intro else '')
for g in G: page += f"<h2>{html.escape(g['title'])}</h2><p>{rich(g['intro'])}</p>" + ''.join(f'<div class="s"><div class="t"><span class="n">{s["n"]}</span><span>{rich(s["text"])}</span></div><img src="{s["file"]}" alt="{html.escape(plain(s["text"]), True)}"></div>' for s in g['steps'])
open(f'{D}/guide.html', 'w', encoding='utf-8').write(page + '</html>')
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch(); p = b.new_page(); p.goto('file://' + os.path.abspath(f'{D}/guide.html').replace('%', '%25').replace('#', '%23').replace('?', '%3F')); p.wait_for_load_state('networkidle')
    p.pdf(path=f'out/{name}-guide.pdf', prefer_css_page_size=True, print_background=True, display_header_footer=True, header_template='<span></span>', footer_template='<div style="font:8px sans-serif;color:#889;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>', tagged=True, outline=True); b.close()
import docx
from docx.shared import Cm, Pt, RGBColor
W = docx.Document(); sec = W.sections[0]; sec.page_width, sec.page_height = Cm(21), Cm(29.7); sec.left_margin = sec.right_margin = Cm(2); sec.top_margin = sec.bottom_margin = Cm(2)
W.core_properties.title = title; W.core_properties.author = ''; W.styles['Normal'].font.name = 'Calibri'; W.styles['Normal'].font.size = Pt(11)
def para(t, style=None, num=None):
    p = W.add_paragraph(style=style)
    if num: r = p.add_run(f'{num}.  '); r.bold = True; r.font.color.rgb = RGBColor.from_string(accent.lstrip('#').upper()) if re.fullmatch(r'#[0-9a-fA-F]{6}', accent) else None
    for i, x in enumerate(t.split('**')): p.add_run(x).bold = bool(i % 2)
    return p
W.add_heading(title, 0)
if intro: para(intro)
for g in G:
    W.add_heading(g['title'], 1); para(g['intro'])
    for s in g['steps']:
        para(s['text'], num=s['n']).paragraph_format.keep_with_next = True; w, h = s['picture'].size; q = min(17, 11.5 * w / h)
        W.add_picture(f'{D}/{s["file"]}', width=Cm(q)); W.inline_shapes[-1]._inline.docPr.set('descr', plain(s['text']))
W.save(f'out/{name}-guide.docx')
print(f'{n} steps in {len(G)} parts:'); [print('  ', os.path.abspath(x)) for x in (f'out/{name}-guide.docx', f'out/{name}-guide.pdf', f'{D}/guide.md', f'{D}/guide.html')]
print('Read it through: wording taken from the page can be clumsy. Put better words in demo.json ("guide") and run this again.')
