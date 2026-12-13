import React from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate, Easing, random} from 'remotion';
import captions from './data/captions.json';

// ── Brand system (from the Hussein Tahhan visual identity) ──────────────────────
export const C = {
  navy: '#080814', deep: '#111A2E', violet: '#6548FF', blue: '#3138FF', red: '#F04452', ice: '#F0F2F8',
  gold: '#D9B86C', goldDeep: '#A8823A',
};
export const EN = 'SpaceGrotesk', AR = 'PlexArabic';
const FPS = 30;
export const SPEECH = 51.94;
export const TOTAL = SPEECH + 4.5;
const f = (s: number) => Math.round(s * FPS);
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const ramp = (t: number, a: number, b: number, from = 0, to = 1) => interpolate(t, [a, b], [from, to], {...clamp, easing: ease});

export const Fonts = () => (
  <style>{`
  @font-face{font-family:${EN};src:url(${staticFile('SpaceGrotesk-400.ttf')});font-weight:400}
  @font-face{font-family:${EN};src:url(${staticFile('SpaceGrotesk-500.ttf')});font-weight:500}
  @font-face{font-family:${EN};src:url(${staticFile('SpaceGrotesk-700.ttf')});font-weight:700}
  @font-face{font-family:${AR};src:url(${staticFile('IBMPlexSansArabic-500.ttf')});font-weight:500}
  @font-face{font-family:${AR};src:url(${staticFile('IBMPlexSansArabic-600.ttf')});font-weight:600}
  @font-face{font-family:${AR};src:url(${staticFile('IBMPlexSansArabic-700.ttf')});font-weight:700}
  `}</style>
);

// ── A-roll camera: jump-cut scale changes + punch-ins on emphasis ────────────────
const CUTS = [0, 15.59, 20.44, 32.02, 35.41, 40.19, 46.04, SPEECH];
const BASE = [1.0, 1.08, 1.0, 1.1, 1.0, 1.07, 1.0];
const PUNCH: [number, number, number][] = [ // start, end, extra scale
  [2.2, 4.44, 0.1], [18.78, 20.44, 0.08], [29.42, 32.02, 0.08], [44.49, 46.04, 0.06], [49.82, SPEECH, 0.06],
];
const ARoll: React.FC = () => {
  const fr = useCurrentFrame(); const t = fr / FPS;
  let seg = CUTS.findIndex((c, i) => t >= c && t < CUTS[i + 1]); if (seg < 0) seg = BASE.length - 1;
  let s = BASE[seg];
  for (const [a, b, k] of PUNCH) s += k * ramp(t, a, a + 0.22) * (1 - ramp(t, b - 0.01, b));
  if (seg === 6) s += 0.1 * ramp(t, 46.04, SPEECH, 0, 1); // slow push on the closing line
  return (
    <AbsoluteFill style={{transform: `scale(${s})`, transformOrigin: '50% 34%'}}>
      <OffthreadVideo src={staticFile('aroll.mp4')} muted style={{width: '100%', height: '100%'}} />
    </AbsoluteFill>
  );
};

