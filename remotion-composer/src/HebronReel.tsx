import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

// Atelier composition: Hebron workshop reel. Hand-authored, not template-based.

const GOLD = "#E8B94A";
const GOLD_SOFT = "#F4D98B";
const INK = "#05070D";
const FONT = "CairoReel, 'DejaVu Sans', sans-serif";

export const HEBRON_FPS = 30;
export const HEBRON_DURATION = 1220;

const fontCss = `
@font-face{font-family:CairoReel;font-weight:600;src:url(${staticFile("hebron/cairo1.ttf")});}
@font-face{font-family:CairoReel;font-weight:900;src:url(${staticFile("hebron/cairo2.ttf")});}
`;

const s = (t: number) => Math.round(t * HEBRON_FPS);

// ---- camera beats (seconds on the edited timeline) -------------------------
const BEATS: { t: number; from: number; to: number }[] = [
  { t: 0, from: 1.0, to: 1.07 },
  { t: 4.9, from: 1.1, to: 1.15 },
  { t: 12.46, from: 1.0, to: 1.06 },
  { t: 14.48, from: 1.09, to: 1.14 },
  { t: 17.0, from: 1.0, to: 1.05 },
  { t: 20.38, from: 1.1, to: 1.15 },
  { t: 23.7, from: 1.0, to: 1.06 },
  { t: 27.84, from: 1.09, to: 1.14 },
  { t: 31.88, from: 1.0, to: 1.07 },
  { t: 37.3, from: 1.08, to: 1.13 },
  { t: 99, from: 1, to: 1 },
];

const cameraScale = (frame: number) => {
  const t = frame / HEBRON_FPS;
  for (let i = 0; i < BEATS.length - 1; i++) {
    if (t >= BEATS[i].t && t < BEATS[i + 1].t) {
      return interpolate(t, [BEATS[i].t, BEATS[i + 1].t], [BEATS[i].from, BEATS[i].to], {
        easing: Easing.out(Easing.quad),
      });
    }
  }
  return 1;
};

// ---- segments that keep the original background (no cutout) -----------------
const FULL: [number, number][] = [
  [4.9, 17.0],
  [31.88, 34.8],
  [37.3, 38.55],
];
const inFull = (t: number) => FULL.some(([a, b]) => t >= a && t < b);
const CUT: [number, number][] = (() => {
  const out: [number, number][] = [];
  let p = 0;
  for (const [a, b] of FULL) {
    if (a > p) out.push([p, a]);
    p = b;
  }
  out.push([p, HEBRON_DURATION / HEBRON_FPS]);
  return out;
})();

// ---- big words behind the speaker -------------------------------------------
type Big = {
  at: number;
  until: number;
  lines: string[];
  gold?: number[]; // indexes of gold lines
  size?: number;
  y?: number;
  tag?: string; // small chip above, e.g. "01"
};

const BIG: Big[] = [
  { at: 0.0, until: 2.7, lines: ["استنى", "شوي"], gold: [1], size: 330 },
  { at: 2.7, until: 4.7, lines: ["مصدر", "دخل تاني؟"], gold: [0, 1], size: 290 },
  { at: 8.3, until: 9.2, lines: ["الذكاء", "الاصطناعي"], gold: [1], size: 250 },
  { at: 9.2, until: 9.9, lines: ["ريادة", "الأعمال"], gold: [1], size: 270 },
  { at: 9.9, until: 11.6, lines: ["الأسواق", "المالية"], gold: [1], size: 270 },
  { at: 11.7, until: 12.9, lines: ["متأخر", "بكتير"], gold: [0], size: 300 },
  { at: 13.8, until: 14.5, lines: ["الخليل"], gold: [0], size: 380 },
  { at: 14.5, until: 16.9, lines: ["ورشة", "عمل"], gold: [0], size: 330 },
  { at: 17.0, until: 20.3, lines: ["الذكاء", "الاصطناعي"], gold: [1], size: 250, tag: "01" },
  { at: 20.4, until: 23.6, lines: ["عقلية", "رائد أعمال"], gold: [1], size: 260, tag: "02" },
  { at: 23.7, until: 27.7, lines: ["الأسواق", "المالية"], gold: [1], size: 270, tag: "03" },
  { at: 27.84, until: 31.8, lines: ["أكتر من", "مصدر دخل"], gold: [1], size: 270, tag: "04" },
  { at: 31.9, until: 34.8, lines: ["ابعت لي", "كلمة"], gold: [0], size: 300 },
  { at: 34.8, until: 37.2, lines: ["الخليل"], gold: [0], size: 420 },
];

