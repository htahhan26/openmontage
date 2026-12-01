import React from "react";
import { AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing, delayRender, continueRender } from "remotion";

const NAVY = "#0B1F3A", GOLD = "#C9A24B", WHITE = "#FFFFFF";
type W = { w: string; s: number; e: number };
export type DolamaProps = { words: W[] };

const FONTS = [
  ["CairoAr", "dolama/cairo-arabic-700-normal.woff2", 700],
  ["CairoAr", "dolama/cairo-arabic-900-normal.woff2", 900],
  ["CairoLa", "dolama/cairo-latin-700-normal.woff2", 700],
  ["CairoLa", "dolama/cairo-latin-800-normal.woff2", 800],
] as const;
const FF = "CairoLa, CairoAr, sans-serif";
const useFonts = () => {
  const [h] = React.useState(() => delayRender("fonts"));
  React.useEffect(() => {
    Promise.all(FONTS.map(([f, u, w]) => new FontFace(f, `url(${staticFile(u)})`, { weight: String(w) }).load().then((ff) => document.fonts.add(ff)))).finally(() => continueRender(h));
  }, [h]);
};

// big / gold key words by word index (corrected transcript)
const GOLD_IDX = new Set([6, 37, 79, 82, 89, 139]);
const BIG_IDX = new Set([6, 43, 44, 62, 63, 64, 79, 80, 82, 83, 89, 106, 107, 138, 139, 149, 150]);

