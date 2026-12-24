#!/usr/bin/env bash
# Regenerate picked pictures of one spec, each with its own change request, and wait for the outcome.
#
#   regenerate.sh <dir> <spec> <library>...
#
# <dir>/requests/<library>.txt holds the one-sentence change request of each library. Every file is checked before the
# first dispatch. A library already in <dir>/regenerations.txt is skipped: a second attempt needs the owner's word, and
# then its line taken out of that file. Prints one line per outcome: the pull request with its state and labels
# (regen:improved merged, regen:kept left the old picture), or the failed generate run.
#
# Run it in the background; a regeneration takes about 10 minutes. Dispatching is an external write: only after the
# owner named these pictures.
#
# Exit codes: 0 all settled, 1 a dispatch failed or nothing was dispatched, 2 bad arguments or a missing request,
# 3 not settled within MINUTES (default 60).
set -uo pipefail

[ $# -ge 3 ] || { echo "usage: regenerate.sh <dir> <spec> <library>..." >&2; exit 2; }
dir=$1 spec=$2
shift 2
stagger=${STAGGER:-60} poll=${POLL:-60} minutes=${MINUTES:-60}
ledger=$dir/regenerations.txt

for library in "$@"; do
  # Blanks alone count as missing: the workflow would read them as a plain regeneration without a request.
  grep -q '[^[:space:]]' "$dir/requests/$library.txt" 2>/dev/null \
    || { echo "no request for $library in $dir/requests/" >&2; exit 2; }
done
touch "$ledger" || exit 2

since=$(date -u +%FT%TZ)
waiting=()
failed=0
for library in "$@"; do
  if grep -q " $library\$" "$ledger"; then
    echo "skip $library: dispatched before"
    continue
  fi
  [ ${#waiting[@]} -eq 0 ] || sleep "$stagger"
  if gh workflow run impl-generate.yml --ref main -f specification_id="$spec" -f library="$library" \
    -f change_request="$(cat "$dir/requests/$library.txt")" >/dev/null; then
    echo "$(date -u +%FT%TZ) $library" | tee -a "$ledger"
    waiting+=("$library")
  else
    echo "dispatch failed: $library"
    failed=1
  fi
done
[ ${#waiting[@]} -gt 0 ] || exit 1

deadline=$((SECONDS + minutes * 60))
while :; do
  open=()
  for library in "${waiting[@]}"; do
    outcome=$(gh pr list --state closed --limit 60 --search "created:>=$since $spec" \
      --json number,state,headRefName,labels \
      --jq "[.[] | select(.headRefName == \"implementation/$spec/$library\")] | max_by(.number) | select(.)
        | \"#\(.number) \(.state) [\([.labels[].name] | join(\",\"))]\"" 2>/dev/null)
    [ -n "$outcome" ] || outcome=$(gh run list --workflow=impl-generate.yml --limit 40 --created ">=$since" \
      --json databaseId,conclusion,displayTitle \
      --jq "[.[] | select(.displayTitle == \"Generate: $library for $spec\"
        and (.conclusion == \"failure\" or .conclusion == \"cancelled\"))][0] | select(.)
        | \"generate \(.conclusion) \(.databaseId)\"" 2>/dev/null)
    if [ -n "$outcome" ]; then echo "$(date -u +%H:%M) $library $outcome"; else open+=("$library"); fi
  done
  [ ${#open[@]} -gt 0 ] || { echo "all settled"; exit $failed; }
  [ $SECONDS -lt $deadline ] || { echo "not settled after $minutes minutes: ${open[*]}"; exit 3; }
  waiting=("${open[@]}")
  sleep "$poll"
done
