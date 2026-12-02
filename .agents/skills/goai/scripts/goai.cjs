#!/usr/bin/env node
// goai.cjs — logged-in access to goai.global for Claude Code.
// Commands:
//   status                 is a saved session valid?
//   login                  log in with GOAI_USERNAME / GOAI_PASSWORD (env or .env), save session
//   read <path|url> [--click "Text"]...   print page title, main text and links
//                          (GO OS app pages: use os:/path, e.g. read os:/dashboard --click "Enter Learning" --click Library)
//   map [path] [--depth N] crawl internal links (default from /my-account, depth 2)
//   shot <path|url>        full-page screenshot -> projects/_goai/
//   html <path|url>        save rendered HTML -> projects/_goai/
//   logout                 delete the saved session
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

const BASE = 'https://goai.global';
const OS = 'https://goaios.global'; // the actual platform (Library, Lab, OS, Intel) — GO ID single sign-on
const ROOT = process.cwd();
const STATE_DIR = path.join(ROOT, '.goai');
const STATE = path.join(STATE_DIR, 'session.json');
const OUT = path.join(ROOT, 'projects', '_goai');
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36';

function loadEnv() {
  const f = path.join(ROOT, '.env');
  if (!fs.existsSync(f)) return;
  for (const line of fs.readFileSync(f, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*(GOAI_[A-Z_]+)\s*=\s*(.*)\s*$/);
    if (m && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
}
const abs = (p) => /^https?:/.test(p) ? p : p.startsWith('os:') ? OS + (p.slice(3) || '/')
  : BASE + (p.startsWith('/') ? p : '/' + p);
const slug = (u) => new URL(u).pathname.replace(/^\/|\/$/g, '').replace(/[^\w-]+/g, '_') || 'home';
const die = (msg, code = 1) => { console.error(msg); process.exit(code); };

async function open({ needState = true } = {}) {
  const browser = await chromium.launch();
  const hasState = fs.existsSync(STATE);
  if (needState && !hasState) { await browser.close(); die('NOT_LOGGED_IN: run `login` first', 10); }
  const ctx = await browser.newContext({ userAgent: UA, viewport: { width: 1440, height: 900 },
    storageState: hasState ? STATE : undefined });
  return { browser, ctx, page: await ctx.newPage() };
}
// Logged in = WordPress auth cookie present AND the login form isn't what we're looking at.
async function isLoggedIn(page) {
  const cookies = await page.context().cookies(BASE);
  const authed = cookies.some((c) => c.name.startsWith('wordpress_logged_in_'));
  const loginForm = await page.locator('form:has(#password) #username').isVisible().catch(() => false);
  return authed && !loginForm;
}
async function goto(page, url) {
  await page.goto(abs(url), { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
}
// GO OS: if the "Login with GO ID" screen shows, click it (SSO rides on the goai.global session).
async function osSSO(page) {
  const btn = page.getByText('Login with GO ID');
  if (!(await btn.isVisible().catch(() => false))) return;
  await btn.click();
  await page.waitForURL((u) => !/goaios\.global\/?$/.test(u.toString()), { timeout: 30000 }).catch(() => {});
  await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
}
async function guard(page) {
  if (page.url().startsWith(OS)) {
    await osSSO(page);
    if (await page.getByText('Login with GO ID').isVisible().catch(() => false)) die('SESSION_EXPIRED: run `login` again', 11);
    return;
  }
  if (!(await isLoggedIn(page))) die('SESSION_EXPIRED: run `login` again', 11);
}
// Single-page app navigation: click visible text labels in order.
async function clicks(page, labels) {
  for (const t of labels) {
    const el = page.getByText(t, { exact: true }).or(page.getByRole('button', { name: t })).or(page.getByRole('link', { name: t })).first();
    // Apps remember state (e.g. last chosen space), so a step may already be done: warn and move on.
    const ok = await el.click({ timeout: 8000 }).then(() => true, () => false);
    if (!ok) { console.error(`WARN: "${t}" not found on ${page.url()} — skipped`); continue; }
    await page.waitForTimeout(2500);
    await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {});
  }
}
const clickArgs = (a) => a.flatMap((x, i) => (x === '--click' && a[i + 1] ? [a[i + 1]] : []));

async function login() {
  loadEnv();
  const u = process.env.GOAI_USERNAME, p = process.env.GOAI_PASSWORD;
  if (!u || !p) die('NO_CREDENTIALS: set GOAI_USERNAME and GOAI_PASSWORD in .env', 12);
  const { browser, ctx, page } = await open({ needState: false });
  await goto(page, '/my-account/');
  if (!(await isLoggedIn(page))) {
    await page.fill('#username', u);
    await page.fill('#password', p);
    await page.check('#rememberme').catch(() => {});
    await Promise.all([
      page.waitForNavigation({ waitUntil: 'domcontentloaded', timeout: 60000 }).catch(() => {}),
      page.click('form:has(#password) button[type=submit]'),
    ]);
    await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
  }
  if (await isLoggedIn(page)) { await goto(page, OS + '/'); await osSSO(page); console.log('GO_OS', page.url()); }
  if (!(await isLoggedIn(page))) {
    const errs = (await page.locator('.woocommerce-error, [role=alert], .woocommerce-notices-wrapper').allInnerTexts().catch(() => []))
      .map((t) => t.replace(/\s+/g, ' ').trim()).filter(Boolean);
    const err = [...new Set(errs)].join(' | ');
    await browser.close();
    die('LOGIN_FAILED' + (err ? ': ' + err.slice(0, 300) : ' (no error shown — maybe 2FA/verification; check with `shot /my-account/`)'), 13);
  }
  fs.mkdirSync(STATE_DIR, { recursive: true, mode: 0o700 });
  await ctx.storageState({ path: STATE });
  fs.chmodSync(STATE, 0o600);
  console.log('LOGGED_IN', page.url());
  await browser.close();
}

async function extract(page) {
  return page.evaluate((base) => {
    const root = document.querySelector('main') || document.body;
    // innerText on the live node keeps the rendered line breaks (a detached clone loses them)
    const text = root.innerText.replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
    const links = [...document.querySelectorAll('a[href]')]
      .map((a) => ({ t: a.innerText.replace(/\s+/g, ' ').trim(), h: a.href.split('#')[0] }))
      .filter((l) => (l.h.startsWith(base) || l.h.startsWith('https://goaios.global')) && !/logout|wp-login|customer-logout|add-to-cart|\.(jpg|png|webp|svg)$/i.test(l.h));
    const seen = new Set();
    const buttons = [...new Set([...document.querySelectorAll('button,[role=button],[role=tab]')]
      .map((b) => (b.innerText || b.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim()).filter((t) => t && t.length < 40))];
    return { title: document.title, text, buttons, links: links.filter((l) => !seen.has(l.h) && seen.add(l.h)) };
  }, BASE);
}

async function read(url, labels = []) {
  const { browser, ctx, page } = await open();
  await goto(page, url); await guard(page); await clicks(page, labels);
  const r = await extract(page);
  console.log(`# ${r.title}\nURL: ${page.url()}\n\n${r.text.slice(0, 60000)}\n\n## Links`);
  r.links.forEach((l) => console.log(`- ${l.t || '(no text)'} -> ${l.h.replace(BASE, '').replace(OS, 'os:')}`));
  if (r.buttons.length) console.log('\n## Buttons (use with --click)\n' + r.buttons.map((b) => `- ${b}`).join('\n'));
  await ctx.storageState({ path: STATE });
  await browser.close();
}

async function map(start = '/my-account/', depth = 2) {
  const { browser, page } = await open();
  const seen = new Map(); let frontier = [abs(start)];
  for (let d = 0; d <= depth && frontier.length; d++) {
    const next = [];
    for (const u of frontier) {
      if (seen.has(u) || seen.size >= 150) continue;
      try { await goto(page, u); } catch { seen.set(u, '(failed)'); continue; }
      if (d === 0) await guard(page);
      const r = await extract(page); seen.set(u, r.title);
      r.links.forEach((l) => !seen.has(l.h) && next.push(l.h));
    }
    frontier = [...new Set(next)];
  }
  for (const [u, t] of seen) console.log(`${u.replace(BASE, '') || '/'}\t${t}`);
  await browser.close();
}

async function save(url, kind, labels = []) {
  const { browser, page } = await open();
  await goto(page, url); await guard(page); await clicks(page, labels);
  fs.mkdirSync(OUT, { recursive: true });
  const f = path.join(OUT, `${[slug(page.url()), ...labels.map((l) => l.replace(/[^\w-]+/g, '_'))].join('-')}.${kind === 'shot' ? 'png' : 'html'}`);
  if (kind === 'shot') await page.screenshot({ path: f, fullPage: true });
  else fs.writeFileSync(f, await page.content());
  console.log(f);
  await browser.close();
}

(async () => {
  const [cmd, arg, ...rest] = process.argv.slice(2);
  const di = rest.indexOf('--depth');
  switch (cmd) {
    case 'login': return login();
    case 'status': {
      if (!fs.existsSync(STATE)) return console.log('NOT_LOGGED_IN');
      const { browser, page } = await open(); await goto(page, '/my-account/');
      const ok = await isLoggedIn(page);
      if (ok) { await goto(page, OS + '/dashboard'); await osSSO(page); }
      console.log(ok ? `LOGGED_IN (GO OS: ${page.url().startsWith(OS + '/dashboard') ? 'ok' : 'needs SSO'})` : 'SESSION_EXPIRED'); return browser.close();
    }
    case 'read': return arg ? read(arg, clickArgs(rest)) : die('usage: read <path|url>', 2);
    case 'map': return map(arg && !arg.startsWith('--') ? arg : undefined, di >= 0 ? +rest[di + 1] : (arg === '--depth' ? +rest[0] : 2));
    case 'shot': case 'html': return arg ? save(arg, cmd, clickArgs(rest)) : die(`usage: ${cmd} <path|url>`, 2);
    case 'logout': fs.rmSync(STATE, { force: true }); return console.log('LOGGED_OUT');
    default: die('commands: status | login | read <path|os:/path> [--click T]... | map [path] [--depth N] | shot <path> [--click T]... | html <path> | logout', 2);
  }
})().catch((e) => die('ERROR: ' + e.message));
