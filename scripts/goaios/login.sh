#!/usr/bin/env bash
# Log into the GO OS dashboard (goaios.global) via GO ID and save the browser session.
# Reads GOAIOS_EMAIL / GOAIOS_PASSWORD from the environment. Never prints them.
# Saved session goes to $GOAIOS_STATE (default: projects/goaios/.auth/state.json, git-ignored).
set -euo pipefail

: "${GOAIOS_EMAIL:?GOAIOS_EMAIL is not set (add it in the environment settings)}"
: "${GOAIOS_PASSWORD:?GOAIOS_PASSWORD is not set (add it in the environment settings)}"

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
STATE="${GOAIOS_STATE:-$ROOT/projects/goaios/.auth/state.json}"
mkdir -p "$(dirname "$STATE")"
[ -x /opt/pw-browsers/chromium ] && export AGENT_BROWSER_EXECUTABLE_PATH="${AGENT_BROWSER_EXECUTABLE_PATH:-/opt/pw-browsers/chromium}"
command -v agent-browser >/dev/null || npm i -g agent-browser >/dev/null

ab() { agent-browser --session goaios "$@"; }

ab open https://goaios.global/ >/dev/null
ab wait --text "Login with GO ID" >/dev/null
# The landing page plays an intro overlay; retry until the button is clickable.
for i in $(seq 1 15); do
  ab find role button click --name "Login with GO ID" >/dev/null 2>&1 && break
  [ "$i" = 15 ] && { echo "Could not click 'Login with GO ID'" >&2; exit 1; }
  sleep 1
done
ab wait 'input[type="password"]' >/dev/null
ab find role textbox fill "$GOAIOS_EMAIL" --name "Email Address" >/dev/null
ab find role textbox fill "$GOAIOS_PASSWORD" --name "Password" >/dev/null
ab find role button click --name "Log in" >/dev/null

# Wait until the OAuth flow lands back on the dashboard.
for _ in $(seq 1 30); do
  url="$(ab get url)"
  case "$url" in https://goaios.global/*) [ "$url" != "https://goaios.global/" ] && break ;; esac
  sleep 1
done
ab open https://goaios.global/dashboard >/dev/null
ab wait 3000 >/dev/null
url="$(ab get url)"
if [ "$url" = "https://goaios.global/" ] || [[ "$url" == *goai.global* ]]; then
  echo "Login failed: ended at $url (check credentials, 2FA or captcha)" >&2
  exit 1
fi
ab state save "$STATE" >/dev/null
chmod 600 "$STATE"
echo "Logged in. Dashboard: $url"
echo "Session saved to $STATE"
