import React from 'react';
import {AbsoluteFill, random} from 'remotion';
import {C, EN, AR, Fonts, goldText} from './Reel';

// Face-free cover. Key content inside the 4:5 grid crop (y 285-1635).
export const Arc: React.FC<{y: number; o?: number}> = ({y, o = 1}) => (
  <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: o}}>
    <defs>
      <linearGradient id="tg" x1="0" x2="1">
        <stop offset="0" stopColor={C.violet} stopOpacity="0" />
        <stop offset=".55" stopColor={C.violet} stopOpacity=".55" />
        <stop offset=".8" stopColor="#c7bcff" stopOpacity="1" />
        <stop offset="1" stopColor={C.blue} stopOpacity="0" />
      </linearGradient>
      <filter id="tb"><feGaussianBlur stdDeviation="14" /></filter>
    </defs>
    <path d={`M -120 ${y + 300} Q 540 ${y - 300} 1200 ${y + 140}`} stroke="url(#tg)" strokeWidth={26} fill="none" filter="url(#tb)" />
    <path d={`M -120 ${y + 300} Q 540 ${y - 300} 1200 ${y + 140}`} stroke="url(#tg)" strokeWidth={3.5} fill="none" />
  </svg>
);

// faint candlestick texture — a nod to the trading world, never loud
export const Candles: React.FC = () => (
  <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: 0.13}}>
    {Array.from({length: 34}, (_, i) => {
      const x = 20 + i * 31, base = 1500 - i * 14 + (random(`c${i}`) - 0.5) * 120;
      const h = 30 + random(`h${i}`) * 90, up = random(`u${i}`) > 0.38;
      return (
        <g key={i}>
          <line x1={x + 7} x2={x + 7} y1={base - h / 2 - 30} y2={base + h / 2 + 30} stroke={up ? '#8f80ff' : C.red} strokeWidth={2} />
          <rect x={x} y={base - h / 2} width={14} height={h} fill={up ? '#8f80ff' : C.red} rx={2} />
        </g>
      );
    })}
  </svg>
);

const chips = ['ريادة الأعمال', 'Online Business', 'الأسواق المالية', 'الذكاء الاصطناعي'];

export const ThumbGraphic: React.FC = () => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 34%, #1a2246 0%, ${C.deep} 30%, ${C.navy} 72%)`}}>
    <Fonts />
    <Candles />
    {Array.from({length: 60}, (_, i) => (
      <div key={i} style={{position: 'absolute', left: random(`x${i}`) * 1080, top: random(`y${i}`) * 1920, width: 3, height: 3, borderRadius: 3,
        background: i % 6 === 0 ? C.gold : '#9d90ff', opacity: 0.15 + 0.45 * random(`o${i}`)}} />
    ))}
    <Arc y={760} />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, transparent 50%, rgba(8,8,20,.7) 100%)'}} />

    <div style={{position: 'absolute', top: 330, width: '100%', textAlign: 'center'}}>
      <div style={{fontFamily: EN, fontWeight: 500, fontSize: 50, letterSpacing: 18, color: C.ice}}>ENTREPRENEURSHIP</div>
      <div style={{fontFamily: EN, fontWeight: 700, fontSize: 300, lineHeight: 0.95, letterSpacing: 12, color: C.ice, marginTop: 4,
        filter: 'drop-shadow(0 0 50px rgba(101,72,255,.9))'}}>LAB</div>
    </div>

    <div style={{position: 'absolute', top: 700, width: '100%', display: 'flex', justifyContent: 'center'}}>
      <div style={{height: 2, width: 560, background: `linear-gradient(90deg, transparent, ${C.gold}, transparent)`}} />
    </div>

    <div dir="rtl" style={{position: 'absolute', top: 735, width: '100%', textAlign: 'center', fontFamily: AR, fontWeight: 700, fontSize: 128,
      color: C.ice, textShadow: '0 6px 40px rgba(0,0,0,.7)'}}>ابدأ من الصفر</div>
    <div dir="rtl" style={{position: 'absolute', top: 915, width: '100%', textAlign: 'center', fontFamily: AR, fontWeight: 600, fontSize: 50, color: '#c9c0ff'}}>
      <span>3 أيام</span><span style={{color: C.violet, margin: '0 22px'}}>|</span><span>4 مجالات</span><span style={{color: C.violet, margin: '0 22px'}}>|</span><span>تجربة وحدة</span>
    </div>

    <div dir="rtl" style={{position: 'absolute', top: 1035, left: 110, right: 110, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20}}>
      {chips.map((c) => (
        <div key={c} style={{padding: '22px 10px', borderRadius: 20, textAlign: 'center', background: 'linear-gradient(160deg, rgba(17,26,46,.9), rgba(8,8,20,.85))',
          border: '1.5px solid rgba(101,72,255,.75)', boxShadow: '0 0 34px rgba(49,56,255,.28), inset 0 0 24px rgba(101,72,255,.12)',
          fontFamily: /[A-Za-z]/.test(c) ? EN : AR, fontWeight: 700, fontSize: /[A-Za-z]/.test(c) ? 40 : 44, color: C.ice}}>{c}</div>
      ))}
    </div>

    <div style={{position: 'absolute', top: 1335, width: '100%', display: 'flex', justifyContent: 'center'}}>
      <div style={{padding: '20px 44px', borderRadius: 20, border: `2px solid ${C.gold}`, background: 'rgba(8,8,20,.75)', boxShadow: '0 0 60px rgba(217,184,108,.32)',
        display: 'flex', alignItems: 'center', gap: 24}}>
        <span style={{fontFamily: EN, fontWeight: 700, fontSize: 70, ...goldText}}>100% FREE</span>
        <span style={{width: 2, height: 54, background: 'rgba(217,184,108,.5)'}} />
        <span dir="rtl" style={{fontFamily: AR, fontWeight: 700, fontSize: 56, ...goldText}}>مجانية بالكامل</span>
      </div>
    </div>
    <div style={{position: 'absolute', top: 1505, width: '100%', textAlign: 'center', fontFamily: EN, fontWeight: 700, fontSize: 40, letterSpacing: 6, color: C.ice}}>
      16 · 17 · 19 DECEMBER 2026
    </div>
    <div style={{position: 'absolute', top: 1565, width: '100%', textAlign: 'center', fontFamily: EN, fontWeight: 500, fontSize: 28, letterSpacing: 12, color: '#b9b3ff'}}>
      ONLINE VIA ZOOM
    </div>
  </AbsoluteFill>
);
