import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, interpolate, Easing, random} from 'remotion';
import {C, EN, AR, Fonts, goldText} from './Reel';
import {Arc, Candles} from './ThumbGraphic';

// IG Story countdown, 10s. Story-safe: content lives between y≈250 and y≈1660
// (top = profile bar, bottom = reply bar).
export const STORY_DUR = 10;
const FPS = 30;
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const back = Easing.bezier(0.34, 1.56, 0.64, 1);
const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const r = (t: number, a: number, b: number, e = ease) => interpolate(t, [a, b], [0, 1], {...cl, easing: e});

const HIT = 1.8; // the number lands on the music drop
const TICKS = [9, 8, 7, 6, 5, 4, 3];
const chips = ['ريادة الأعمال', 'Online Business', 'الأسواق المالية', 'الذكاء الاصطناعي'];

const sfx: [string, number, number][] = [
  ...TICKS.slice(0, -1).map((_, i) => ['ui_click', 0.9 + i * 0.15, 0.22] as [string, number, number]),
  ['hit_horns', HIT, 0.55], ['subdrop', HIT, 0.6], ['sparkle', HIT + 0.1, 0.25],
  ['ui_scifi', 2.6, 0.18], ['ui_click', 2.75, 0.25], ['ui_click', 2.9, 0.25], ['ui_click', 3.05, 0.25], ['ui_click', 3.2, 0.25],
  ['sparkle', 4.0, 0.35], ['swish', 4.75, 0.3], ['whoosh', 5.55, 0.3],
];

