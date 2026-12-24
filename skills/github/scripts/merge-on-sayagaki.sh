#!/usr/bin/env bash
# Squash-merge a DataKnife PR when dkai-sayagaki APPROVE lands on HEAD.
# Agent notify-started turns cannot gh pr merge; this shell is the merge path.
#
# Usage: merge-on-sayagaki.sh <owner/repo> <pr> <head_sha>
# <head_sha> is the full 40-hex oid (`git rev-parse HEAD` or `gh pr view --json headRefOid`).
# A short SHA fails the exact compare and exits 2 even when HEAD is unchanged.
# Exit 0 merged or already merged; 2 CHANGES_REQUESTED / HEAD moved; 3 timeout.
set -euo pipefail
REPO="${1:?owner/repo}"
PR="${2:?pr number}"
WANT="${3:?head sha}"
DEADLINE=$((SECONDS + 900))

while (( SECONDS < DEADLINE )); do
  json=$(gh pr view "$PR" -R "$REPO" --json state,headRefOid,reviews)
  eval "$(printf '%s' "$json" | WANT="$WANT" python3 -c '
import json, os, sys
d = json.load(sys.stdin)
want = os.environ["WANT"]
print("state=" + json.dumps(d.get("state") or ""))
print("head=" + json.dumps(d.get("headRefOid") or ""))
stamps = [r.get("state") for r in d.get("reviews") or []
          if (r.get("author") or {}).get("login") == "dkai-sayagaki"
          and (r.get("commit") or {}).get("oid") == want]
print("stamp=" + json.dumps(stamps[-1] if stamps else "none"))
')"
  if [ "$state" = MERGED ]; then
    echo "already merged $PR"
    exit 0
  fi
  if [ "$head" != "$WANT" ]; then
    echo "head moved: want $WANT have $head" >&2
    exit 2
  fi
  case "$stamp" in
    APPROVED)
      gh pr merge "$PR" -R "$REPO" --squash --delete-branch --match-head-commit "$WANT"
      gh pr view "$PR" -R "$REPO" --json state,mergedAt,mergeCommit
      exit 0
      ;;
    CHANGES_REQUESTED)
      echo "CHANGES_REQUESTED on $WANT" >&2
      exit 2
      ;;
  esac
  sleep 15
done
echo "timeout waiting for dkai-sayagaki on $WANT" >&2
exit 3