const Pop: React.FC<{ start: number; big?: boolean; gold?: boolean; children: React.ReactNode }> = ({ start, big, gold, children }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const sp = spring({ frame: f - start, fps, config: { damping: 11, stiffness: 220, mass: 0.6 } });
  const scale = interpolate(sp, [0, 1], [big ? 0.55 : 0.8, 1]);
  const o = interpolate(f - start, [0, 3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <span style={{ display: "inline-block", transform: `scale(${scale})`, opacity: o, color: gold ? GOLD : WHITE, fontSize: big ? 104 : 76, fontWeight: big ? 900 : 700, margin: "0 12px", lineHeight: 1.25, textShadow: "0 4px 24px rgba(11,31,58,.85), 0 0 3px rgba(11,31,58,.9)" }}>{children}</span>;
};

const Captions: React.FC<{ words: W[] }> = ({ words }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  // build cues: <=3 words (<=2 lines), break on gaps
  const cues: number[][] = []; let cur: number[] = [];
  words.forEach((w, i) => {
    const bigHere = BIG_IDX.has(i);
    if (cur.length && (cur.length >= 4 || w.s - words[cur[cur.length - 1]].e > 0.5 || (bigHere && cur.length >= 2))) { cues.push(cur); cur = []; }
    cur.push(i);
  }); if (cur.length) cues.push(cur);
  const cue = cues.find((c, k) => { const st = words[c[0]].s; const en = (cues[k + 1] ? words[cues[k + 1][0]].s : 99); return t >= st - 0.02 && t < Math.min(words[c[c.length - 1]].e + 0.35, en); });
  if (!cue) return null;
  return (
    <div style={{ position: "absolute", left: 40, right: 40, top: 1460, height: 330, display: "flex", justifyContent: "center", alignItems: "center", flexWrap: "wrap", direction: "rtl", fontFamily: FF, textAlign: "center" }}>
      {cue.map((i) => { const w = words[i]; if (t < w.s - 0.02) return null; return <Pop key={i} start={Math.round(w.s * fps)} big={BIG_IDX.has(i)} gold={GOLD_IDX.has(i)}>{w.w}</Pop>; })}
    </div>
  );
};

const Tag: React.FC<{ at: number; dur: number; text: string; top?: number; gold?: boolean }> = ({ at, dur, text, top = 150, gold }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const a = Math.round(at * fps), b = Math.round((at + dur) * fps);
  if (f < a || f > b) return null;
  const sp = spring({ frame: f - a, fps, config: { damping: 16, stiffness: 140 } });
  const out = interpolate(f, [b - 8, b], [1, 0], { extrapolateLeft: "clamp" });
  return (
    <div style={{ position: "absolute", top, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: out, transform: `translateY(${(1 - sp) * -40}px)`, direction: "rtl", fontFamily: FF }}>
      <div style={{ background: "rgba(11,31,58,.82)", border: `2px solid ${gold ? GOLD : "rgba(255,255,255,.55)"}`, color: gold ? GOLD : WHITE, padding: "14px 40px", borderRadius: 60, fontSize: 56, fontWeight: 800, letterSpacing: 1 }}>{text}</div>
    </div>
  );
};

const Number2: React.FC = () => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const a = Math.round(29.0 * fps), b = Math.round(33.0 * fps);
  if (f < a || f > b) return null;
  const sp = spring({ frame: f - a, fps, config: { damping: 15, stiffness: 120 } });
  const p = interpolate(f, [Math.round(30.1 * fps), Math.round(31.0 * fps)], [0, 1], { easing: Easing.out(Easing.cubic), extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const v = Math.round(1200 + (4000 - 1200) * p);
  const out = interpolate(f, [b - 8, b], [1, 0], { extrapolateLeft: "clamp" });
  return (
    <div style={{ position: "absolute", top: 120, left: 60, right: 60, opacity: out * sp, transform: `scale(${0.85 + 0.15 * sp})`, fontFamily: FF, textAlign: "center" }}>
      <div style={{ background: "rgba(11,31,58,.88)", borderRadius: 32, padding: "30px 20px", border: "1.5px solid rgba(255,255,255,.2)" }}>
        <div style={{ fontSize: 170, fontWeight: 800, color: WHITE, direction: "ltr" }}><span style={{ color: GOLD }}>$</span>{v.toLocaleString("en-US")}</div>
        <div style={{ width: 240 * Math.max(p, 0.15), height: 4, background: GOLD, margin: "6px auto 0" }} />
        <div style={{ marginTop: 10, fontSize: 40, color: "rgba(255,255,255,.8)", direction: "rtl", fontWeight: 700 }}>شهرياً</div>
      </div>
    </div>
  );
};

const Steps: React.FC = () => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const items = [[39.2, "التزام"], [41.0, "رأس مال بسيط"], [43.9, "مجال التداول والاستثمار"]] as const;
  const a = Math.round(38.0 * fps), b = Math.round(44.6 * fps);
  if (f < a || f > b) return null;
  const out = interpolate(f, [b - 8, b], [1, 0], { extrapolateLeft: "clamp" });
  return (
    <div style={{ position: "absolute", top: 130, left: 70, right: 70, opacity: out, direction: "rtl", fontFamily: FF }}>
      {items.map(([t0, txt], i) => {
        const s0 = Math.round(t0 * fps);
        const sp = spring({ frame: f - s0, fps, config: { damping: 16, stiffness: 150 } });
        return f < s0 ? null : (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 20, marginBottom: 16, background: "rgba(11,31,58,.85)", padding: "16px 28px", borderRadius: 28, transform: `translateX(${(1 - sp) * 220}px)`, opacity: sp, borderRight: `6px solid ${GOLD}` }}>
            <div style={{ color: GOLD, fontSize: 56, fontWeight: 900 }}>{i + 1}</div>
            <div style={{ color: WHITE, fontSize: 52, fontWeight: 800 }}>{txt}</div>
          </div>
        );
      })}
    </div>
  );
};

const Lines: React.FC = () => {
  const f = useCurrentFrame();
  const lines = [0, 1, 2, 3].map((i) => {
    const x = ((f * (1.2 + i * 0.4) + i * 300) % 1400) - 160;
    return <div key={i} style={{ position: "absolute", top: 40 + i * 22, left: x, width: 160 + i * 60, height: 2, background: "rgba(255,255,255,.28)" }} />;
  });
  return <>{lines}</>;
};

