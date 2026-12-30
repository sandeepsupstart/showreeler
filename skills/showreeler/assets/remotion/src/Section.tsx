import React from 'react';
import { AbsoluteFill, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from 'remotion';
import { Bg, BrandCtx, ease, Logo, useBrand, useIn, useShape, type Brand } from './ui';
import { CardView, type Card } from './Cards';
type Rect = number[] | null;
type Mark = { kind: string; at: number; still: number; rect: Rect };
type Take = { clip: string; vw: number; vh: number; zooms: { at: number; rect: Rect }[]; marks?: Mark[] };
type Shot = { id: string; from: number; dur: number; callout: string; badge: string; card?: Card };
type Sec = { idx: number; title: string; head: number; start: number; dur: number; shots: Shot[] };
export type Props = { idx: number; w?: number; h?: number; captioned?: boolean; captions?: [number, number, string][]; sec?: Sec; takes?: Record<string, Take>; brand?: Brand; count?: number };
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

/** The film inside a window of w by h: moves from one place to the next, each as [scale, x, y]. */
const Film: React.FC<{ t: Take; w: number; h: number; path: { at: number; to: number[] }[]; from: number[] }> = ({ t, w, h, path, from }) => {
  const f = useCurrentFrame(), b = useBrand(); let c = from;
  for (const p of path) { const q = ease(f, p.at, p.at + 30); c = c.map((v, i) => v + (p.to[i] - v) * q); }
  return <div style={{ width: w, height: h, borderRadius: 14, overflow: 'hidden', background: b.panel, boxShadow: '0 24px 70px rgba(0,0,0,.4)' }}><div style={{ width: t.vw, height: t.vh, transformOrigin: '0 0', transform: `translate(${c[1]}px,${c[2]}px) scale(${c[0]})` }}><OffthreadVideo muted src={staticFile(t.clip)} style={{ width: t.vw, height: t.vh, display: 'block' }} /></div></div>;
};
/** Puts the middle of r in the middle of the window, without showing past the picture's edges. */
const place = (t: Take, w: number, h: number, k: number, r: number[]) => {
  const at = (win: number, full: number, mid: number) => full <= win ? (win - full) / 2 : clamp(win / 2 - mid, win - full, 0);
  return [k, at(w, t.vw * k, (r[0] + r[2] / 2) * k), at(h, t.vh * k, (r[1] + r[3] / 2) * k)];
};
/** Wide video shows the whole screen, and moves in only where the script says so. */
const whole = (t: Take, w: number, h: number) => {
  const k = w / t.vw, all = [k, 0, 0];
  return { from: all, path: t.zooms.map(z => ({ at: z.at, to: z.rect ? place(t, w, h, k * clamp(Math.min(t.vw / z.rect[2], t.vh / z.rect[3]) * .94, 1, 1.75), z.rect) : all })) };
};
/** Tall and square video can't show the whole screen at a readable size, so the window follows what each step points at. */
const follow = (t: Take, w: number, h: number) => {
  const fill = Math.max(w / t.vw, h / t.vh), fit = Math.min(w / t.vw, h / t.vh), mid = [0, t.vh / 2, t.vw, 0];
  const see = (r: number[]) => { const z = Math.min(w / r[2], h / r[3]) * .94; return place(t, w, h, clamp(z, fit, Math.max(fill, Math.min(z, fill * 1.35))), r); };
  // something wider than the window (a heading's box spans the page): start at its left edge, where the words are
  const wide = w / fill, look = (r: number[]) => place(t, w, h, fill, r[2] > wide * .9 ? [r[0] - wide * .04, r[1], wide, r[3]] : r);
  const M = (t.marks ?? []).filter(m => m.rect), path: { at: number; to: number[] }[] = [];
  M.forEach((m, i) => {
    const z = t.zooms.find(q => q.rect && Math.abs(q.at - m.at) < 3);
    path.push({ at: m.at, to: z ? see(z.rect!) : look(m.rect!) });
    // once a click has landed, look at the page it opened: at the next thing pointed at, or the middle
    if (m.kind === 'click') path.push({ at: m.still + 16, to: look(M[i + 1]?.rect ?? mid) });
  });
  return { from: path.length ? path[0].to : look(mid), path: path.slice(1) };
};
const Screen: React.FC<{ s: Shot; t: Take; title: string; captioned: boolean }> = ({ s, t, title, captioned }) => {
  const b = useBrand(), c = useIn(14), { w, h, wide, tall } = useShape();
  const badge = s.badge && <div style={{ fontSize: 24, fontWeight: 600, color: b.background, background: b.accent, borderRadius: 8, padding: '5px 14px', whiteSpace: 'nowrap' }}>{s.badge}</div>;
  if (wide) {
    const k = Math.min(1640 / t.vw, (captioned ? 830 : 922) / t.vh), W = t.vw * k, H = t.vh * k, X = (w - W) / 2, barX = Math.min(X, 300);
    return <Bg><div style={{ position: 'absolute', left: X, top: 36 }}><Film t={t} w={W} h={H} {...whole(t, W, H)} /></div>
      <div style={{ position: 'absolute', left: barX, right: barX, top: 36 + H + (captioned ? 18 : 26), display: 'flex', alignItems: 'center', gap: 18 }}>
        {s.callout && <div style={{ width: 6, height: 42, borderRadius: 3, background: b.accent, opacity: c }} />}<div style={{ fontSize: 38, fontWeight: 600, opacity: c }}>{s.callout}</div>{badge}
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 16, fontSize: 24, color: b.muted }}>{title}<Logo h={30} /></div>
      </div></Bg>;
  }
  const W = w - 80, H = tall ? 1010 : 690, top = tall ? 400 : 170, portrait = t.vh > t.vw, K = portrait ? Math.min(W / t.vw, H / t.vh) : 0, FW = portrait ? t.vw * K : W, FH = portrait ? t.vh * K : H;
  return <Bg>
    <div style={{ position: 'absolute', left: 40, right: 40, top: tall ? 170 : 30, height: top - (tall ? 170 : 30) - 24, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', gap: tall ? 16 : 6 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14, fontSize: tall ? 30 : 24, color: b.muted }}><Logo h={tall ? 36 : 28} />{title}<span style={{ marginLeft: 'auto' }}>{badge}</span></div>
      {s.callout && <div style={{ fontSize: tall ? 58 : 42, fontWeight: 700, lineHeight: 1.12, letterSpacing: -1, opacity: c }}>{s.callout}</div>}
    </div>
    <div style={{ position: 'absolute', left: (w - FW) / 2, top }}><Film t={t} w={FW} h={FH} {...(portrait ? whole(t, FW, FH) : follow(t, W, H))} /></div></Bg>;
};
const Head: React.FC<{ s: Sec; n: number }> = ({ s, n }) => { const b = useBrand(), a = useIn(4), c = useIn(12), f = useCurrentFrame(), { pad, wide } = useShape(); return <Bg><AbsoluteFill style={{ justifyContent: 'center', padding: `0 ${pad + 10}px`, opacity: 1 - ease(f, s.head - 10, s.head) }}><div style={{ fontSize: 32, color: b.accent, fontWeight: 600, opacity: a }}>{n > 1 && `${s.idx} / ${n}`}</div><div style={{ fontSize: wide ? 92 : 80, fontWeight: 700, letterSpacing: -3, lineHeight: 1.08, marginTop: 18, opacity: c }}>{s.title}</div></AbsoluteFill></Bg>; };
const Captions: React.FC<{ C: [number, number, string][] }> = ({ C }) => {
  const f = useCurrentFrame(), b = useBrand(), { w, wide, tall } = useShape(), c = C.find(x => f >= x[0] && f < x[1]); if (!c) return null;
  return <div style={{ fontFamily: b.font, position: 'absolute', left: wide ? 160 : 50, right: wide ? 160 : 50, ...(tall ? { top: 1450 } : { bottom: wide ? 22 : 30, minHeight: wide ? 0 : 150 }), display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontSize: wide ? 40 : tall ? 50 : 42, fontWeight: 600, lineHeight: 1.28, color: b.text, textWrap: 'balance' as any, maxWidth: w }}>{c[2]}</div>;
};
export const Section: React.FC<Props> = ({ sec, takes = {}, brand = {}, count = 1, captions = [], captioned = false }) => { const s = sec!; return <BrandCtx.Provider value={brand}><Bg />
  {s.head > 0 && <Sequence durationInFrames={s.head}><Head s={s} n={count} /></Sequence>}
  {s.shots.map(h => <Sequence key={h.id} from={h.from} durationInFrames={h.dur}>{h.card ? <CardView c={h.card} dur={h.dur} low={captioned ? 110 : 0} /> : <Screen s={h} t={takes[h.id]} title={s.title} captioned={captioned} />}</Sequence>)}
  {captioned && <Captions C={captions} />}
</BrandCtx.Provider>; };