// ── B-roll ─────────────────────────────────────────────────────────────────────
type B = {name: string; a: number; b: number; mode: 'full' | 'band' | 'panel'};
const BROLL: B[] = [
  {name: 'city', a: 0, b: 1.22, mode: 'full'},
  {name: 'founders', a: 4.44, b: 6.56, mode: 'full'},
  {name: 'ecom', a: 6.56, b: 8.74, mode: 'full'},
  {name: 'ai_copilot', a: 8.74, b: 9.92, mode: 'panel'},
  {name: 'ai_analyze', a: 9.92, b: 11.7, mode: 'panel'},
  {name: 'markets1', a: 11.7, b: 13.6, mode: 'band'},
  {name: 'markets_orb', a: 13.6, b: 15.59, mode: 'panel'},
  {name: 'teach', a: 23.04, b: 24.68, mode: 'full'},
  {name: 'practice', a: 27.98, b: 29.42, mode: 'full'},
  {name: 'anywhere', a: 38.8, b: 40.19, mode: 'panel'},
];
const BRollClip: React.FC<{b: B}> = ({b}) => {
  const fr = useCurrentFrame(); const t = fr / FPS; const d = b.b - b.a;
  const settle = 1.08 - 0.08 * ramp(t, 0, 0.35);
  const drift = 1 + 0.04 * (t / d);
  const flash = b.a === 0 ? 0 : 1 - ramp(t, 0, 0.12);
  const vid = <OffthreadVideo src={staticFile(`broll/${b.name}.mp4`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />;
  if (b.mode === 'full') return (
    <AbsoluteFill style={{transform: `scale(${settle * drift})`}}>
      {vid}
      <AbsoluteFill style={{background: `rgba(240,242,248,${0.35 * flash})`}} />
    </AbsoluteFill>
  );
  if (b.mode === 'panel') return ( // 4:3 cinematic window, source shown at <=1:1 (no upscale)
    <AbsoluteFill style={{background: C.navy}}>
      <AbsoluteFill style={{filter: 'blur(42px) brightness(0.32) saturate(1.3)', transform: 'scale(1.6)'}}>
        <OffthreadVideo src={staticFile(`broll/${b.name}.mp4`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      <div style={{position: 'absolute', left: 40, top: 545, width: 1000, height: 750, overflow: 'hidden', borderRadius: 26,
        transform: `scale(${settle})`, border: '1.5px solid rgba(101,72,255,.7)', boxShadow: '0 0 90px rgba(101,72,255,.4), 0 30px 80px rgba(0,0,0,.6)'}}>
        <div style={{width: '100%', height: '100%', transform: `scale(${drift})`}}>{vid}</div>
      </div>
      <AbsoluteFill style={{background: `rgba(240,242,248,${0.28 * flash})`}} />
    </AbsoluteFill>
  );
  // widescreen band over a blurred, darkened echo of itself — no upscaling of 720p sources
  return (
    <AbsoluteFill style={{background: C.navy}}>
      <AbsoluteFill style={{filter: 'blur(38px) brightness(0.35) saturate(1.2)', transform: 'scale(1.4)'}}>
        <OffthreadVideo src={staticFile(`broll/${b.name}.mp4`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      <div style={{position: 'absolute', left: 0, top: 960 - 304 - 40, width: 1080, height: 608, overflow: 'hidden',
        transform: `scale(${settle})`, boxShadow: `0 0 80px rgba(101,72,255,0.35)`, borderTop: `1px solid rgba(101,72,255,.6)`, borderBottom: `1px solid rgba(49,56,255,.6)`}}>
        <div style={{width: '100%', height: '100%', transform: `scale(${drift})`}}>{vid}</div>
      </div>
      <AbsoluteFill style={{background: `rgba(240,242,248,${0.3 * flash})`}} />
    </AbsoluteFill>
  );
};

// ── The four worlds keyword titles ──────────────────────────────────────────────
const WORLDS = [
  {a: 4.44, b: 6.56, en: 'ENTREPRENEURSHIP', ar: 'ريادة الأعمال', n: '01'},
  {a: 6.56, b: 8.74, en: 'ONLINE BUSINESS', ar: 'البزنس أونلاين', n: '02'},
  {a: 8.74, b: 11.7, en: 'ARTIFICIAL INTELLIGENCE', ar: 'الذكاء الاصطناعي', n: '03'},
  {a: 11.7, b: 15.59, en: 'FINANCIAL MARKETS', ar: 'الأسواق المالية', n: '04'},
];
const WorldTitle: React.FC<{w: typeof WORLDS[0]}> = ({w}) => {
  const t = useCurrentFrame() / FPS; const d = w.b - w.a;
  const inP = ramp(t, 0.05, 0.5); const out = 1 - ramp(t, d - 0.18, d);
  const size = w.en.length > 18 ? 74 : 92;
  const sweep = interpolate(t, [0.15, 0.9], [-30, 130], clamp);
  return (
    <div style={{position: 'absolute', top: 300, left: 70, right: 70, opacity: out}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 18, opacity: inP, transform: `translateX(${(1 - inP) * -30}px)`}}>
        <span style={{fontFamily: EN, fontWeight: 500, fontSize: 30, letterSpacing: 6, color: C.ice}}>{w.n}<span style={{opacity: .45}}> / 04</span></span>
        <div style={{height: 2, width: 120 * inP, background: `linear-gradient(90deg, ${C.violet}, ${C.blue})`}} />
      </div>
      <div style={{overflow: 'hidden', marginTop: 14}}>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: size, lineHeight: 1.0, letterSpacing: interpolate(inP, [0, 1], [18, 2]),
          transform: `translateY(${(1 - inP) * 110}%)`,
          backgroundImage: `linear-gradient(100deg, ${C.ice} ${sweep - 20}%, #ffffff ${sweep}%, ${C.ice} ${sweep + 20}%)`,
          WebkitBackgroundClip: 'text', color: 'transparent', textShadow: '0 4px 40px rgba(8,8,20,.65)', filter: 'drop-shadow(0 0 18px rgba(101,72,255,.55))'}}>
          {w.en}
        </div>
      </div>
      <div dir="rtl" style={{fontFamily: AR, fontWeight: 600, fontSize: 46, color: C.ice, marginTop: 14, textAlign: 'left',
        opacity: ramp(t, 0.3, 0.7), transform: `translateY(${(1 - ramp(t, 0.3, 0.7)) * 20}px)`, textShadow: '0 2px 20px rgba(0,0,0,.8)'}}>
        {w.ar}
      </div>
    </div>
  );
};

// ── Light-sweep arc (the identity's signature curve) ────────────────────────────
const Arc: React.FC<{p: number; y?: number; o?: number}> = ({p, y = 1080, o = 1}) => (
  <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: o}}>
    <defs>
      <linearGradient id="arcg" x1="0" x2="1">
        <stop offset="0" stopColor={C.violet} stopOpacity="0" />
        <stop offset={Math.max(0.01, p - 0.25)} stopColor={C.violet} stopOpacity=".2" />
        <stop offset={p} stopColor="#bfb3ff" stopOpacity="1" />
        <stop offset={Math.min(0.999, p + 0.02)} stopColor={C.blue} stopOpacity="0" />
      </linearGradient>
      <filter id="glow"><feGaussianBlur stdDeviation="10" /></filter>
    </defs>
    <path d={`M -100 ${y + 260} Q 540 ${y - 260} 1180 ${y + 120}`} stroke="url(#arcg)" strokeWidth={18} fill="none" filter="url(#glow)" />
    <path d={`M -100 ${y + 260} Q 540 ${y - 260} 1180 ${y + 120}`} stroke="url(#arcg)" strokeWidth={3} fill="none" />
  </svg>
);

const Scrim: React.FC<{o: number; tint?: string}> = ({o, tint = C.navy}) => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 45%, ${tint}cc 0%, ${tint} 85%)`, opacity: o}} />
);

// ── LAB brand reveal on “عملنا LAB” ─────────────────────────────────────────────
const LabReveal: React.FC<{d: number}> = ({d}) => {
  const t = useCurrentFrame() / FPS;
  const o = ramp(t, 0, 0.12) * (1 - ramp(t, d - 0.1, d));
  const p = interpolate(t, [0, 0.8], [0, 1.05], clamp);
  const txt = ramp(t, 0.12, 0.55);
  return (
    <AbsoluteFill style={{opacity: o}}>
      <Scrim o={0.94} />
      <Arc p={p} y={1060} />
      <div style={{position: 'absolute', top: 640, width: '100%', textAlign: 'center'}}>
        <div style={{fontFamily: EN, fontWeight: 500, fontSize: 40, letterSpacing: interpolate(txt, [0, 1], [30, 14]), color: C.ice, opacity: txt}}>ENTREPRENEURSHIP</div>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 250, lineHeight: 1, color: C.ice, marginTop: 6, letterSpacing: 8,
          transform: `scale(${1.15 - 0.15 * txt})`, opacity: txt, filter: `drop-shadow(0 0 ${30 * txt}px rgba(101,72,255,.8))`}}>LAB</div>
      </div>
    </AbsoluteFill>
  );
};

// ── 3 DAYS · 4 WORLDS · ONE EXPERIENCE ───────────────────────────────────────────
const Triad: React.FC = () => {
  const t = useCurrentFrame() / FPS; // starts at 24.95
  const beats = [0, 1.05, 2.05, 3.03];
  const o = ramp(t, 0, 0.15) * (1 - ramp(t, 2.9, 3.03));
  const k = beats.findIndex((b, i) => t >= b && t < beats[i + 1]);
  const lt = t - (beats[k] ?? 0);
  const pop = ramp(lt, 0, 0.35);
  const big = (n: string, w: string, sub: string) => (
    <div style={{position: 'absolute', top: 520, width: '100%', textAlign: 'center'}}>
      <div style={{fontFamily: EN, fontWeight: 700, fontSize: 300, lineHeight: 1, color: C.ice, transform: `scale(${1.25 - 0.25 * pop})`, opacity: pop,
        filter: 'drop-shadow(0 0 40px rgba(101,72,255,.7))'}}>{n}</div>
      <div style={{fontFamily: EN, fontWeight: 500, fontSize: 64, letterSpacing: interpolate(pop, [0, 1], [40, 22]), color: C.ice, opacity: pop, marginTop: 4}}>{w}</div>
      <div dir="rtl" style={{fontFamily: AR, fontWeight: 600, fontSize: 40, color: '#b9b3ff', marginTop: 18, opacity: ramp(lt, 0.15, 0.45)}}>{sub}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{opacity: o}}>
      <Scrim o={0.86} />
      <Arc p={interpolate(t, [0, 3], [0.1, 1], clamp)} y={1250} o={0.7} />
      {k === 0 && big('3', 'DAYS', '٣ أيام مكثفة')}
      {k === 1 && (
        <>
          {big('4', 'WORLDS', '٤ مجالات')}
          <div style={{position: 'absolute', top: 1040, left: 90, right: 90, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 16}}>
            {['ENTREPRENEURSHIP', 'ONLINE BUSINESS', 'FINANCIAL MARKETS', 'AI'].map((s, i) => {
              const q = ramp(lt, 0.2 + i * 0.12, 0.5 + i * 0.12);
              return <div key={s} style={{fontFamily: EN, fontWeight: 500, fontSize: 28, letterSpacing: 4, color: C.ice, padding: '10px 20px', borderRadius: 12,
                border: '1px solid rgba(101,72,255,.7)', background: 'rgba(17,26,46,.6)', opacity: q, transform: `translateY(${(1 - q) * 14}px)`}}>{s}</div>;
            })}
          </div>
        </>
      )}
      {k === 2 && (
        <div style={{position: 'absolute', top: 600, width: '100%', textAlign: 'center'}}>
          <div style={{fontFamily: EN, fontWeight: 500, fontSize: 56, letterSpacing: 24, color: C.ice, opacity: pop}}>ONE</div>
          <div style={{fontFamily: EN, fontWeight: 700, fontSize: 128, letterSpacing: interpolate(pop, [0, 1], [24, 2]), color: C.ice, opacity: pop,
            filter: 'drop-shadow(0 0 30px rgba(101,72,255,.8))'}}>EXPERIENCE</div>
          <div dir="rtl" style={{fontFamily: AR, fontWeight: 600, fontSize: 40, color: '#b9b3ff', marginTop: 18, opacity: ramp(lt, 0.15, 0.45)}}>تجربة وحدة</div>
        </div>
      )}
    </AbsoluteFill>
  );
};

// ── 100% FREE ───────────────────────────────────────────────────────────────────
export const goldText = {backgroundImage: `linear-gradient(180deg, #F6E3B0 0%, ${C.gold} 45%, ${C.goldDeep} 100%)`, WebkitBackgroundClip: 'text', color: 'transparent'} as const;
const Free: React.FC<{d: number}> = ({d}) => {
  const t = useCurrentFrame() / FPS;
  const o = ramp(t, 0, 0.1) * (1 - ramp(t, d - 0.12, d));
  const pop = ramp(t, 0, 0.4);
  const shine = interpolate(t, [0.3, 1.1], [-40, 140], clamp);
  return (
    <AbsoluteFill style={{opacity: o}}>
      <Scrim o={0.9} />
      <div style={{position: 'absolute', top: 470, width: '100%', textAlign: 'center'}}>
        <div style={{height: 2, width: 420 * pop, margin: '0 auto 40px', background: `linear-gradient(90deg, transparent, ${C.gold}, transparent)`}} />
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 230, lineHeight: 1, letterSpacing: -4, transform: `scale(${1.3 - 0.3 * pop})`, opacity: pop,
          ...goldText, filter: 'drop-shadow(0 0 40px rgba(217,184,108,.45))',
          backgroundImage: `linear-gradient(100deg, transparent ${shine - 10}%, rgba(255,255,255,.9) ${shine}%, transparent ${shine + 10}%), linear-gradient(180deg, #F6E3B0 0%, ${C.gold} 45%, ${C.goldDeep} 100%)`}}>100%</div>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 120, letterSpacing: interpolate(pop, [0, 1], [60, 30]), color: C.ice, marginTop: 6, opacity: ramp(t, 0.12, 0.5)}}>FREE</div>
        <div dir="rtl" style={{fontFamily: AR, fontWeight: 700, fontSize: 52, ...goldText, marginTop: 24, opacity: ramp(t, 0.3, 0.7)}}>مجانية بالكامل</div>
        <div style={{height: 2, width: 420 * pop, margin: '40px auto 0', background: `linear-gradient(90deg, transparent, ${C.gold}, transparent)`}} />
      </div>
    </AbsoluteFill>
  );
};

