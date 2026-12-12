#!/usr/bin/env bash
# sensei SessionStart hook.
# Prints a compact sensei context; Claude Code adds this stdout to the session context.
# Keep the output small: it is paid for in every session.

set -u

SENSEI_HOME="${SENSEI_HOME:-$HOME/.claude/sensei}"
PROFILE="$SENSEI_HOME/profile.md"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$PWD}"
AUDIT="$PROJECT_DIR/.sensei/audit.md"
TASTE="$PROJECT_DIR/.sensei/taste.md"
MAX_CHARS=2200

# Print the body of a "## <name>" section, up to the next "## " heading.
section() {
  awk -v want="## $2" '
    $0 == want { on = 1; next }
    /^## /     { on = 0 }
    on && NF   { print }
  ' "$1"
}

# The project's quality bar applies whatever the coach mode is.
taste() {
  if [ -f "$TASTE" ]; then
    echo
    echo "Project quality bar (.sensei/taste.md). Apply to user-facing work:"
    section "$TASTE" "Principles" | head -n 8
  fi
}

if [ ! -f "$PROFILE" ]; then
  {
    echo "[sensei] No developer profile yet. If the user starts real work, mention once, in one line, that /sensei:onboard sets up their profile (or /sensei:help for an overview). Do not repeat it this session."
    taste
  } | head -c "$MAX_CHARS"
  exit 0
fi

mode=$(awk '/^coach_mode:/ { sub(/^coach_mode:[ \t]*/, ""); print; exit }' "$PROFILE" | tr -d '\r')
case "$mode" in
  off|light|deep) ;;
  *) mode=light ;;
esac

if [ "$mode" = off ]; then
  {
    echo "[sensei] Coach mode: off. Do not write leverage notes unless the user asks."
    taste
  } | head -c "$MAX_CHARS"
  exit 0
fi

if [ "$mode" = deep ]; then budget="up to 3 notes"; else budget="at most 1 note"; fi

# Rules first, so truncation only ever cuts profile detail.
{
  echo "[sensei] Coach mode: $mode. Treat the developer as a senior peer; never explain basics. After a task is done, $budget per session, only on clear signals (repeated manual work, unverified change, rediscovered repo facts, oversized task, manual check a hook could enforce, ad-hoc AI feature, user-facing work that shows data structure instead of the user's job, first output accepted without a polish pass). Load the sensei:coach skill before writing a note. Silence is the default."
  taste
  echo
  echo "Developer profile ($PROFILE):"
  section "$PROFILE" "Summary"
  section "$PROFILE" "Levels"

  if [ -f "$AUDIT" ]; then
    echo
    echo "Open audit priorities for this repo (.sensei/audit.md):"
    section "$AUDIT" "Top priorities" | head -n 3
  fi
} | head -c "$MAX_CHARS"
