import React from 'react';
import { Composition, staticFile } from 'remotion';
import { Section, type Props } from './Section';
const get = async (f: string, or: any) => { const r = await fetch(staticFile(f)); return r.ok ? r.json() : or; };
export const Root: React.FC = () => (
  <Composition id="Section" component={Section} width={1920} height={1080} fps={30} durationInFrames={300} defaultProps={{ idx: 1 } as Props}
    calculateMetadata={async ({ props }) => {
      const t = await get('timeline.json', null), takes = await get('takes.json', {}), sec = t.sections[props.idx - 1];
      const captions = props.captioned ? (await get('captions.json', [])).filter((c: any) => c[1] > sec.start && c[0] < sec.start + sec.dur).map((c: any) => [c[0] - sec.start, c[1] - sec.start, c[2]]) : [];
      return { width: props.w ?? 1920, height: props.h ?? 1080, durationInFrames: sec.dur, props: { ...props, sec, takes, captions, brand: t.brand, count: t.count } };
    }} />
);