// ── Glass chips (identity “data cards” style) ────────────────────────────────────
const Chip: React.FC<{d: number; children: React.ReactNode; top?: number; border?: string}> = ({d, children, top = 1080, border}) => {
  const t = useCurrentFrame() / FPS;
  const p = ramp(t, 0, 0.35); const o = p * (1 - ramp(t, d - 0.15, d));
  return (
    <div style={{position: 'absolute', top, left: 0, width: '100%', display: 'flex', justifyContent: 'center', opacity: o,
      transform: `translateY(${(1 - p) * 40}px) scale(${0.94 + 0.06 * p})`}}>
      <div style={{padding: '26px 46px', borderRadius: 28, background: 'linear-gradient(160deg, rgba(17,26,46,.82), rgba(8,8,20,.78))',
        border: `1.5px solid ${border ?? 'rgba(101,72,255,.75)'}`, boxShadow: `0 0 50px rgba(49,56,255,.35), inset 0 0 30px rgba(101,72,255,.15)`,
        backdropFilter: 'blur(14px)', textAlign: 'center'}}>{children}</div>
    </div>
  );
};

const Dates: React.FC = () => { // starts 40.5
  const t = useCurrentFrame() / FPS;
  const nums = [{n: '16', at: 0.55}, {n: '17', at: 1.29}, {n: '19', at: 1.79}];
  return (
    <Chip d={2.65} top={1010}>
      <div style={{fontFamily: EN, fontWeight: 500, fontSize: 28, letterSpacing: 10, color: '#b9b3ff'}}>DECEMBER 2026</div>
      <div style={{display: 'flex', gap: 28, justifyContent: 'center', alignItems: 'center', marginTop: 8}}>
        {nums.map((x, i) => {
          const p = ramp(t, x.at, x.at + 0.3);
          return (
            <React.Fragment key={x.n}>
              {i > 0 && <span style={{color: C.violet, fontSize: 60, opacity: p}}>·</span>}
              <span style={{fontFamily: EN, fontWeight: 700, fontSize: 110, color: C.ice, opacity: 0.15 + 0.85 * p,
                transform: `translateY(${(1 - p) * 20}px)`, display: 'inline-block', filter: `drop-shadow(0 0 ${20 * p}px rgba(101,72,255,.7))`}}>{x.n}</span>
            </React.Fragment>
          );
        })}
      </div>
    </Chip>
  );
};

