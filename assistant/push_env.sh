#!/bin/sh
# Copies secrets from assistant/.env into the two Vercel projects. Values are piped, never printed.
cd "$(dirname "$0")" || exit 1
TEAM=orkhannuriyevwork-9418s-projects
get() { sed -n "s/^$1=//p" .env | head -1; }
put() { # name value
  [ -n "$2" ] || { echo "$1 is empty in .env, skipped"; return; }
  npx vercel env rm "$1" production --yes --scope "$TEAM" >/dev/null 2>&1
  printf %s "$2" | npx vercel env add "$1" production --sensitive --scope "$TEAM" >/dev/null 2>&1 && echo "set $1" || echo "FAILED $1"
}
npx vercel whoami >/dev/null 2>&1 || npx vercel login || exit 1
npx vercel link --yes --project hackprop-assistant --scope "$TEAM" >/dev/null 2>&1 || { echo "link failed"; exit 1; }
echo "hackprop-assistant:"; for k in ANTHROPIC_API_KEY OPENAI_API_KEY DATABASE_URL; do put "$k" "$(get $k)"; done
DB=$(get DATABASE_URL)
cd ../simulator && npx vercel link --yes --project hackprop-simulator --scope "$TEAM" >/dev/null 2>&1 || { echo "link failed"; exit 1; }
echo "hackprop-simulator:"; put DATABASE_URL "$DB"
echo "Done. You can go back to Claude."
