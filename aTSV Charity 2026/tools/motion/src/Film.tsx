import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate,
  staticFile, useCurrentFrame,
} from 'remotion';

export const FPS = 25;
export const TOTAL = 216; // 6s map + 202s rough_v2 + 8s end card
const CREAM = '#F5F0E6';
const SUN = '#F3D9A4';
const BG = '#1F1813';
const SHADOW = '0 2px 14px rgba(0,0,0,0.38), 0 0 3px rgba(0,0,0,0.25)';

// ---------- fonts (adidas, from repo) ----------
const FONTS = [
  {family: 'AdiLight', file: 'adineuepro_light.otf', key: 'light'},
  {family: 'AdiRegular', file: 'adineuepro_regular.otf', key: 'regular'},
  {family: 'AdiBold', file: 'adineuepro_bold.otf', key: 'bold'},
] as const;
type W = 'light' | 'regular' | 'bold';
const FAMILY: Record<W, string> = {light: 'AdiLight', regular: 'AdiRegular', bold: 'AdiBold'};

type Glyph = {adv: number; xMin: number; yMin: number; xMax: number; yMax: number};
type FM = {asc: number; desc: number; cap: number; xh: number; glyphs: Record<string, Glyph>};
type MapData = {
  provinces: string[]; qn: {path: string; bbox: number[]}; tb: {path: string; bbox: number[]};
  pin: [number, number]; islands: {hoangsa: [number, number][]; truongsa: [number, number][]}; vn: number[];
};

const useAssets = () => {
  const [st, setSt] = useState<{fm: Record<W, FM>; map: MapData} | null>(null);
  const [h] = useState(() => delayRender('fonts+data'));
  useEffect(() => {
    (async () => {
      for (const f of FONTS) {
        const ff = new FontFace(f.family, `url(${staticFile(f.file)})`);
        await ff.load();
        document.fonts.add(ff);
        if (!document.fonts.check(`40px ${f.family}`)) throw new Error(`font not loaded: ${f.file}`);
      }
      const fm = await (await fetch(staticFile('fontmetrics.json'))).json();
      const map = await (await fetch(staticFile('map.json'))).json();
      setSt({fm, map});
      continueRender(h);
    })().catch((e) => cancelRender(e));
  }, [h]);
  return st;
};

// ---------- Vietnamese letters missing from the adidas font: base glyph + drawn mark ----------
const COMPOSE: Record<string, [string, string[]]> = {
  'Ồ': ['Ô', ['graveRight']], 'Ả': ['A', ['hook']],
  'Ư': ['U', ['horn']], 'Ờ': ['O', ['horn', 'graveCap']],
  'ư': ['u', ['hornLow']], 'ờ': ['o', ['hornLow', 'graveLow']],
};
const STROKE: Record<W, number> = {light: 52, regular: 72, bold: 118};

const VnText: React.FC<{text: string; w: W; fm: Record<W, FM>; color?: string}> = ({text, w, fm, color = CREAM}) => {
  const m = fm[w];
  const base = (1000 - (m.asc + m.desc)) / 2 + m.asc; // baseline from top of 1em line box
  const capTop = base - m.cap;
  const xTop = base - m.xh;
  const sw = STROKE[w];
  return (
    <span style={{whiteSpace: 'pre-wrap'}}>
      {Array.from(text).map((ch, i) => {
        const c = COMPOSE[ch];
        if (!c) return <span key={i}>{ch}</span>;
        const [b, marks] = c;
        const g = m.glyphs[b];
        const cx = (g.xMin + g.xMax) / 2;
        const extra = marks.some((k) => k.startsWith('horn')) ? 70 : 0;
        const paths = marks.map((k) => {
          switch (k) {
            case 'graveRight': { const top = base - g.yMax; return `M${cx + 0.22 * g.adv},${top - 150} L${cx + 0.40 * g.adv},${top - 15}`; }
            case 'graveCap': return `M${cx - 70},${capTop - 230} L${cx + 50},${capTop - 70}`;
            case 'graveLow': return `M${cx - 70},${xTop - 230} L${cx + 50},${xTop - 70}`;
            case 'hook': { const b0 = capTop - 55; return `M${cx - 60},${b0 - 165} C${cx - 55},${b0 - 245} ${cx + 85},${b0 - 245} ${cx + 75},${b0 - 160} C${cx + 68},${b0 - 105} ${cx},${b0 - 115} ${cx},${b0 - 45}`; }
            case 'horn': return `M${g.xMax - sw * 0.6},${capTop + 70} Q${g.xMax + 60},${capTop + 45} ${g.xMax + 70},${capTop - 75}`;
            case 'hornLow': return `M${g.xMax - sw * 0.6},${xTop + 60} Q${g.xMax + 55},${xTop + 38} ${g.xMax + 65},${xTop - 70}`;
            default: return '';
          }
        });
        return (
          <span key={i} style={{position: 'relative', display: 'inline-block', lineHeight: 1, marginRight: `${extra / 1000}em`}}>
            {b}
            <svg viewBox={`0 0 ${g.adv + extra} 1000`} preserveAspectRatio="none"
              style={{position: 'absolute', left: 0, top: 0, width: `${(g.adv + extra) / 1000}em`, height: '1em', overflow: 'visible'}}>
              {paths.map((d, j) => <path key={j} d={d} stroke={color} strokeWidth={sw} fill="none" strokeLinecap="butt" />)}
            </svg>
          </span>
        );
      })}
    </span>
  );
};

