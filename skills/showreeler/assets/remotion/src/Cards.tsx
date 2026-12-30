import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { Bg, ease, Logo, useBrand, useIn, useShape } from './ui';
export type Item = { title: string; text?: string; at: number };
export type Card = { type: string; eyebrow?: string; title?: string; items?: Item[] };
type P = { c: Card; low: number };   // low: room kept at the bottom for subtitles
const Rise: React.FC<{ at: number; style?: React.CSSProperties; children: React.ReactNode }> = ({ at, style, children }) => { const p = useIn(at); return <div style={{ opacity: p, transform: `translateY(${(1 - p) * 24}px)`, ...style }}>{children}</div>; };
const Body: React.FC<P & { children: React.ReactNode }> = ({ c, low, children }) => {
  const b = useBrand(), { pad, wide, tall } = useShape();
  return <Bg><AbsoluteFill style={{ justifyContent: 'center', padding: `0 ${pad}px ${tall ? 380 : low + (low && !wide ? 60 : 0)}px` }}>
    <div style={{ marginBottom: wide ? 56 : 44 }}>{c.eyebrow && <Rise at={0} style={{ fontSize: 30, color: b.accent, fontWeight: 600 }}>{c.eyebrow}</Rise>}<Rise at={5} style={{ fontSize: wide ? 72 : 64, fontWeight: 700, lineHeight: 1.1, letterSpacing: -2, marginTop: 12, maxWidth: 1560 }}>{c.title}</Rise></div>
    {children}</AbsoluteFill></Bg>;
};
const Centre: React.FC<P & { dur: number; end?: boolean }> = ({ c, low, dur, end }) => { const b = useBrand(), f = useCurrentFrame(), { wide, tall, pad } = useShape(); return <Bg><AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', textAlign: 'center', gap: 26, padding: `0 ${pad + 20}px ${tall ? 200 : low}px`, opacity: end ? 1 - ease(f, dur - 24, dur - 2) : 1 }}><Rise at={2}><Logo h={130} /></Rise><Rise at={12} style={{ fontSize: wide ? 118 : 104, fontWeight: 700, letterSpacing: -4, lineHeight: 1.05 }}>{c.title}</Rise>{c.eyebrow && <Rise at={26} style={{ fontSize: 40, color: b.muted }}>{c.eyebrow}</Rise>}{end && b.url && <Rise at={38} style={{ fontSize: 42, color: b.accent, fontWeight: 600, marginTop: 20 }}>{b.url}</Rise>}</AbsoluteFill></Bg>; };
const List: React.FC<P> = p => { const b = useBrand(), it = p.c.items ?? [], small = it.length > 4; return <Body {...p}>{it.map((i, k) => <Rise key={k} at={i.at} style={{ display: 'flex', gap: 30, background: b.panel, borderRadius: 18, padding: small ? '18px 32px' : '28px 36px', marginBottom: small ? 14 : 22 }}>{p.c.type === 'steps' && <div style={{ fontSize: 38, fontWeight: 700, color: b.accent, minWidth: 40 }}>{k + 1}</div>}<div><div style={{ fontSize: small ? 34 : 40, fontWeight: 600 }}>{i.title}</div>{i.text && <div style={{ fontSize: 28, color: b.muted, marginTop: 6 }}>{i.text}</div>}</div></Rise>)}</Body>; };
const Pairs: React.FC<P> = p => { const b = useBrand(), { wide } = useShape(); return <Body {...p}>{(p.c.items ?? []).map((i, k) => <Rise key={k} at={i.at} style={{ display: 'grid', gridTemplateColumns: wide ? '1fr 90px 1fr' : '1fr 60px 1fr', alignItems: 'center', padding: '30px 0', borderTop: `2px solid ${b.panel}`, fontSize: wide ? 40 : 34 }}><div style={{ color: b.muted }}>{i.title}</div><div style={{ color: b.accent }}>→</div><div style={{ fontWeight: 600 }}>{i.text}</div></Rise>)}</Body>; };
/** Numbered stops on a line: across a wide picture, down a tall or square one. */
const Flow: React.FC<P> = p => {
  const b = useBrand(), f = useCurrentFrame(), { wide } = useShape(), it = p.c.items ?? [], n = Math.max(1, it.length), a = it[0]?.at ?? 0, done = `${ease(f, a, Math.max(it.length ? it[n - 1].at : 1, a + 1)) * 100}%`;
  const dot = (k: number) => <div style={{ flex: 'none', width: 66, height: 66, borderRadius: 33, margin: wide ? '0 auto' : 0, background: b.accent, color: b.background, fontSize: 32, fontWeight: 700, lineHeight: '66px', textAlign: 'center' }}>{k + 1}</div>;
  const text = (i: Item) => <div><div style={{ fontSize: wide ? 34 : 40, fontWeight: 600, marginTop: wide ? 24 : 6 }}>{i.title}</div>{i.text && <div style={{ fontSize: 26, color: b.muted, marginTop: 8, lineHeight: 1.35 }}>{i.text}</div>}</div>;
  return <Body {...p}><div style={{ position: 'relative', display: 'grid', marginTop: wide ? 40 : 0, ...(wide ? { gridTemplateColumns: `repeat(${n},1fr)` } : { gridTemplateRows: `repeat(${n},1fr)`, minHeight: n * 130 }) }}>
    <div style={{ position: 'absolute', background: b.panel, ...(wide ? { top: 30, left: `${50 / n}%`, right: `${50 / n}%`, height: 6 } : { left: 30, top: 33, bottom: `calc(${100 / n}% - 33px)`, width: 6 }) }}><div style={{ background: b.accent, ...(wide ? { height: 6, width: done } : { width: 6, height: done }) }} /></div>
    {it.map((i, k) => <Rise key={k} at={i.at} style={{ position: 'relative', ...(wide ? { textAlign: 'center', padding: '0 14px' } : { display: 'flex', gap: 30 }) }}>{dot(k)}{text(i)}</Rise>)}</div></Body>;
};
export const CardView: React.FC<P & { dur: number }> = p => p.c.type === 'title' || p.c.type === 'end' ? <Centre {...p} end={p.c.type === 'end'} /> : p.c.type === 'pairs' ? <Pairs {...p} /> : p.c.type === 'flow' ? <Flow {...p} /> : <List {...p} />;
