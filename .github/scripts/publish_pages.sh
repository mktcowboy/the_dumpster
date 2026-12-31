#!/usr/bin/env bash
set -euo pipefail

# Trigger the existing full-site GitHub Pages build and wait for the pushed
# commit (or a newer coalesced commit containing it) to publish.
#
# GITHUB_TOKEN commits do not trigger Pages automatically. This rebuilds the
# existing main-root site without replacing its publishing settings.

PUSHED_SHA="${1:?Usage: publish_pages.sh <pushed_sha>}"

gh api --method POST "repos/$GITHUB_REPOSITORY/pages/builds" --silent

for _attempt in $(seq 1 60); do
  build=$(gh api "repos/$GITHUB_REPOSITORY/pages/builds?per_page=30")
  state=$(printf '%s' "$build" | jq -r --arg sha "$PUSHED_SHA" '[.[] | select(.commit == $sha)][0].status // "pending"')
  if [ "$state" = "built" ]; then
    echo "GitHub Pages built commit $PUSHED_SHA."
    exit 0
  fi
  if [ "$state" = "errored" ]; then
    echo "::error::Pages could not build commit $PUSHED_SHA."
    exit 1
  fi

  # If a newer commit landed concurrently and GitHub coalesced Pages onto it,
  # accept that built commit once PUSHED_SHA is confirmed to be its ancestor.
  latest_sha=$(printf '%s' "$build" | jq -r '.[0].commit // ""')
  latest_state=$(printf '%s' "$build" | jq -r '.[0].status // ""')
  if [ "$latest_state" = "built" ] && [ -n "$latest_sha" ] && [ "$latest_sha" != "$PUSHED_SHA" ]; then
    git fetch --quiet --depth=10 origin "$latest_sha" 2>/dev/null || git fetch --quiet origin "$latest_sha" 2>/dev/null || true
    if git merge-base --is-ancestor "$PUSHED_SHA" "$latest_sha" 2>/dev/null; then
      echo "GitHub Pages built descendant commit $latest_sha (includes $PUSHED_SHA)."
      exit 0
    fi
  fi

  sleep 10
done

echo "::error::Timed out waiting for Pages to publish commit $PUSHED_SHA."
exit 1