// ---------- fade + 20px slide ----------
const ease = Easing.inOut(Easing.cubic);
const Fade: React.FC<{from: number; to: number; inDur?: number; outDur?: number; hold?: boolean; children: React.ReactNode; style?: React.CSSProperties}> =
  ({from, to, inDur = 0.7, outDur = 0.7, hold = false, children, style}) => {
    const t = useCurrentFrame() / FPS;
    if (t < from || t > to) return null;
    const a = interpolate(t, [from, from + inDur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
    const b = hold ? 1 : interpolate(t, [to - outDur, to], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
    const y = interpolate(a, [0, 1], [20, 0]);
    return <div style={{opacity: Math.min(a, b), transform: `translateY(${y}px)`, ...style}}>{children}</div>;
  };

const ActText: React.FC<{from: number; to: number; text: string}> = ({from, to, text}) => (
  <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 150}}>
    <Fade from={from} to={to} style={{
      fontFamily: FAMILY.light, fontSize: 54, color: CREAM, textShadow: SHADOW, letterSpacing: 1,
      textAlign: 'center', maxWidth: 1350, lineHeight: 1.25, textWrap: 'balance' as never,
    }}>{text}</Fade>
  </AbsoluteFill>
);

// ---------- map 0:00–0:06 ----------
const viewFor = (bb: number[], pad: number) => {
  const cx = (bb[0] + bb[2]) / 2, cy = (bb[1] + bb[3]) / 2;
  const w = Math.max(bb[2] - bb[0], (bb[3] - bb[1]) * 16 / 9) * pad;
  return {cx, cy, w};
};
const lerpView = (a: {cx: number; cy: number; w: number}, b: {cx: number; cy: number; w: number}, t: number) => {
  const lw = Math.exp(Math.log(a.w) + (Math.log(b.w) - Math.log(a.w)) * t);
  // keep zoom path visually straight: move centre in proportion to scale change
  const k = (a.w === b.w) ? t : (1 / a.w - 1 / lw) / (1 / a.w - 1 / b.w);
  return {cx: a.cx + (b.cx - a.cx) * k, cy: a.cy + (b.cy - a.cy) * k, w: lw};
};

const MapScene: React.FC<{map: MapData; fm: Record<W, FM>}> = ({map, fm}) => {
  const f = useCurrentFrame();
  if (f >= 6 * FPS) return null;
  const V0 = viewFor(map.vn, 1.12);
  const V1 = viewFor(map.qn.bbox, 2.6);
  const V2 = viewFor(map.tb.bbox, 3.2);
  const z1 = interpolate(f, [50, 100], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const z2 = interpolate(f, [100, 128], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const drift = interpolate(f, [0, 50], [1.03, 1], {extrapolateRight: 'clamp'});
  let v = f < 100 ? lerpView(V0, V1, z1) : lerpView(V1, V2, z2);
  v = {...v, w: v.w * (f < 50 ? drift : 1) * interpolate(f, [128, 150], [1, 0.97], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})};
  const h = v.w * 9 / 16;
  const vx = v.cx - v.w / 2, vy = v.cy - h / 2;
  const toScreen = (p: [number, number]) => [(p[0] - vx) / v.w * 1920, (p[1] - vy) / h * 1080];
  const qnA = interpolate(f, [55, 90], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const tbA = interpolate(f, [105, 125], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const islA = interpolate(f, [8, 22, 45, 62], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const pinA = interpolate(f, [108, 124], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const glow = 0.75 + 0.25 * Math.sin(f / FPS * Math.PI * 1.6);
  const out = interpolate(f, [135, 150], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const unit = v.w / 1920; // svg units per pixel
  const [px, py] = toScreen(map.pin);
  const centroid = (pts: [number, number][]) => [pts.reduce((s, p) => s + p[0], 0) / pts.length, Math.min(...pts.map((p) => p[1]))] as [number, number];
  const hs = toScreen(centroid(map.islands.hoangsa));
  const ts = toScreen(centroid(map.islands.truongsa));
  const label = {fontFamily: FAMILY.light, color: CREAM, textShadow: SHADOW, position: 'absolute' as const};
  return (
    <AbsoluteFill style={{opacity: out}}>
      <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 45%, #2B2119 0%, ${BG} 60%, #140F0B 100%)`}} />
      <svg viewBox={`${vx} ${vy} ${v.w} ${h}`} width={1920} height={1080} style={{position: 'absolute'}}>
        {map.provinces.map((d, i) => (
          <path key={i} d={d} fill="#2E241C" stroke="#E9DFC8" strokeOpacity={0.5} strokeWidth={0.8} vectorEffect="non-scaling-stroke" />
        ))}
        <path d={map.qn.path} fill={SUN} fillOpacity={0.28 * qnA} stroke={SUN} strokeOpacity={0.9 * qnA} strokeWidth={1.6} vectorEffect="non-scaling-stroke" />
        <path d={map.tb.path} fill={SUN} fillOpacity={0.35 * tbA} stroke={CREAM} strokeOpacity={tbA} strokeWidth={1.4} vectorEffect="non-scaling-stroke" />
        {[...map.islands.hoangsa, ...map.islands.truongsa].map((p, i) => (
          <circle key={i} cx={p[0]} cy={p[1]} r={3.2 * unit} fill={CREAM} fillOpacity={0.9} />
        ))}
      </svg>
      <div style={{...label, left: hs[0] + 18, top: hs[1] - 52, fontSize: 30, opacity: islA, letterSpacing: 1}}>
        <VnText text="Hoàng Sa" w="light" fm={fm} />
      </div>
      <div style={{...label, left: ts[0] + 18, top: ts[1] - 48, fontSize: 30, opacity: islA, letterSpacing: 1}}>
        <VnText text="Trường Sa" w="light" fm={fm} />
      </div>
      <div style={{position: 'absolute', left: px - 9, top: py - 9, width: 18, height: 18, borderRadius: 9, background: SUN, opacity: pinA,
        boxShadow: `0 0 ${18 * glow}px ${6 * glow}px rgba(243,217,164,0.55), 0 0 ${48 * glow}px ${16 * glow}px rgba(243,217,164,0.22)`}} />
      <div style={{...label, left: px + 34, top: py - 34 + interpolate(pinA, [0, 1], [20, 0]), opacity: interpolate(f, [114, 132], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease}),
        fontFamily: FAMILY.regular, fontSize: 46, letterSpacing: 5}}>
        <VnText text="TRÀ BỒNG, QUẢNG NGÃI" w="regular" fm={fm} />
      </div>
    </AbsoluteFill>
  );
};

// ---------- end card 3:28–3:36 ----------
const EndCard: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  if (t < 208) return null;
  const bg = interpolate(t, [208, 208.8], [0, 1], {extrapolateRight: 'clamp', easing: ease});
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: bg, background: `radial-gradient(ellipse at 50% 40%, #2B2119 0%, ${BG} 65%, #140F0B 100%)`}} />
      <AbsoluteFill style={{alignItems: 'center', paddingTop: 170}}>
        <Fade from={208.5} to={TOTAL} hold style={{fontFamily: FAMILY.bold, fontSize: 78, color: CREAM, letterSpacing: 4, textShadow: SHADOW}}>
          LET'S KEEP THE WARMTH GOING.
        </Fade>
        <Fade from={209.3} to={TOTAL} hold style={{fontFamily: FAMILY.light, fontSize: 44, color: SUN, marginTop: 22, textShadow: SHADOW}}>
          Be part of our next journey.
        </Fade>
        <Fade from={210} to={TOTAL} hold style={{marginTop: 60, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
          <div id="qr-slot" style={{width: 320, height: 320, border: `3px dashed ${CREAM}`, borderRadius: 12, display: 'flex',
            alignItems: 'center', justifyContent: 'center', fontFamily: FAMILY.light, fontSize: 34, color: CREAM, background: 'rgba(245,240,230,0.06)'}}>
            [QR CODE]
          </div>
          <div style={{fontFamily: FAMILY.bold, fontSize: 40, color: CREAM, letterSpacing: 8, marginTop: 28, textShadow: SHADOW}}>SCAN TO GIVE</div>
        </Fade>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- timeline (matches VO_TIMING.md "Chữ trên màn hình") ----------
const ACT_TEXT: [number, number, string][] = [
  [11, 16, 'Somewhere beyond the mountains, there are little lives with big dreams.'],
  [42, 47, 'Every child deserves to feel safe, warm and loved.'],
  [108, 112, 'A simple gift. A meaningful moment.'],
  [142, 146, 'Together, we can make a difference.'],
  [202, 208, "Our journey doesn't end here. The next chapter starts with us."],
];

export const Film: React.FC = () => {
  const a = useAssets();
  if (!a) return null;
  return (
    <AbsoluteFill style={{backgroundColor: 'transparent'}}>
      <MapScene map={a.map} fm={a.fm} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <Fade from={6.3} to={10.3} inDur={0.8} outDur={0.8} style={{fontFamily: FAMILY.bold, fontSize: 94, color: CREAM, letterSpacing: 6,
          textShadow: SHADOW, textAlign: 'center', lineHeight: 1.15}}>
          A LITTLE WARMTH.<br />A BIGGER HOPE.
        </Fade>
      </AbsoluteFill>
      {ACT_TEXT.map(([f, t, s]) => <ActText key={f} from={f} to={t} text={s} />)}
      <EndCard />
    </AbsoluteFill>
  );
};
