#!/usr/bin/env bash
# Smoke-test a deployment (Phase 09 DoD 1): healthz, readyz, meta, evaluate, ask in Tamil and English,
# a static page in each language, and the security headers.
#   deploy/scripts/smoke.sh https://<name>.duckdns.org      # or: make smoke URL=https://...
#   SMOKE_RATE_LIMIT=1 deploy/scripts/smoke.sh <url>        # also: the 11th question in a minute is 429
# The two questions spend about 4 free-tier LLM requests (the rate-limit check up to 11 more). They are
# generic and invented: no personal data.
set -uo pipefail

URL="${1:?usage: smoke.sh <base-url>}"
URL="${URL%/}"
API="$URL/api"
fails=0
pass() { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }
check() { # name, command producing output, grep -E pattern
  local name="$1" out
  out="$(eval "$2" 2>/dev/null)"
  if grep -qE "$3" <<<"$out"; then pass "$name"; else fail "$name: $(head -c 200 <<<"$out")"; fi
}
post() { curl -sS --max-time 60 -X POST -H 'Content-Type: application/json' -d "$2" "$API$1"; }

echo "smoke: $URL"
check "GET /api/healthz is 200" "curl -sS -o /dev/null -w '%{http_code}' '$API/healthz'" '^200$'
check "GET /api/readyz is ready" "curl -sS '$API/readyz'" '"status":"ready"'
check "GET /api/v1/meta names the corpus" "curl -sS '$API/v1/meta'" '"corpus_version":"[0-9a-f]+'
check "POST /api/v1/eligibility/evaluate gives results" \
  "post /v1/eligibility/evaluate '{\"facts\":{\"age_years\":67,\"gender\":\"female\"},\"lang\":\"en\"}'" \
  '"results":\[\{'
check "POST /api/v1/ask (en) answers or abstains with a reason" \
  "post /v1/ask '{\"question\":\"How much is the old age pension each month?\",\"lang\":\"en\"}'" \
  '"mode":"(answer|abstain|clarify)"'
check "POST /api/v1/ask (ta) answers or abstains with a reason" \
  "post /v1/ask '{\"question\":\"முதியோர் ஓய்வூதியம் மாதம் எவ்வளவு?\",\"lang\":\"ta\"}'" \
  '"mode":"(answer|abstain|clarify)"'
check "GET /ta/ is the Tamil page" "curl -sS '$URL/ta/'" '<html[^>]*lang="ta"'
check "GET /en/ is the English page" "curl -sS '$URL/en/'" '<html[^>]*lang="en"'

headers="$(curl -sS -I "$URL/en/" | tr -d '\r')"
for h in 'content-security-policy: default-src' 'x-content-type-options: nosniff' \
  'referrer-policy: strict-origin-when-cross-origin' 'permissions-policy:' 'cross-origin-opener-policy: same-origin'; do
  if grep -qi "^$h" <<<"$headers"; then pass "header $h"; else fail "header $h missing"; fi
done
if [[ "$URL" == https://* ]]; then
  if grep -qi '^strict-transport-security: max-age=' <<<"$headers"; then pass "header HSTS"; else fail "header HSTS missing"; fi
fi
if grep -qi '^server:' <<<"$headers"; then fail "a Server header is sent"; else pass "no Server header"; fi

if [ "${SMOKE_RATE_LIMIT:-0}" = 1 ]; then
  code=""
  for _ in $(seq 1 11); do
    code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 60 -X POST -H 'Content-Type: application/json' \
      -d '{"question":"vanakkam","lang":"ta"}' "$API/v1/ask")"
    [ "$code" = 429 ] && break
  done
  if [ "$code" = 429 ]; then pass "per-IP ask limit answers 429"; else fail "no 429 within 11 questions (last $code)"; fi
fi

if [ "$fails" -eq 0 ]; then echo "smoke: all green"; else echo "smoke: $fails failed"; fi
[ "$fails" -eq 0 ]
