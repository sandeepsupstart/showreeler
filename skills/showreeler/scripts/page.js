// Runs in every page and frame before the product's own code: masks private text, draws the pointer, helps the camera.
(cfg => {
  if (window.__demo) return;
  const rep = cfg.replace.map(([a, b]) => [new RegExp(a, 'gi'), b]), blur = cfg.blur.map(a => new RegExp(a, 'i'));
  const fix = n => {
    const p = n.parentElement, v = n.nodeValue; if (!p || !v || !v.trim() || /^(SCRIPT|STYLE)$/.test(p.tagName)) return;
    let o = v; for (const [a, b] of rep) o = o.replace(a, b); if (o !== v) n.nodeValue = o;
    if (blur.some(b => b.test(o))) { p.style.filter = 'blur(7px)'; p.dataset.demoBlur = '1'; }
    else if (p.dataset.demoBlur) { p.style.filter = ''; delete p.dataset.demoBlur; }
  };
  const walk = r => { if (r.nodeType === 3) return fix(r); const w = document.createTreeWalker(r, 4), a = []; while (w.nextNode()) a.push(w.currentNode); a.forEach(fix); };
  // text typed into fields is not a page change, so fields are looked at before every picture
  const fields = () => document.querySelectorAll('input,textarea,select').forEach(n => {
    for (const k of ['value', 'placeholder']) { const v = n[k]; if (v && (blur.some(b => b.test(v)) || rep.some(([a]) => (a.lastIndex = 0, a.test(v))))) n.style.filter = 'blur(7px)'; } });
  new MutationObserver(m => m.forEach(x => x.type === 'characterData' ? fix(x.target) : x.addedNodes.forEach(walk))).observe(document, { subtree: true, childList: true, characterData: true });
  const scroller = (x, y) => { for (let p = document.elementFromPoint(x, y); p; p = p.parentElement) if (p.scrollHeight > p.clientHeight + 40 && /(auto|scroll|overlay)/.test(getComputedStyle(p).overflowY)) return p; return document.scrollingElement; };
  let cur, sc, ring;
  const add = (css, html) => { const e = document.createElement('div'); e.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;' + css; e.innerHTML = html || ''; document.documentElement.appendChild(e); return e; };
  window.__demo = {
    frame(x, y, press) {
      if (!cur || !cur.isConnected) {
        const s = document.createElement('style'); s.textContent = '::-webkit-scrollbar{display:none}*{caret-color:transparent!important;scroll-behavior:auto!important;cursor:none!important}'; document.documentElement.appendChild(s);
        cur = add('', '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M4 2l15 12h-8l-4.5 7z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>'); ring = add(`width:40px;height:40px;border-radius:50%;border:3px solid ${cfg.accent};box-sizing:border-box`);
      }
      cur.style.transform = `translate(${x - 5}px,${y - 2.5}px)`; ring.style.opacity = press ? 1 - press : 0; ring.style.transform = `translate(${x - 20}px,${y - 20}px) scale(${.3 + press})`; fields();
    },
    grab(x, y) { sc = scroller(x, y); return [sc.scrollTop, sc.scrollHeight - sc.clientHeight]; },
    scroll(v) { sc.scrollTop = v; },
    hit(x, y) { const e = document.elementFromPoint(x, y), b = e && (e.closest('button,a,[role=button],[role=menuitem],[role=tab],[role=switch],[role=checkbox],input,label,summary') || e);
      return b ? { text: (b.innerText || b.value || b.getAttribute('aria-label') || b.title || '').trim().slice(0, 80), label: b.getAttribute('aria-label') || '', submit: b.type === 'submit' && !!b.form, toggle: /^(checkbox|radio)$/.test((b.control || b).type) || /^(switch|checkbox)$/.test(b.getAttribute('role') || ''), button: b.tagName === 'BUTTON' || b.getAttribute('role') === 'button' } : { text: '', label: '' }; },
    box(e) { for (let p = e; p && p !== document.body; p = p.parentElement) { const r = p.getBoundingClientRect(), s = getComputedStyle(p); if (r.width > 280 && r.height > 70 && (parseFloat(s.borderTopWidth) > 0 || s.boxShadow !== 'none')) { e = p; break; } }
      const r = e.getBoundingClientRect(), t = Math.max(0, r.top), b = Math.min(innerHeight, r.bottom); return [r.left - 16, t - 14, r.width + 32, Math.max(200, b - t) + 28]; },
  };
})(__CFG__);
