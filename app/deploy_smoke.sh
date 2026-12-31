#!/bin/bash
# The frontend deploy's probes against the CANDIDATE revision (app/cloudbuild.yaml, step "smoke", which resolves
# the candidate before this script and checks after it that the tag still points at the same revision). Each probe
# gates the promotion: a failure exits non-zero, and the revision serving now keeps serving.
#
# They live in this file because Cloud Build refuses a step argument longer than 10,000 characters;
# tests/unit/test_cloudbuild_configs.py holds every config's arguments under that limit.
#
# Usage, from the repository root (Cloud Build's /workspace):
#   ORIGIN_SECRET=<secret or empty> bash app/deploy_smoke.sh <candidate URL>
# The secret comes through the environment, never as an argument, and is never echoed; the script runs without
# `set -x`. The probes write gate.out, head.out and body.out into the working directory.
set -eu
URL="$1"
# Retry EVERY probe: this service runs at min-instances 0, so the
# candidate is ALWAYS cold, and the crawler probes additionally wait on
# the first upstream call to api.anyplot.ai.
RETRY="--retry 5 --retry-delay 5 --retry-all-errors"
# The candidate is probed on its `run.app` tag URL, which by definition
# never passes the Cloudflare edge — so once ORIGIN_GATE=on is set on the
# service (app/origin-gate.conf.template) every probe but /_health needs
# the header the edge would have stamped. An empty secret => the probes run
# bare, which is correct while the gate is off and is caught by the
# /_health verdict below once it is on.
HDR=()
if [ -n "${ORIGIN_SECRET:-}" ]; then HDR=(-H "X-Origin-Secret: $ORIGIN_SECRET"); fi
HUMAN="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
GOOGLEBOT="Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
# Ask the gate what it makes of this build BEFORE any content probe, so
# a wired-up-wrong secret is reported as itself rather than as a
# mystifying 403 on the home page. /_health is the gate's one exempt
# path, so it answers whatever the gate is doing, and it reports the
# verdict for the request it was asked with — never the value.
# `off`/`off-seen` are ACCEPTED, not failures: they are the gate before
# it is armed and after a rollback, and a build that refused to run then
# would break the deploy pipeline exactly when it is needed most. An
# ABSENT header is a failure of its own: it means the templated maps
# never rendered, which is the one way this mechanism can fail quietly.
#
# Fetched to a file rather than piped: `set -eu` carries no `pipefail`, so a
# curl that never reached the candidate at all would leave `$gate` empty
# and be reported below as a config that failed to render — a wrong
# answer, on the log someone reads while a deploy is blocked.
curl -fsS $RETRY "${HDR[@]}" -o /dev/null -D gate.out "$URL/_health" \
  || { echo "the candidate never answered /_health"; exit 1; }
gate=$(tr -d '\r' < gate.out | sed -n 's/^[Xx]-[Oo]rigin-[Gg]ate: //p')
case "$gate" in
  ok|off|off-seen) echo "origin gate: $gate" ;;
  missing) echo "the candidate's gate is armed and this build sent no secret — every probe below would be a 403"; exit 1 ;;
  mismatch) echo "the candidate's gate is armed and this build's secret is not the one it was given"; exit 1 ;;
  *) echo "/_health carries no X-Origin-Gate header ('$gate') — the templated origin-gate maps did not render"; exit 1 ;;
esac
# `expect <ua> <path> <needle> <what-it-means>`: fetch to a file rather
# than piping into `grep -q`. `grep -q` exits at the first match and
# SIGPIPEs curl, so the pipe form only ever passes because `set -eu`
# carries no `pipefail` — a later hardening pass that adds it would red
# every deploy. Writing the body out also lets each failure say which
# probe failed and what was expected, which is the whole value of a log
# someone reads while a deploy is blocked.
expect() {
  curl -fsS $RETRY "${HDR[@]}" -A "$1" -o body.out "$URL$2" \
    || { echo "candidate did not serve $2 to UA '$1'"; exit 1; }
  grep -qF "$3" body.out || { echo "$4 ($2 is missing: $3)"; exit 1; }
  echo "OK: $2"
}
# Humans get the SPA shell.
expect "$HUMAN" "/" '<div id="root">' "a browser did not get the SPA shell"
# …and every <script> tag in that shell carries the CSP nonce from its
# own response header. The two halves are one `$request_id` read twice
# — `add_header` in security-headers.conf, `sub_filter` in nginx.conf —
# and losing the stamp is the silent failure this probe exists for: a
# precompressed shell served by `gzip_static`, a location the filter
# never reaches, a renamed variable. The page keeps its `<div id="root">`
# and looks perfectly healthy to every probe above while the browser
# blocks every inline script on it, because a nonce in the policy makes
# 'unsafe-inline' inert. Cheap to check here, four weeks of nobody
# noticing if it is not.
#
# `--compressed` is the load-bearing flag, not a courtesy. Plain curl
# sends no Accept-Encoding, so `gzip_static` never reaches for the
# `.gz` — and the single most likely way to lose the stamp is exactly a
# precompressed shell coming back, which this probe would then pass
# while every browser got the untouched file. Reproduced against a local
# nginx with an index.html.gz planted in the docroot: plain curl saw 7
# stamped tags, `curl --compressed` saw 0.
curl -fsS $RETRY "${HDR[@]}" --compressed -A "$HUMAN" -D head.out -o body.out "$URL/" \
  || { echo "candidate did not serve the shell for the nonce probe"; exit 1; }
