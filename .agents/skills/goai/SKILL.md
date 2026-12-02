---
name: goai
description: |
  Log into the user's own GO AI account (goai.global — Go Library, Go Intel, Go Lab, Go OS, membership)
  and read, explore, screenshot or save anything inside it. Use whenever the user mentions GO AI / goai.global /
  "حسابي على GO AI" / "فوت على حسابي" / "شو في بالمكتبة" / Go Library / Go Intel / Go Lab / Go OS,
  or asks for content that lives behind their GO AI login.
---

# goai — access the user's GO AI account

Script (run from the repo root): `node .agents/skills/goai/scripts/goai.cjs <command>`

| Command | Does |
|---|---|
| `status` | `LOGGED_IN` / `SESSION_EXPIRED` / `NOT_LOGGED_IN` |
| `login` | Logs in with `GOAI_USERNAME` + `GOAI_PASSWORD`, saves the session to `.goai/session.json` |
| `read <path>` | Title, full page text and every internal link (e.g. `read /my-account/`) |
| `map [path] --depth N` | Crawls the logged-in area and lists every page (start here to learn the account) |
| `shot <path>` | Full-page screenshot → `projects/_goai/<page>.png` (send it to the user) |
| `html <path>` | Saves the rendered HTML → `projects/_goai/` |
| `logout` | Deletes the saved session |

All of `read` / `shot` / `html` accept `--click "Label"` (repeatable) to navigate single-page apps by visible text.
A label that isn't on screen is skipped with a `WARN` (the app may already be there), so check the output's URL/text.

## Platform map (two sites, one login)

- **goai.global** — account side (WordPress): `/subs` dashboard, `/my-account/edit-profile/`, `/my-account/woo-wallet/`,
  `/my-account/view-subscription/<id>/`, `/subs/upgrade`, `/nomads`.
- **goaios.global (GO OS)** — the actual platform. Address it as `os:/path`. Login is GO ID single sign-on, handled
  automatically by `login` and every command. It's a single-page app — `/dashboard` is the entry; navigate by clicking:
  - Space selector: `Enter Learning` / `Enter Investment` / `Enter Trading`. The app remembers the last space;
    to switch, click `Back to dashboard selector` first, then `Enter <Space>`.
  - **Learning** bottom bar: `Home`, `Library`, `Lab`, `Quizzes`, `Sessions` (courses, lessons, quizzes, progress/XP).
  - **Investment**: portfolio tracker, screener, money management (4 sections).
  - **Trading**: live signals, chat, AI trading agents (7 sections).
  - The `## Buttons` list printed by `read` shows what can be clicked next.
- **GO Intel** is a Telegram bot (`t.me/GOAIINTELL_BOT`) — outside this skill's reach; tell the user to open it in Telegram.

Examples:
```bash
node .agents/skills/goai/scripts/goai.cjs read os:/dashboard --click "Back to dashboard selector" --click "Enter Trading"
node .agents/skills/goai/scripts/goai.cjs read os:/dashboard --click "Enter Learning" --click Library
node .agents/skills/goai/scripts/goai.cjs shot os:/dashboard --click Quizzes
```

## Workflow

1. Run `status`. If `LOGGED_IN` → go to step 4.
2. Try `login`. If it prints `NO_CREDENTIALS`, ask the user for credentials (step 3). Other results:
   - `LOGIN_FAILED: <site message>` → show the site's message in Arabic, ask the user to check the username/email and password. Don't retry with the same credentials (avoid locking the account).
   - `LOGIN_FAILED (no error shown…)` → likely verification/2FA: `shot /my-account/`, show the user, follow their lead.
3. **Getting credentials** — ask the user (in Palestinian Arabic) for their GO AI username or email and password,
   offering two ways, recommended first:
   - **Safest:** they add these two lines to the `.env` file at the repo root themselves (gitignored):
     ```
     GOAI_USERNAME=...
     GOAI_PASSWORD=...
     ```
   - **Quick:** they type them in chat. Tell them once, briefly, that the password then stays in the conversation history
     and they can change it later on the site. Then write them into `.env` with a script that prints nothing back —
     never echo, repeat, log or summarize the password anywhere, and never put it in a command's visible output or a commit.
   After credentials are in `.env`, run `login`.
4. Do what the user asked: `map` to discover sections, `read` for content, `shot` when they want to *see* a page.
   Summarize in Arabic; quote the platform's content accurately (it's trading/financial education — don't add claims the page doesn't make).
5. If any command prints `SESSION_EXPIRED`, run `login` again (credentials are in `.env`) and repeat the command.

## Hard rules

- **Read-only by default.** Never buy, subscribe, cancel, change plan, edit profile/password/email, submit identity verification (Sumsub/KYC), enter payment details, or delete anything unless the user explicitly asks for that exact action in this conversation — and confirm right before clicking. For such actions write a small one-off Playwright step that reuses `.goai/session.json`.
- Credentials live only in `.env` and the session only in `.goai/` — both gitignored. Never commit them, never send them to any other site or service, never print them.
- Only goai.global. Don't use the credentials anywhere else.
- Cloud sessions are wiped when they end: `.env` and the session go with them, so the user will be asked again next time. On the user's own machine they persist.
- Be gentle: no rapid-fire crawling (map caps at 150 pages); don't bulk-download paid content for redistribution.