// ── Captions (RTL, phrase cards, active word lit) ────────────────────────────────
type W = {w: string; s: number; e: number};
const Captions: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const ch = (captions.chunks as {s: number; e: number; words: W[]}[]).find((c) => t >= c.s && t < c.e);
  if (!ch) return null;
  const p = ramp(t, ch.s, ch.s + 0.14);
  return (
    <div style={{position: 'absolute', top: 1335, left: 90, right: 90, display: 'flex', justifyContent: 'center'}}>
      <div dir="rtl" style={{fontFamily: AR, fontWeight: 700, fontSize: 64, lineHeight: 1.35, textAlign: 'center', color: C.ice,
        transform: `translateY(${(1 - p) * 14}px) scale(${0.96 + 0.04 * p})`, opacity: p, unicodeBidi: 'plaintext'}}>
        {ch.words.map((w, i) => {
          const on = t >= w.s - 0.03;
          const latin = /[A-Za-z0-9]/.test(w.w);
          return (
            <span key={i} style={{fontFamily: latin ? EN : AR, fontWeight: 700, opacity: on ? 1 : 0.42, transition: 'none',
              color: w.w === 'LAB' ? '#c9c0ff' : C.ice,
              textShadow: on ? '0 3px 18px rgba(0,0,0,.85), 0 0 2px rgba(0,0,0,.9)' : '0 3px 18px rgba(0,0,0,.85)'}}>
              {w.w}{i < ch.words.length - 1 ? ' ' : ''}
            </span>
          );
        })}
      </div>
    </div>
  );
};