# Exactly 32 hex digits, which is what nginx's $request_id always is.
# `[0-9a-f]*` would have accepted a bare `nonce-` — and `test -n` calls
# that non-empty — so a policy with an empty nonce and `nonce=""` on
# every tag would have matched itself all the way through this probe
# while the browser blocked the lot.
NONCE=$(grep -i '^content-security-policy:' head.out | grep -oE 'nonce-[0-9a-f]{32}' | head -1)
test -n "$NONCE" || { echo "the shell's Content-Security-Policy carries no 32-hex-digit nonce"; exit 1; }
# Every tag against THAT nonce, not "has some nonce": a stale or
# mismatched value is refused by the browser exactly like a missing one,
# and counting attributes rather than comparing them would wave it
# through.
TAGS=$(grep -o '<script[^>]*>' body.out | wc -l)
MATCHING=$(grep -o "<script nonce=\"${NONCE#nonce-}\"" body.out | wc -l)
test "$TAGS" -gt 0 || { echo "the shell served no <script> tag at all"; exit 1; }
test "$MATCHING" = "$TAGS" \
  || { echo "$MATCHING of $TAGS <script> tag(s) carry the header's $NONCE — the rest would be blocked"; exit 1; }
echo "OK: all $TAGS script tags of the shell carry the header's nonce"
# Crawlers get the prerendered page through @seo_proxy. The canonical
# link is the marker: the SPA shell carries none at all, and its value
# names the route, so one grep proves both "the bot hop ran" and "the
# right page came back". Probing a deep route as well as the home page
# covers `proxy_pass .../seo-proxy$request_uri` — a home-only check
# would pass with the request URI dropped.
expect "$GOOGLEBOT" "/" '<link rel="canonical" href="https://anyplot.ai/" />' \
  "a crawler did not get the prerendered home page"
expect "$GOOGLEBOT" "/scatter-basic" '<link rel="canonical" href="https://anyplot.ai/scatter-basic" />' \
  "a crawler did not get the prerendered page for this route"
# Cloudflare's verdict: a bot the edge verified in a category the site
# prerenders (`$prerender_category` in nginx.conf) gets the page whatever
# its user agent says, and one of any other category keeps the app. Both are
# probed with a browser's user agent. The script can set the header because
# the candidate is asked on its run.app URL, where the gate's secret stands
# for the edge; behind the edge a client's own copy is replaced by
# Cloudflare's.
BARE_HDR=("${HDR[@]}")
HDR=("${BARE_HDR[@]}" -H "X-Verified-Bot-Category: Search Engine Crawler")
expect "$HUMAN" "/scatter-basic" '<link rel="canonical" href="https://anyplot.ai/scatter-basic" />' \
  "a verified crawler without a token did not get the prerendered page"
HDR=("${BARE_HDR[@]}" -H "X-Verified-Bot-Category: Monitoring & Analytics")
expect "$HUMAN" "/scatter-basic" '<div id="root">' \
  "a verified bot of a category that is not prerendered did not get the app"
HDR=("${BARE_HDR[@]}")
# The machine files must come from the `location =` bypasses, not the
# proxy — and llms.txt carries UTF-8 punctuation that needs the charset.
# Sitemap line: only the site's robots.txt has it (the API's shares the rest).
expect "$GOOGLEBOT" "/robots.txt" 'Sitemap: https://anyplot.ai/sitemap.xml' \
  "robots.txt did not come from the location = bypass"
expect "$GOOGLEBOT" "/llms.txt" '# anyplot' \
  "llms.txt did not come from the location = bypass"
ct=$(curl -fsS $RETRY "${HDR[@]}" -A "$GOOGLEBOT" -o /dev/null -w '%{content_type}' "$URL/llms.txt")
case "$ct" in
  *charset=utf-8*) ;;
  *) echo "llms.txt served as '$ct' (expected a utf-8 charset)"; exit 1 ;;
esac
