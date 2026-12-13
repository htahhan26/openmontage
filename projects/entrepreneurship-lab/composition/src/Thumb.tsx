import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {C, EN, AR, Fonts, goldText} from './Reel';

// Reel cover 1080x1920. Everything that matters sits inside the 4:5 grid crop (y 285-1635).
export const Thumb: React.FC = () => (
  <AbsoluteFill style={{background: C.navy}}>
    <Fonts />
    <AbsoluteFill style={{transform: 'translate(-90px, -150px) scale(1.12) scaleX(-1)', transformOrigin: '50% 30%'}}>
      <Img src={staticFile('thumb_face.png')} style={{width: '100%', height: '100%'}} />
    </AbsoluteFill>
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(8,8,20,.55) 0%, rgba(8,8,20,0) 20%, rgba(8,8,20,0) 50%, rgba(8,8,20,.9) 64%, #080814 80%)'}} />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 38%, transparent 45%, rgba(8,8,20,.6) 100%)'}} />
    {/* top label */}
    <div style={{position: 'absolute', top: 330, width: '100%', display: 'flex', justifyContent: 'center'}}>
      <div style={{padding: '14px 32px', borderRadius: 999, background: 'rgba(8,8,20,.65)', border: '1.5px solid rgba(101,72,255,.75)',
        fontFamily: EN, fontWeight: 700, fontSize: 32, letterSpacing: 8, color: C.ice, boxShadow: '0 0 40px rgba(101,72,255,.4)'}}>ENTREPRENEURSHIP LAB</div>
    </div>
    {/* headline */}
    <div dir="rtl" style={{position: 'absolute', top: 1150, width: '100%', textAlign: 'center'}}>
      <div style={{fontFamily: AR, fontWeight: 700, fontSize: 150, lineHeight: 1.1, color: C.ice, textShadow: '0 6px 40px rgba(0,0,0,.8)',
        filter: 'drop-shadow(0 0 26px rgba(101,72,255,.55))'}}>ابدأ من الصفر</div>
      <div style={{fontFamily: AR, fontWeight: 600, fontSize: 56, color: '#c9c0ff', marginTop: 14}}>
        <span>3 أيام</span><span style={{color: C.violet, margin: '0 22px'}}>|</span><span>4 مجالات</span><span style={{color: C.violet, margin: '0 22px'}}>|</span><span>تجربة وحدة</span>
      </div>
    </div>
    {/* free badge */}
    <div style={{position: 'absolute', top: 1470, width: '100%', display: 'flex', justifyContent: 'center', gap: 22, alignItems: 'center'}}>
      <div style={{padding: '18px 40px', borderRadius: 18, border: `2px solid ${C.gold}`, background: 'rgba(8,8,20,.7)', boxShadow: '0 0 50px rgba(217,184,108,.3)',
        display: 'flex', alignItems: 'center', gap: 22}}>
        <span style={{fontFamily: EN, fontWeight: 700, fontSize: 64, ...goldText}}>100% FREE</span>
        <span style={{width: 2, height: 50, background: 'rgba(217,184,108,.5)'}} />
        <span dir="rtl" style={{fontFamily: AR, fontWeight: 700, fontSize: 52, ...goldText}}>مجانية بالكامل</span>
      </div>
    </div>
    <div style={{position: 'absolute', top: 1610, width: '100%', textAlign: 'center', fontFamily: EN, fontWeight: 500, fontSize: 30, letterSpacing: 8, color: C.ice, opacity: .85}}>
      16 · 17 · 19 DEC · ONLINE VIA ZOOM
    </div>
  </AbsoluteFill>
);