const BigWords: React.FC<{ b: Big; front?: boolean }> = ({ b, front }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = spring({ frame, fps, config: { damping: 16, stiffness: 120, mass: 0.7 } });
  const drift = interpolate(frame, [0, 120], [0, -26], { extrapolateRight: "extend" });
  const longest = Math.max(...b.lines.map((l) => l.length));
  const size = Math.min(front ? 165 : b.size ?? 280, Math.floor(900 / (longest * 0.56)));
  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        justifyContent: "flex-start",
        paddingTop: front ? 170 : b.y ?? 150,
        direction: "rtl",
        opacity: interpolate(a, [0, 1], [0, 1]),
        transform: `translateY(${interpolate(a, [0, 1], [60, 0]) + drift}px) scale(${interpolate(a, [0, 1], [1.12, 1])})`,
      }}
    >
      {b.tag && (
        <div
          style={{
            fontFamily: FONT,
            fontWeight: 600,
            fontSize: 54,
            color: GOLD,
            letterSpacing: 8,
            marginBottom: 6,
            direction: "ltr",
          }}
        >
          {b.tag} ——
        </div>
      )}
      {b.lines.map((l, i) => (
        <div
          key={i}
          style={{
            fontFamily: FONT,
            fontWeight: 900,
            fontSize: size,
            lineHeight: 0.98,
            color: b.gold?.includes(i) ? GOLD : "#FFFFFF",
            textShadow: b.gold?.includes(i)
              ? `0 0 60px rgba(232,185,74,0.35)`
              : "0 8px 60px rgba(0,0,0,0.5)",
            filter: front ? "drop-shadow(0 6px 18px rgba(0,0,0,0.7))" : undefined,
            whiteSpace: "nowrap",
          }}
        >
          {l}
        </div>
      ))}
    </AbsoluteFill>
  );
};

// ---- captions (2 lines max, key words larger + gold) ------------------------
const KEYWORDS = ["مصدر", "دخل", "الذكاء", "الاصطناعي", "الأسواق", "المالية", "الخليل", "ريادة", "الأعمال", "متأخر", "السبت", "الدخل"];

type Cap = { a: number; b: number; text: string };
const CAPS: Cap[] = [
  { a: 0.0, b: 0.9, text: "استنى شوي" },
  { a: 0.96, b: 3.66, text: "انت بالخليل وبدك مصدر دخل تاني؟" },
  { a: 3.68, b: 4.9, text: "تعالي احكي لك هاي الشغلة" },
  { a: 4.92, b: 6.54, text: "العالم اليوم بيتغير بسرعة" },
  { a: 6.56, b: 8.3, text: "واللي مش عم يتعلم كيف يستفيد" },
  { a: 8.34, b: 9.88, text: "من الذكاء الاصطناعي وريادة الأعمال" },
  { a: 9.9, b: 10.64, text: "والأسواق المالية" },
  { a: 10.66, b: 12.4, text: "ممكن يلاقي حاله متأخر بكتير" },
  { a: 12.46, b: 14.4, text: "عشان هيك جايين لعندكم على الخليل" },
  { a: 14.48, b: 15.6, text: "بورشة عمل مختلفة" },
  { a: 15.62, b: 16.9, text: "رح نحكي فيها عن" },
  { a: 17.0, b: 19.55, text: "كيف الذكاء الاصطناعي عم يغير طريقة شغلنا" },
  { a: 19.6, b: 20.36, text: "وصناعة الدخل" },
  { a: 20.38, b: 22.66, text: "وكيف تبدأ تفكر بعقلية رائد أعمال" },
  { a: 22.68, b: 23.68, text: "وتبني لك مشروع" },
  { a: 23.7, b: 25.4, text: "وكيف تستغل الأسواق المالية" },
  { a: 25.46, b: 27.8, text: "وشو لازم تعرف قبل ما تدخل عالم الاستثمار" },
  { a: 27.84, b: 30.3, text: "وكيف ممكن تبني لك أكتر من مصدر دخل" },
  { a: 30.42, b: 31.84, text: "وتوسع خياراتك المالية" },
  { a: 31.88, b: 33.14, text: "فكل اللي بدي ياه منك" },
  { a: 33.2, b: 34.12, text: "عشان تكون موجود معنا" },
  { a: 34.16, b: 35.18, text: "تبعت لي كلمة الخليل" },
  { a: 35.22, b: 36.44, text: "ورح أبعت لك كل التفاصيل" },
  { a: 36.5, b: 37.25, text: "وأحجز لك مقعدك" },
  { a: 37.3, b: 38.55, text: "فمنشوفكم يوم السبت" },
];

