import React, { createContext, useContext } from 'react';
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { loadFont } from '@remotion/google-fonts/Inter';
const inter = loadFont('normal', { weights: ['400', '500', '600', '700'], subsets: ['latin', 'latin-ext'] }).fontFamily + ', "Noto Sans", "Kohinoor Devanagari", "Noto Sans Devanagari", "Hiragino Sans", "Noto Sans CJK JP", "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif';
export type Brand = { background?: string; panel?: string; text?: string; muted?: string; accent?: string; font?: string; logo?: string; url?: string };
const base = { background: '#0E1320', panel: '#1A2236', text: '#F4F6FB', muted: '#A9B4CC', accent: '#4C8DFF', font: '', logo: '', url: '' };
export const BrandCtx = createContext<Brand>({});
export const useBrand = () => { const b = { ...base, ...useContext(BrandCtx) }; return { ...b, font: b.font ? `${b.font}, ${inter}` : inter }; };
// the picture's shape: everything that is laid out asks here
export const useShape = () => { const { width: w, height: h } = useVideoConfig(); return { w, h, tall: h > w, wide: w > h, pad: w > h ? 140 : 70 }; };
export const useIn = (at: number, d = 18) => { const f = useCurrentFrame(); const { fps } = useVideoConfig(); return f < at ? 0 : spring({ frame: f - at, fps, config: { damping: 200 }, durationInFrames: d }); };
export const ease = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic) });
export const Logo: React.FC<{ h: number }> = ({ h }) => { const b = useBrand(); return b.logo ? <Img src={staticFile(b.logo)} style={{ height: h }} /> : null; };
export const Bg: React.FC<{ children?: React.ReactNode }> = ({ children }) => { const b = useBrand(); return <AbsoluteFill style={{ background: b.background, color: b.text, fontFamily: b.font }}>{children}</AbsoluteFill>; };
