#!/usr/bin/env bash
# Regenerate picked pictures of one spec, each with its own change request, and wait for the final outcome.
#
#   regenerate.sh <dir> <spec> <library>...
#
# <dir>/requests/<library>.txt holds the one-sentence change request of each library. Every file is checked before the
# first dispatch. A library already in <dir>/regenerations.txt is not dispatched again, only waited for, so a run that
# was cut off goes on with the same command. A second attempt at a refused picture takes a new directory with a better
# request; a third one needs the owner's word.
#
# Final means that the newest generate run of the pair is through. The pipeline starts two kinds of runs by itself: a
# retry after a failed run, and one follow-up after a merge whose review still names a defect (REGEN_REPAIR_ROUND).
# Prints one line per library: its pull requests in order, each with its state and labels (regen:improved merged,
# regen:kept left the old picture), or the failed generate run.
#
# Run it in the background; a regeneration takes about 10 minutes, with a follow-up about 20. Dispatching is an
# external write: only after the owner named these pictures.
#
# Exit codes: 0 all settled, 1 a dispatch failed, 2 bad arguments or a missing request, 3 not settled within MINUTES
# (default 90).
set -uo pipefail

[ $# -ge 3 ] || { echo "usage: regenerate.sh <dir> <spec> <library>..." >&2; exit 2; }
dir=$1 spec=$2
shift 2
stagger=${STAGGER:-60} poll=${POLL:-60} minutes=${MINUTES:-90}
ledger=$dir/regenerations.txt

for library in "$@"; do
  # Blanks alone count as missing: the workflow would read them as a plain regeneration without a request.
  grep -q '[^[:space:]]' "$dir/requests/$library.txt" 2>/dev/null \
    || { echo "no request for $library in $dir/requests/" >&2; exit 2; }
done
touch "$ledger" || exit 2

waiting=()
dispatched=0
failed=0
for library in "$@"; do
  if grep -q " $library\$" "$ledger"; then
    echo "skip $library: dispatched before, waiting for its outcome"
    waiting+=("$library")
    continue
  fi
  [ $dispatched -eq 0 ] || sleep "$stagger"
  # A minute early, so that a clock running ahead of GitHub's doesn't hide the run it starts.
  at=$(date -u -d '1 minute ago' +%FT%TZ)
  if gh workflow run impl-generate.yml --ref main -f specification_id="$spec" -f library="$library" \
    -f change_request="$(cat "$dir/requests/$library.txt")" >/dev/null; then
    echo "$at $library" | tee -a "$ledger"
    waiting+=("$library")
    dispatched=1
  else
    echo "dispatch failed: $library"
    failed=1
  fi
done
[ ${#waiting[@]} -gt 0 ] || exit 1

# One library's outcome, or nothing while something of it is still under way.
OUTCOME='
  . as [$merges, $runs, $pulls]
  | ($runs | map(select(.displayTitle == "Generate: \($library) for \($spec)" and .createdAt >= $since))
    | max_by(.createdAt)) as $run
  | ($pulls | map(select(.headRefName == "implementation/\($spec)/\($library)" and .createdAt >= $since))
    | sort_by(.number)) as $mine
  | $mine[-1] as $pull
  | ($merges | map(select(.displayTitle == "Merge: PR #\($pull.number)"))) as $merge
  | ($mine | map("#\(.number) \(.state) [\([.labels[].name] | join(","))]") | join(", then ")) as $story
  | if $run == null or $run.status != "completed" then empty
    elif $pull == null or $run.createdAt > $pull.createdAt or ($pull.state == "CLOSED"
        and ([$pull.labels[].name] | index("regen:kept") | not)) then
      if $run.conclusion == "success" then empty
      else "\($story)\(if $story == "" then "" else ", then " end)generate \($run.conclusion) \($run.databaseId)" end
    elif $pull.state == "MERGED" then
      # The merge run promotes the pictures and starts the follow-up; before its end neither is known.
      if ($merge | length) == 0 or any($merge[]; .status != "completed") then empty
      elif any($merge[]; .conclusion == "success") then $story
      else "\($story), but its merge run failed: the live pictures may be the old ones" end
    elif $pull.state == "CLOSED" then $story
    else empty end'

errors=$(mktemp)
trap 'rm -f "$errors"' EXIT
since=$(for library in "${waiting[@]}"; do grep " $library\$" "$ledger" | tail -1; done | sort | head -1 | cut -d' ' -f1)
deadline=$((SECONDS + minutes * 60))
problem=""
while :; do
  # The merges come first: a follow-up is dispatched before its merge run ends, so the later list has it. The limits
  # hold several days of the whole catalogue: a list cut short would leave an old dispatch waiting for good.
  if merges=$(gh run list --workflow=impl-merge.yml --limit 1000 --created ">=$since" \
      --json status,conclusion,displayTitle 2>"$errors") \
    && runs=$(gh run list --workflow=impl-generate.yml --limit 1000 --created ">=$since" \
      --json databaseId,status,conclusion,displayTitle,createdAt 2>"$errors") \
    && pulls=$(gh pr list --state all --limit 100 --search "created:>=$since $spec" \
      --json number,state,headRefName,labels,createdAt 2>"$errors"); then
    problem=""
    open=()
    for library in "${waiting[@]}"; do
      # Through stdin: one argument holds 128 KB at most, and a day's list can be longer.
      outcome=$(jq -rs --arg library "$library" --arg spec "$spec" \
        --arg since "$(grep " $library\$" "$ledger" | tail -1 | cut -d' ' -f1)" \
        "$OUTCOME" <<< "$merges $runs $pulls")
      if [ -n "$outcome" ]; then echo "$(date -u +%H:%M) $library $outcome"; else open+=("$library"); fi
    done
    [ ${#open[@]} -gt 0 ] || { echo "all settled"; exit $failed; }
    waiting=("${open[@]}")
  elif [ "$problem" != "$(tail -1 "$errors")" ]; then
    problem=$(tail -1 "$errors")
    echo "$(date -u +%H:%M) gh can't be read, trying again: $problem"
  fi
  if [ $SECONDS -ge $deadline ]; then
    echo "not settled after $minutes minutes: ${waiting[*]}${problem:+ (gh: $problem)}"
    exit 3
  fi
  sleep "$poll"
done