const EndCard: React.FC = () => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const a = Math.round(60.8 * fps);
  const o = interpolate(f, [a, a + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s = (d: number) => spring({ frame: f - a - d, fps, config: { damping: 18, stiffness: 120 } });
  if (f < a) return null;
  return (
    <AbsoluteFill style={{ background: `rgba(11,31,58,${0.82 * o})`, fontFamily: FF, alignItems: "center", justifyContent: "center", direction: "ltr" }}>
      <div style={{ textAlign: "center", transform: `scale(${0.94 + 0.06 * s(4)})`, opacity: s(4) }}>
        <div style={{ color: WHITE, fontSize: 108, fontWeight: 800, letterSpacing: 6 }}>DOLAMA JIBREEL</div>
        <div style={{ width: 360 * s(10), height: 4, background: GOLD, margin: "26px auto" }} />
        <div style={{ color: GOLD, fontSize: 38, fontWeight: 700, letterSpacing: 8, opacity: s(14) }}>TRADING & INVESTMENT MENTOR</div>
        <div style={{ color: "rgba(255,255,255,.85)", fontSize: 32, fontWeight: 700, letterSpacing: 5, marginTop: 70, opacity: s(22) }}>A BIGGER VISION. A NEW CHAPTER.</div>
      </div>
    </AbsoluteFill>
  );
};

const SNAPS = [0.15, 3.4, 8.1, 12.9, 16.8, 20.3, 23.9, 28.4, 33.1, 37.7, 44.4, 49.8, 53.9];

export const DolamaReel: React.FC<DolamaProps> = ({ words }) => {
  useFonts();
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  const musicVol = interpolate(t, [0, 1.6, 56.5, 63.5], [0, 0.2, 0.2, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const flash = Math.max(0, 1 - Math.abs(t - 0.15) / 0.12) * 0.35;
  return (
    <AbsoluteFill style={{ background: NAVY }}>
      <OffthreadVideo src={staticFile("dolama/camera.mp4")} muted style={{ width: "100%", height: "100%" }} />
      <AbsoluteFill style={{ background: `linear-gradient(180deg, rgba(11,31,58,.55) 0%, rgba(11,31,58,0) 22%, rgba(11,31,58,0) 58%, rgba(11,31,58,.78) 100%)` }} />
      <Lines />
      <Tag at={4.1} dur={2.2} text="كل يوم" />
      <Tag at={7.2} dur={2.4} text="وضع البلد" />
      <Tag at={16.2} dur={3} text="غيّر حالك" gold />
      <Tag at={21.4} dur={2.6} text="بعز الوجع" />
      <Tag at={24.6} dur={2.4} text="فرصة" gold />
      <Number2 />
      <Tag at={33.0} dur={2.8} text="من تلفونك" gold />
      <Steps />
      <Tag at={45.4} dur={4.3} text="التداول · الاستثمار · ريادة الأعمال" />
      <Tag at={50.2} dur={3.4} text="أقل وقت · أحسن طريقة" />
      <Tag at={54.1} dur={2.4} text="الذكاء الاصطناعي" gold />
      <Tag at={57.6} dur={3} text="ابعتلي رسالة" gold />
      <Captions words={words} />
      <AbsoluteFill style={{ background: `rgba(255,255,255,${flash})` }} />
      <EndCard />
      <Audio src={staticFile("dolama/voice_norm.wav")} />
      <Audio src={staticFile("dolama/music.mp3")} volume={musicVol} />
      <Sequence from={Math.round(0.1 * fps)}><Audio src={staticFile("dolama/impact_hit.wav")} volume={0.9} /></Sequence>
      {SNAPS.slice(1).map((s) => <Sequence key={s} from={Math.round((s - 0.05) * fps)}><Audio src={staticFile("dolama/whoosh.wav")} volume={0.15} /></Sequence>)}
      {[6, 43, 79, 82, 89, 139].map((i) => words[i] ? <Sequence key={i} from={Math.round(words[i].s * fps)}><Audio src={staticFile("dolama/pop.wav")} volume={0.5} /></Sequence> : null)}
    </AbsoluteFill>
  );
};
