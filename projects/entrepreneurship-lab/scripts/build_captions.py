"""Map Whisper word timings onto the edited timeline, apply spelling corrections
(the speech itself is unchanged), chunk into short RTL caption cards, write JSON + SRT."""
import json
edl = json.load(open("artifacts/edl.json"))
words = [w for s in json.load(open("analysis/transcript.json")) for w in s["words"] if not 45.4 < w["s"] < 54.5]
# 45.5-54.5 re-transcribed alone: the full-file pass hallucinated a word there
fix = [dict(w, s=w["s"] + 45.5, e=w["e"] + 45.5) for s in json.load(open("analysis/transcript_45-54_retake.json")) for w in s["words"]]
words = sorted(words + fix, key=lambda w: w["s"])
FIX = {"رياضة": "ريادة", "لرياضة": "لريادة", "عماله": "عمّال", "بغير": "بيغيّر",
       "الصناعي": "الاصطناعي", "كثير": "كتير", "اعملنا": "عملنا", "الأسئيات": "الأساسيات",
       "ونتنقل": "وننتقل", "السفر": "الصفر.", "موائدنا": "مواعيدنا", "جوازة": "جائزة",
       "تظلك": "تضلّك", "انت": "إنت", "أفاق": "آفاق", "لاب": "LAB", "منه": "منه.",
       "مقعدك": "مقعدك", "Online": "Online", "Business": "Business", "عمداري": "على مدار", "راح": "رح", "online": "Online"}
# whisper hallucinated "مجانية" at 50.80 (re-transcription confirmed: "ورشة العمل رح تكون online")
out = []
for w in words:
    t = w["w"].strip()
    if not t: continue
    t = FIX.get(t, t)
    for s in edl["segments"]:
        if w["e"] > s["src_in"] + 0.05 and w["s"] < s["src_out"] - 0.05:
            off = s["out_in"] - s["src_in"]
            st = max(w["s"], s["src_in"]) + off; en = min(w["e"], s["src_out"]) + off
            out.append({"w": t, "s": round(st, 3), "e": round(max(en, st + 0.08), 3), "seg": s["id"]})
            break
# chunk by hand-picked phrase sizes (natural breath groups, max ~4 short words)
SIZES = [3,2,3,4, 3,3,3,3, 2,2,3, 3,3,3, 3,3,2,3,2,3, 4,2,3,3, 3,2,3,3,3, 4,3, 4,2,3,3,2, 1,5,1, 3,3, 4,3,2, 3,4]
chunks, i = [], 0
for n in SIZES:
    cw = out[i:i + n]; i += n
    if not cw: break
    nxt = out[i] if i < len(out) else None
    chunks.append({"s": cw[0]["s"], "e": nxt["s"] if nxt and nxt["s"] - cw[-1]["e"] < 0.35 else cw[-1]["e"] + 0.2, "words": cw})
print([w["w"] for w in out[i:]])
json.dump({"words": out, "chunks": chunks}, open("composition/src/data/captions.json", "w"), ensure_ascii=False, indent=1)
def ts(x):
    h, m = int(x // 3600), int(x % 3600 // 60); return f"{h:02d}:{m:02d}:{x % 60:06.3f}".replace(".", ",")
with open("assets/subtitles.srt", "w") as f:
    for i, c in enumerate(chunks, 1):
        f.write(f"{i}\n{ts(c['s'])} --> {ts(c['e'])}\n‫{' '.join(w['w'] for w in c['words'])}‬\n\n")
for c in chunks: print(f"{c['s']:6.2f}-{c['e']:6.2f}", " ".join(w["w"] for w in c["words"]))