// ── Opening top pill: what & free, from second one ──────────────────────────────
const TopPill: React.FC<{d: number}> = ({d}) => {
  const t = useCurrentFrame() / FPS;
  const o = ramp(t, 0, 0.4) * (1 - ramp(t, d - 0.3, d));
  return (
    <div style={{position: 'absolute', top: 210, width: '100%', display: 'flex', justifyContent: 'center', opacity: o}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 18, padding: '14px 30px', borderRadius: 999, background: 'rgba(8,8,20,.6)',
        border: '1px solid rgba(101,72,255,.6)', backdropFilter: 'blur(10px)'}}>
        <span style={{fontFamily: EN, fontWeight: 700, fontSize: 28, letterSpacing: 6, color: C.ice}}>ENTREPRENEURSHIP LAB</span>
        <span style={{width: 1.5, height: 26, background: 'rgba(240,242,248,.35)'}} />
        <span style={{fontFamily: EN, fontWeight: 700, fontSize: 28, letterSpacing: 4, ...goldText}}>100% FREE</span>
      </div>
    </div>
  );
};

// ── End card ─────────────────────────────────────────────────────────────────────
const EndCard: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const r = (a: number) => ramp(t, a, a + 0.5);
  const parts = Array.from({length: 46}, (_, i) => i);
  const line = (a: number, w = 520) => <div style={{height: 1.5, width: w * r(a), margin: '0 auto', background: `linear-gradient(90deg, transparent, ${C.gold}, transparent)`}} />;
  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 42%, ${C.deep} 0%, ${C.navy} 70%)`, opacity: ramp(t, 0, 0.18)}}>
      {parts.map((i) => {
        const x = random(`x${i}`) * 1080, y0 = random(`y${i}`) * 1920, sp = 20 + random(`s${i}`) * 60;
        const y = (y0 - t * sp + 1920) % 1920;
        return <div key={i} style={{position: 'absolute', left: x, top: y, width: 3, height: 3, borderRadius: 3,
          background: i % 5 === 0 ? C.gold : '#8f80ff', opacity: 0.25 + 0.35 * random(`o${i}`)}} />;
      })}
      <Arc p={interpolate(t, [0, 1.1], [0, 1.05], clamp)} y={1000} o={0.9} />
      <div style={{position: 'absolute', top: 360, width: '100%', textAlign: 'center'}}>
        <div style={{fontFamily: EN, fontWeight: 500, fontSize: 44, letterSpacing: interpolate(r(0.15), [0, 1], [34, 16]), color: C.ice, opacity: r(0.15)}}>ENTREPRENEURSHIP</div>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 270, lineHeight: 1, color: C.ice, letterSpacing: 10, opacity: r(0.25),
          transform: `scale(${1.12 - 0.12 * r(0.25)})`, filter: `drop-shadow(0 0 ${40 * r(0.25)}px rgba(101,72,255,.85))`}}>LAB</div>
        <div style={{marginTop: 40}}>{line(0.7)}</div>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 64, letterSpacing: 6, color: C.ice, marginTop: 36, opacity: r(0.8)}}>16 · 17 · 19 DECEMBER 2026</div>
        <div style={{fontFamily: EN, fontWeight: 500, fontSize: 36, letterSpacing: 12, color: '#b9b3ff', marginTop: 22, opacity: r(1.0)}}>ONLINE VIA ZOOM</div>
        <div style={{marginTop: 40}}>{line(1.1)}</div>
        <div style={{display: 'flex', justifyContent: 'center', gap: 26, marginTop: 44, opacity: r(1.3), transform: `translateY(${(1 - r(1.3)) * 20}px)`}}>
          <div style={{padding: '18px 34px', borderRadius: 16, border: `1.5px solid ${C.gold}`, fontFamily: EN, fontWeight: 700, fontSize: 40, letterSpacing: 4, ...goldText,
            boxShadow: '0 0 40px rgba(217,184,108,.25)'}}>100% FREE</div>
          <div style={{padding: '18px 34px', borderRadius: 16, border: `1.5px solid rgba(240,68,82,.8)`, fontFamily: EN, fontWeight: 700, fontSize: 40, letterSpacing: 4, color: C.ice,
            display: 'flex', alignItems: 'center', gap: 14}}>
            <span style={{width: 14, height: 14, borderRadius: 14, background: C.red, opacity: 0.5 + 0.5 * Math.abs(Math.sin(t * 4))}} />LIMITED SEATS</div>
        </div>
        <div style={{marginTop: 60, display: 'flex', justifyContent: 'center', opacity: r(1.7), transform: `scale(${0.9 + 0.1 * r(1.7)})`}}>
          <div style={{padding: '30px 56px', borderRadius: 999, background: `linear-gradient(90deg, ${C.violet}, ${C.blue})`,
            boxShadow: `0 0 ${50 + 20 * Math.sin(t * 5)}px rgba(101,72,255,.7)`, fontFamily: EN, fontWeight: 700, fontSize: 46, letterSpacing: 3, color: '#fff'}}>
            SEND “LAB” TO REGISTER
          </div>
        </div>
        <div dir="rtl" style={{fontFamily: AR, fontWeight: 600, fontSize: 40, color: C.ice, marginTop: 30, opacity: r(1.9)}}>ابعت كلمة LAB واحجز مقعدك</div>
      </div>
      <div style={{position: 'absolute', bottom: 360, width: '100%', textAlign: 'center', opacity: 0.75 * r(2.2)}}>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 30, letterSpacing: 10, color: C.ice}}>HUSSEIN TAHHAN</div>
        <div style={{fontFamily: EN, fontWeight: 500, fontSize: 20, letterSpacing: 10, color: '#b9b3ff', marginTop: 8}}>THINK BEYOND THE MARKET</div>
      </div>
      <AbsoluteFill style={{background: '#fff', opacity: 0.5 * (1 - ramp(t, 0, 0.25))}} />
    </AbsoluteFill>
  );
};

// ── Finishing: vignette + grain ─────────────────────────────────────────────────
const Finish: React.FC = () => {
  const fr = useCurrentFrame();
  return (
    <>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 40%, transparent 55%, rgba(8,8,20,.55) 100%)'}} />
      <AbsoluteFill style={{opacity: 0.07, mixBlendMode: 'overlay'}}>
        <svg width="1080" height="1920"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={fr % 12} /></filter>
          <rect width="1080" height="1920" filter="url(#n)" /></svg>
      </AbsoluteFill>
    </>
  );
};

const Seq: React.FC<{a: number; b: number; children: React.ReactNode}> = ({a, b, children}) => (
  <Sequence from={f(a)} durationInFrames={Math.max(1, f(b) - f(a))} layout="none">{children}</Sequence>
);

export const Reel: React.FC = () => (
  <AbsoluteFill style={{background: C.navy}}>
    <Fonts />
    <Sequence durationInFrames={f(SPEECH)}><ARoll /></Sequence>
    {BROLL.map((b) => <Sequence key={b.name} from={f(b.a)} durationInFrames={f(b.b) - f(b.a)}><BRollClip b={b} /></Sequence>)}
    {/* band B-roll gets a soft bottom gradient so captions stay legible over bright clips */}
    <AbsoluteFill style={{background: 'linear-gradient(180deg, transparent 58%, rgba(8,8,20,.55) 80%, rgba(8,8,20,.25) 100%)'}} />
    <Seq a={4.44} b={15.59}><AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(8,8,20,.78) 0%, rgba(8,8,20,.45) 30%, transparent 48%)'}} /></Seq>
    {WORLDS.map((w) => <Seq key={w.n} a={w.a} b={w.b}><WorldTitle w={w} /></Seq>)}
    <Seq a={1.3} b={4.44}><TopPill d={3.14} /></Seq>
    <Seq a={21.8} b={23.04}><LabReveal d={1.24} /></Seq>
    <Seq a={24.95} b={27.98}><Triad /></Seq>
    <Seq a={33.9} b={35.41}><Free d={1.51} /></Seq>
    <Seq a={36.65} b={38.8}>
      <Chip d={2.15} top={1060}>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <span style={{width: 18, height: 18, borderRadius: 18, background: C.blue, boxShadow: `0 0 20px ${C.blue}`}} />
          <span style={{fontFamily: EN, fontWeight: 700, fontSize: 52, letterSpacing: 6, color: C.ice}}>ONLINE VIA ZOOM</span>
        </div>
      </Chip>
    </Seq>
    <Seq a={38.8} b={40.19}><WorldWide /></Seq>
    <Seq a={40.5} b={43.15}><Dates /></Seq>
    <Seq a={44.6} b={46.04}>
      <Chip d={1.44} top={1070} border="rgba(217,184,108,.85)">
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 46, letterSpacing: 6, ...goldText}}>FINAL-DAY PRIZE</div>
        <div dir="rtl" style={{fontFamily: AR, fontWeight: 600, fontSize: 34, color: C.ice, marginTop: 6}}>جائزة باليوم الأخير</div>
      </Chip>
    </Seq>
    <Seq a={50.3} b={SPEECH}>
      <Chip d={1.64} top={1060}>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 54, letterSpacing: 4, color: C.ice}}>SEND “LAB”</div>
      </Chip>
    </Seq>
    <Sequence durationInFrames={f(SPEECH)}><Captions /></Sequence>
    <Finish />
    <Seq a={SPEECH} b={TOTAL}><EndCard /></Seq>
    <AbsoluteFill style={{background: '#000', opacity: 1 - interpolate(useCurrentFrame(), [0, 8], [0, 1], clamp)}} />
  </AbsoluteFill>
);

const WorldWide: React.FC = () => {
  const t = useCurrentFrame() / FPS; const p = ramp(t, 0, 0.4);
  return (
    <div style={{position: 'absolute', top: 330, width: '100%', textAlign: 'center', opacity: p * (1 - ramp(t, 1.25, 1.39))}}>
      <div style={{fontFamily: EN, fontWeight: 700, fontSize: 84, letterSpacing: interpolate(p, [0, 1], [24, 6]), color: C.ice, filter: 'drop-shadow(0 0 20px rgba(101,72,255,.6))'}}>ANYWHERE</div>
      <div dir="rtl" style={{fontFamily: AR, fontWeight: 600, fontSize: 44, color: C.ice, marginTop: 10}}>من أي مكان في العالم</div>
    </div>
  );
};
