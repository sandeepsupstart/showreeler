#!/usr/bin/env bash
# render.sh <project> [part-number ...]: renders the parts (all if none are named), joins them, adds the voice -> out/<name>.mp4
#   --join                          joins the parts already rendered with a new voice, without rendering again
#   --format vertical | square      the same film for phones and social feeds -> out/<name>-vertical.mp4
#   --captions | --no-captions      subtitles in the picture. On by default for vertical and square, which are mostly watched without sound
set -euo pipefail
export PATH="${DEMO_VIDEO_HOME:-$HOME/.showreeler}/bin:$PATH"; PY="${DEMO_VIDEO_HOME:-$HOME/.showreeler}/venv/bin/python"
P="$(cd "${1:?usage: render.sh <project> [part ...]}" && pwd)"; shift; J=0; F=; C=; PARTS=()
while [ $# -gt 0 ]; do case "$1" in --join) J=1;; --format) F="${2:?--format needs wide, vertical or square}"; shift;; --captions) C=true;; --no-captions) C=false;; [0-9]*) PARTS+=("$1");; *) echo "unknown: $1"; exit 1;; esac; shift; done
HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$P"; [ -f out/voice.wav ] || { echo "run mix.py first"; exit 1; }
grep -q useShape remotion/src/ui.tsx || { echo "This project's remotion/src is from an older version: run setup.sh again"; exit 1; }
INFO="$("$PY" - "$HERE" "$C" ${F:+--format "$F"} <<'Y'
import json,os,sys
sys.path.insert(0,sys.argv[1]); from common import filmed_as,read,shape,filename,SHAPES
d=read('demo.json'); T=read('media/timeline.json'); K=read('media/takes.json',{}); f=shape(d); w,h=SHAPES[f]
S=[s for q in T['sections'] for s in q['shots'] if 'card' not in s and (s['id'] not in K or K[s['id']]['frames']<s['dur'] or K[s['id']].get('plan')!=filmed_as(d,s))]
m=[s['id'] for s in S if 'steps' in s]; r=[s['id'] for s in S if 'steps' not in s]
if S: sys.exit('not ready, or changed since (timing, steps or hidden text).'+(' Film these again: '+' '.join(m) if m else '')+(' Run footage.py for: '+' '.join(r) if r else ''))
c={'true':True,'false':False}.get(sys.argv[2],d.get('captions',f!='wide'))
print(T['count'],filename(d,f),f,json.dumps(dict(w=w,h=h,captioned=c),separators=(',',':')))
Y
)" || exit 1
read -r N NAME F SET <<< "$INFO"; [ "$F" = wide ] && K=part || K="part-$F-"
if [ $J = 0 ]; then
  B="$P/out/bundle-$F"; rm -rf "$B"
  (cd remotion && npx remotion bundle src/index.ts --out-dir="$B" --public-dir="$P/media" --log=error >/dev/null
  for n in ${PARTS[@]+"${PARTS[@]}"} $([ ${#PARTS[@]} -gt 0 ] || seq 1 "$N"); do
    npx remotion render "$B" Section "$P/out/$K$n.mp4" --props="{\"idx\":$n,${SET#\{}" --muted --crf=17 --log=error >/dev/null; echo "part $n of $N rendered"
  done); rm -rf "$B"
fi
cd out; : > "$K.txt"; for n in $(seq 1 "$N"); do [ -f "$K$n.mp4" ] || { echo "part $n is missing"; exit 1; }; echo "file '$K$n.mp4'" >> "$K.txt"; done
ffmpeg -v error -y -f concat -safe 0 -i "$K.txt" -i voice.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart "$NAME.mp4"; rm "$K.txt"
cp captions.srt "$NAME.srt"; cp captions.vtt "$NAME.vtt"; echo "WROTE $P/out/$NAME.mp4"