const Caption: React.FC<{ c: Cap }> = ({ c }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = c.text.split(" ");
  const dur = s(c.b) - s(c.a);
  const a = spring({ frame, fps, config: { damping: 18, stiffness: 160, mass: 0.6 } });
  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: 250,
        direction: "rtl",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "baseline",
          gap: "6px 22px",
          maxWidth: 940,
          transform: `translateY(${interpolate(a, [0, 1], [22, 0])}px)`,
          opacity: a,
        }}
      >
        {words.map((w, i) => {
          const key = KEYWORDS.includes(w);
          const wStart = (i / words.length) * dur * 0.85;
          const active = frame >= wStart;
          return (
            <span
              key={i}
              style={{
                fontFamily: FONT,
                fontWeight: key ? 900 : 600,
                fontSize: key ? 92 : 68,
                color: key ? GOLD : "#FFFFFF",
                opacity: active ? 1 : 0.6,
                textShadow: "0 4px 24px rgba(0,0,0,0.85), 0 0 2px rgba(0,0,0,0.9)",
                lineHeight: 1.15,
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---- ending: date lockup ----------------------------------------------------
const DateCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const a = spring({ frame, fps, config: { damping: 14, stiffness: 110, mass: 0.8 } });
  const line = interpolate(frame, [0, 24], [0, 560], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-start", paddingTop: 300, direction: "rtl" }}>
      <div style={{ opacity: a, transform: `scale(${interpolate(a, [0, 1], [1.2, 1])})`, textAlign: "center" }}>
        <div style={{ fontFamily: FONT, fontWeight: 600, fontSize: 90, color: "#fff", letterSpacing: 4 }}>السبت</div>
        <div
          style={{
            fontFamily: FONT,
            fontWeight: 900,
            fontSize: 250,
            color: GOLD,
            lineHeight: 1,
            direction: "ltr",
            textShadow: "0 0 70px rgba(232,185,74,0.4)",
          }}
        >
          5·12·2026
        </div>
        <div style={{ height: 3, width: line, background: GOLD, margin: "26px auto" }} />
        <div style={{ fontFamily: FONT, fontWeight: 900, fontSize: 150, color: "#fff" }}>الخليل</div>
      </div>
    </AbsoluteFill>
  );
};

// ---- background ----------------------------------------------------------------
const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const sx = 50 + Math.sin(frame / 90) * 8;
  const sy = 36 + Math.cos(frame / 110) * 5;
  return (
    <AbsoluteFill style={{ background: INK }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 80% 55% at ${sx}% ${sy}%, rgba(30,52,96,0.85) 0%, rgba(8,14,30,0.7) 45%, ${INK} 80%)`,
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at ${100 - sx}% 78%, rgba(232,185,74,0.10) 0%, rgba(232,185,74,0) 40%)`,
        }}
      />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%)" }} />
    </AbsoluteFill>
  );
};

// ---- main ---------------------------------------------------------------------
export const HebronReel: React.FC = () => {
  const frame = useCurrentFrame();
  const scale = cameraScale(frame);
  const sfxPoints = [0, 2.84, 9.2, 11.76, 14.0, 17.0, 20.38, 23.7, 27.84, 34.9];
  const whooshPoints = [4.9, 12.46, 14.48, 31.88, 37.3];

  return (
    <AbsoluteFill style={{ background: INK }}>
      <style>{fontCss}</style>
      <Audio src={staticFile("hebron/voice.mp4")} />
      <Audio src={staticFile("hebron/bed.wav")} volume={(f) => interpolate(f, [0, 60, 1000, 1220], [0, 0.35, 0.35, 0], { extrapolateRight: "clamp" })} />
      <Sequence from={0} durationInFrames={40}>
        <Audio src={staticFile("hebron/hit.wav")} volume={0.55} />
      </Sequence>
      {sfxPoints.slice(1).map((t, i) => (
        <Sequence key={"t" + i} from={s(t)} durationInFrames={10}>
          <Audio src={staticFile("hebron/tick.wav")} volume={0.35} />
        </Sequence>
      ))}
      {whooshPoints.map((t, i) => (
        <Sequence key={"w" + i} from={Math.max(0, s(t) - 6)} durationInFrames={24}>
          <Audio src={staticFile("hebron/whoosh.wav")} volume={0.4} />
        </Sequence>
      ))}

      <Background />

      {/* behind the speaker */}
      <AbsoluteFill style={{ transform: `scale(${1 + (scale - 1) * 0.4})` }}>
        {BIG.filter((b) => !inFull(b.at)).map((b, i) => (
          <Sequence key={i} from={s(b.at)} durationInFrames={Math.max(1, s(b.until) - s(b.at))}>
            <BigWords b={b} />
          </Sequence>
        ))}
        <Sequence from={s(38.55)} durationInFrames={HEBRON_DURATION - s(38.55)}>
          <DateCard />
        </Sequence>
      </AbsoluteFill>

      {/* the speaker, cut out */}
      <AbsoluteFill style={{ transform: `scale(${scale})`, transformOrigin: "50% 62%" }}>
        {CUT.map(([a, b], i) => (
          <Sequence key={"c" + i} from={s(a)} durationInFrames={s(b) - s(a)}>
            <AbsoluteFill
              style={{
                filter:
                  "drop-shadow(0 0 3px rgba(140,180,255,0.55)) drop-shadow(0 0 38px rgba(50,100,220,0.35))",
              }}
            >
              <OffthreadVideo src={staticFile("hebron/person.webm")} transparent muted trimBefore={s(a)} />
            </AbsoluteFill>
          </Sequence>
        ))}
        {FULL.map(([a, b], i) => (
          <Sequence key={"f" + i} from={s(a)} durationInFrames={s(b) - s(a)}>
            <OffthreadVideo src={staticFile("hebron/full.mp4")} muted trimBefore={s(a)} />
          </Sequence>
        ))}
      </AbsoluteFill>

      {/* keywords in front during full-frame segments */}
      {BIG.filter((b) => inFull(b.at)).map((b, i) => (
        <Sequence key={"fb" + i} from={s(b.at)} durationInFrames={Math.max(1, s(b.until) - s(b.at))}>
          <BigWords b={b} front />
        </Sequence>
      ))}

      {/* captions */}
      {CAPS.map((c, i) => (
        <Sequence key={i} from={s(c.a)} durationInFrames={Math.max(1, s(c.b) - s(c.a))}>
          <Caption c={c} />
        </Sequence>
      ))}

      {/* subtle film grade on top */}
      <AbsoluteFill
        style={{
          background: "linear-gradient(180deg, rgba(5,7,13,0.0) 60%, rgba(5,7,13,0.3) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
