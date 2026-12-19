#!/bin/sh
# ./make_submission.sh T07 "Team name"  ->  ../submission/T07.txt and T07.zip, refused if anything secret is inside
cd "$(dirname "$0")" || exit 1
CODE=$1; NAME=$2; OUT="$(cd ../submission && pwd)"
echo "$CODE" | grep -Eq '^T[0-9]{2,}$' && [ -n "$NAME" ] || { echo 'Usage: ./make_submission.sh T07 "Team name"'; exit 1; }
rm -f "$OUT/$CODE.zip"
zip -qr "$OUT/$CODE.zip" app.py DEMO.md hp prompts kb db public brand/simka.py tests bench/retrieval.py bench/judge.py bench/mock_exam.py bench/make_retrieval_set.py bench/queries.json README.md requirements.txt requirements-dev.txt vercel.json .python-version .vercelignore .env.example run_local.sh push_env.sh -x '*__pycache__*' '*.DS_Store' '*.pyc' || exit 1
TMP=$(mktemp -d); unzip -q "$OUT/$CODE.zip" -d "$TMP"
BAD=0
for k in ANTHROPIC_API_KEY OPENAI_API_KEY DATABASE_URL; do v=$(sed -n "s/^$k=//p" .env | head -1); [ -n "$v" ] && grep -rqF -- "$v" "$TMP" && { echo "SECRET FOUND: $k"; BAD=1; }; done
grep -rEq 'sk-[A-Za-z0-9_-]{20,}|postgresql://[^ ]*:[^ @]{12,}@' "$TMP" && { echo "SECRET-LIKE TEXT FOUND"; BAD=1; }
[ -e "$TMP/.env" ] && { echo ".env FOUND"; BAD=1; }
rm -rf "$TMP"
[ $BAD = 0 ] || { rm -f "$OUT/$CODE.zip"; exit 1; }
printf 'team=%s\nname=%s\nurl=https://hackprop-assistant.vercel.app/chat\nbuild=%s.zip\n' "$CODE" "$NAME" "$CODE" > "$OUT/$CODE.txt"
cat "$OUT/$CODE.txt"; echo "OK: $OUT/$CODE.zip"
