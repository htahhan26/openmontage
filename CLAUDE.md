# OpenMontage

**MANDATORY: Read [`AGENT_GUIDE.md`](AGENT_GUIDE.md) before responding to ANY user message.**

Do not act on the user's request until you have read AGENT_GUIDE.md.
It contains routing rules that determine your first action based on what the user asked.
Skipping it WILL cause you to take the wrong action.

There are no instructions in this file. All instructions are in AGENT_GUIDE.md.

---

## Owner brand default — Hussein Tahhan (binding for every video)

Every video produced in this repo (Reels and Stories) follows
[`styles/brand/husseintahhan/STYLE_GUIDE.md`](styles/brand/husseintahhan/STYLE_GUIDE.md)
(v1.1), with [`video-style-guide.png`](styles/brand/husseintahhan/video-style-guide.png) as the visual reference.
The `.md` values are exact and win over the image if they disagree.

- Read STYLE_GUIDE.md at the start of any production, after AGENT_GUIDE.md, and treat it as the
  locked style: it overrides playbook defaults for format, safe zones, palette, fonts, captions,
  hook, pacing, motion, audio, grade, CTA screen and on-screen content rules.
- Do NOT ask the user about style. Only ask about content (the script/on-screen text, the CTA
  keyword LAB / START / LEARN / GO) when it is not clear from the footage.
- Fonts: IBM Plex Sans Arabic is vendored in `styles/brand/husseintahhan/fonts/` (OFL). If
  `fc-list | grep -i "Plex Sans Arabic"` is empty, run
  `mkdir -p ~/.fonts && cp styles/brand/husseintahhan/fonts/*.ttf ~/.fonts/ && fc-cache -f`.
  Inter is installed system-wide.
- Before delivery, run the checklist in section 15 of STYLE_GUIDE.md and report it.
- Talk to the user in natural Palestinian Arabic unless they write in English.