export const Story: React.FC<{still?: boolean}> = ({still = false}) => {
  const fr = useCurrentFrame();
  const t = still ? 99 : fr / FPS;

  const idx = Math.min(TICKS.length - 1, Math.max(0, Math.floor((t - 0.9) / 0.15)));
  const num = t < 0.9 ? TICKS[0] : TICKS[idx];
  const landed = t >= HIT;
  const numIn = r(t, 0.75, 0.95);
  const punch = landed ? 1 + 0.18 * (1 - r(t, HIT, HIT + 0.45, back)) : 0.92 + 0.08 * numIn;
  const flash = landed ? 1 - r(t, HIT, HIT + 0.5) : 0;
  const glow = landed ? 0.9 + 0.1 * Math.sin(t * 3) : 0.4;
  const pulse = 1 + 0.035 * Math.sin(Math.max(0, t - 6) * 5.5) * r(t, 6, 6.4);
  const shake = landed && t < HIT + 0.25 ? (random(`s${fr}`) - 0.5) * 14 * (1 - r(t, HIT, HIT + 0.25)) : 0;

  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 38%, #1a2246 0%, ${C.deep} 30%, ${C.navy} 72%)`, overflow: 'hidden'}}>
      <Fonts />
      {!still && (
        <>
          <Audio src={staticFile('story_music.mp3')} volume={(f) => interpolate(f, [0, 12, 270, 300], [0, 0.5, 0.5, 0], cl)} />
          {sfx.map(([n, at, v], i) => (
            <Sequence key={i} from={Math.round(at * FPS)}><Audio src={staticFile(`sfx/${n}.mp3`)} volume={v} /></Sequence>
          ))}
        </>
      )}
      <div style={{position: 'absolute', inset: 0, transform: `translateY(${-t * 6}px)`, opacity: 0.5 + 0.5 * r(t, 0, 1)}}><Candles /></div>
      {Array.from({length: 60}, (_, i) => (
        <div key={i} style={{position: 'absolute', left: random(`x${i}`) * 1080, top: ((random(`y${i}`) * 1920 - t * (8 + random(`v${i}`) * 18)) % 1920 + 1920) % 1920,
          width: 3, height: 3, borderRadius: 3, background: i % 6 === 0 ? C.gold : '#9d90ff', opacity: 0.15 + 0.45 * random(`o${i}`)}} />
      ))}
      <div style={{position: 'absolute', inset: 0, opacity: r(t, HIT - 0.1, HIT + 0.6)}}><Arc y={720} /></div>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, transparent 50%, rgba(8,8,20,.75) 100%)'}} />
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% 36%, rgba(101,72,255,${0.55 * flash}) 0%, transparent 55%)`}} />

      {/* lockup */}
      <div style={{position: 'absolute', top: 255, width: '100%', textAlign: 'center', opacity: r(t, 0.05, 0.6), transform: `translateY(${(1 - r(t, 0.05, 0.6)) * -24}px)`}}>
        <div style={{fontFamily: EN, fontWeight: 500, fontSize: 34, letterSpacing: 14, color: C.ice}}>ENTREPRENEURSHIP</div>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 120, lineHeight: 1, letterSpacing: 8, color: C.ice, filter: 'drop-shadow(0 0 30px rgba(101,72,255,.9))'}}>LAB</div>
      </div>

      {/* countdown */}
      <div dir="rtl" style={{position: 'absolute', top: 470, width: '100%', textAlign: 'center', fontFamily: AR, fontWeight: 600, fontSize: 64, color: '#c9c0ff',
        opacity: r(t, 0.5, 0.85)}}>باقي</div>
      <div style={{position: 'absolute', top: 505, width: '100%', textAlign: 'center', transform: `translateX(${shake}px) scale(${punch})`, opacity: numIn}}>
        <span style={{fontFamily: EN, fontWeight: 700, fontSize: 440, lineHeight: 1, color: C.ice, letterSpacing: -10,
          filter: `drop-shadow(0 0 ${60 * glow}px rgba(101,72,255,${glow}))`}}>{num}</span>
      </div>
      <div dir="rtl" style={{position: 'absolute', top: 935, width: '100%', textAlign: 'center', fontFamily: AR, fontWeight: 700, fontSize: 84, color: C.ice,
        opacity: r(t, HIT + 0.05, HIT + 0.45), transform: `translateY(${(1 - r(t, HIT + 0.05, HIT + 0.45)) * 24}px)`}}>
        أيام <span style={{color: '#c9c0ff', fontWeight: 600, fontSize: 56}}>وبنبلش</span>
      </div>

      {/* hairline */}
      <div style={{position: 'absolute', top: 1075, width: '100%', display: 'flex', justifyContent: 'center'}}>
        <div style={{height: 2, width: 560 * r(t, 2.4, 2.9), background: `linear-gradient(90deg, transparent, ${C.gold}, transparent)`}} />
      </div>

      {/* 4 worlds */}
      <div dir="rtl" style={{position: 'absolute', top: 1105, left: 120, right: 120, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16}}>
        {chips.map((c, i) => {
          const p = r(t, 2.7 + i * 0.15, 3.1 + i * 0.15, back);
          const en = /[A-Za-z]/.test(c);
          return (
            <div key={c} style={{padding: '17px 8px', borderRadius: 18, textAlign: 'center', background: 'linear-gradient(160deg, rgba(17,26,46,.92), rgba(8,8,20,.85))',
              border: '1.5px solid rgba(101,72,255,.75)', boxShadow: '0 0 30px rgba(49,56,255,.28), inset 0 0 22px rgba(101,72,255,.12)',
              fontFamily: en ? EN : AR, fontWeight: 700, fontSize: en ? 34 : 38, color: C.ice, opacity: Math.min(1, p), transform: `scale(${0.85 + 0.15 * p})`}}>{c}</div>
          );
        })}
      </div>

      {/* FREE */}
      <div style={{position: 'absolute', top: 1335, width: '100%', display: 'flex', justifyContent: 'center', opacity: r(t, 4.0, 4.2),
        transform: `scale(${0.7 + 0.3 * r(t, 4.0, 4.45, back)})`}}>
        <div style={{padding: '16px 38px', borderRadius: 18, border: `2px solid ${C.gold}`, background: 'rgba(8,8,20,.78)', boxShadow: '0 0 60px rgba(217,184,108,.32)',
          display: 'flex', alignItems: 'center', gap: 22}}>
          <span style={{fontFamily: EN, fontWeight: 700, fontSize: 60, ...goldText}}>100% FREE</span>
          <span style={{width: 2, height: 46, background: 'rgba(217,184,108,.5)'}} />
          <span dir="rtl" style={{fontFamily: AR, fontWeight: 700, fontSize: 48, ...goldText}}>مجانية بالكامل</span>
        </div>
      </div>

      {/* dates */}
      <div style={{position: 'absolute', top: 1468, width: '100%', textAlign: 'center', opacity: r(t, 4.75, 5.2), transform: `translateY(${(1 - r(t, 4.75, 5.2)) * 18}px)`}}>
        <div style={{fontFamily: EN, fontWeight: 700, fontSize: 38, letterSpacing: 6, color: C.ice}}>16 · 17 · 19 DECEMBER 2026</div>
        <div style={{fontFamily: EN, fontWeight: 500, fontSize: 26, letterSpacing: 11, color: '#b9b3ff', marginTop: 10}}>ONLINE VIA ZOOM</div>
      </div>

      {/* CTA */}
      <div style={{position: 'absolute', top: 1590, width: '100%', display: 'flex', justifyContent: 'center', opacity: r(t, 5.55, 5.9),
        transform: `translateY(${(1 - r(t, 5.55, 6.0)) * 40}px) scale(${pulse})`}}>
        <div dir="rtl" style={{display: 'flex', alignItems: 'center', gap: 18, padding: '18px 40px', borderRadius: 60,
          background: `linear-gradient(90deg, ${C.violet}, ${C.blue})`, boxShadow: '0 0 50px rgba(101,72,255,.6)'}}>
          <span style={{fontFamily: AR, fontWeight: 700, fontSize: 42, color: C.ice}}>ابعت</span>
          <span dir="ltr" style={{fontFamily: EN, fontWeight: 700, fontSize: 44, color: C.ice, letterSpacing: 3}}>"LAB"</span>
          <span style={{fontFamily: AR, fontWeight: 700, fontSize: 42, color: C.ice}}>بالرسائل وسجّل</span>
        </div>
      </div>
      <div style={{position: 'absolute', top: 1694, width: '100%', textAlign: 'center', opacity: r(t, 6.1, 6.5)}}>
        <span style={{fontFamily: EN, fontWeight: 700, fontSize: 22, letterSpacing: 8, color: C.red}}>● LIMITED SEATS</span>
      </div>

      {/* fade in from black */}
      {!still && <AbsoluteFill style={{background: C.navy, opacity: 1 - r(t, 0, 0.35), pointerEvents: 'none'}} />}
    </AbsoluteFill>
  );
};
