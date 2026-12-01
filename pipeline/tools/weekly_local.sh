#!/bin/bash
# Weekly rebuild on Jim's Mac (decision 0011, issue #70).
#
# RTP Play now shows GitHub's data-center machines a bot-check page, so the list
# is rebuilt here instead: fetch RTP, rebuild, check, commit "Weekly rebuild of
# the list (YYYY-MM-DD)" and push. The push starts the GitHub workflow, which
# renders and publishes the page and opens the review issue, as before.
#
# It works in its own copy of the repository, so Jim's project folder is never
# touched:  ~/Library/Application Support/rtp-legendado/repo  (plus a Python
# environment next to it). The Anthropic API key comes from the macOS Keychain
# (service "rtp-legendado-anthropic"), never from a file.
#
#   pipeline/tools/weekly_local.sh            # rebuild now
#   pipeline/tools/weekly_local.sh --if-due   # only if no rebuild since the last Monday 09:00 (launchd)
#
# Output goes to ~/Library/Logs/rtp-legendado.log. On failure it opens (or comments
# on) a "Weekly rebuild FAILED" issue assigned to jamminalley, like the old workflow.

set -uo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

REPO_URL="https://github.com/professorcdp/rtp-legendado.git"
GH_REPO="professorcdp/rtp-legendado"
GH_ACCOUNT="jamminalley"                       # the business account (PROJECT.md)
KEYCHAIN_SERVICE="rtp-legendado-anthropic"
HOME_DIR="$HOME/Library/Application Support/rtp-legendado"
CLONE="$HOME_DIR/repo"
VENV="$HOME_DIR/venv"
LOG="$HOME/Library/Logs/rtp-legendado.log"
BASE_PYTHON="/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
[ -x "$BASE_PYTHON" ] || BASE_PYTHON="/usr/bin/python3"

mkdir -p "$HOME_DIR" "$(dirname "$LOG")"
exec >>"$LOG" 2>&1
say() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

# Only one run at a time
LOCK="$HOME_DIR/lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  say "another rebuild is running (or a stale $LOCK); stopping"
  exit 0
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

fail() {
  say "FAILED: $*"
  local week_ago open body
  week_ago=$(date -u -v-7d +%Y-%m-%d)
  body="The weekly rebuild on Jim's Mac failed: $*

The live site still shows the last good list; nothing was published from this run.
Log: ~/Library/Logs/rtp-legendado.log on Jim's Mac. Last lines:

\`\`\`
$(tail -n 25 "$LOG" | sed 's/sk-ant-[A-Za-z0-9_-]*/[key]/g')
\`\`\`

### What to do
Open the advisor chat for rtp-legendado in VS Code and say: 'Look at the failed weekly rebuild'. It will read the log and draft a fix for the coder."
  if [ "$(gh api user --jq .login 2>/dev/null)" != "$GH_ACCOUNT" ]; then
    say "gh is not logged in as $GH_ACCOUNT; cannot open the FAILED issue"
    osascript -e 'display notification "Weekly rebuild failed; see ~/Library/Logs/rtp-legendado.log" with title "RTP Legendado"' || true
    exit 1
  fi
  open=$(gh issue list --repo "$GH_REPO" --state open --search 'in:title "Weekly rebuild FAILED"' \
           --json number,createdAt --jq "[.[] | select(.createdAt >= \"$week_ago\")][0].number // empty")
  if [ -n "$open" ]; then
    gh issue comment "$open" --repo "$GH_REPO" --body "$body" && say "commented on #$open"
  else
    gh issue create --repo "$GH_REPO" --title "Weekly rebuild FAILED ($(date -u +%Y-%m-%d))" \
      --label bug --label "priority: now" --assignee "$GH_ACCOUNT" --body "$body" && say "opened a FAILED issue"
  fi
  exit 1
}

say "=== weekly rebuild starting ($*)"

# Just after login or wake the network may not be up yet: wait up to 5 minutes
for _ in $(seq 30); do
  curl -sfI --max-time 5 https://github.com >/dev/null && break
  sleep 10
done

# 1. gh must be the business account before anything is pushed or posted
[ "$(gh api user --jq .login 2>/dev/null)" = "$GH_ACCOUNT" ] || {
  say "gh is not logged in as $GH_ACCOUNT"
  osascript -e 'display notification "gh is not logged in as jamminalley" with title "RTP Legendado rebuild"' || true
  exit 1
}

# 2. Our own copy of the repository, reset to the newest main (it only ever holds bot commits)
if [ ! -d "$CLONE/.git" ]; then
  git clone --quiet "$REPO_URL" "$CLONE" || fail "could not clone $REPO_URL"
fi
cd "$CLONE" || fail "missing $CLONE"
git fetch --quiet origin main && git reset --quiet --hard origin/main || fail "could not update from GitHub"

# 3. Is a rebuild due? (launchd calls with --if-due at login, on wake and on Mondays)
if [ "${1:-}" = "--if-due" ]; then
  dow=$(date +%u); hour=$(date +%H)
  back=$((dow - 1)); [ "$dow" = 1 ] && [ "$hour" -lt 9 ] && back=7
  last_monday=$(date -v-"${back}"d +%Y-%m-%d)
  last=$(git log -1 --format=%s --grep='^Weekly rebuild of the list (' origin/main | sed -E 's/.*\(([0-9-]+)\).*/\1/')
  if [[ -n "$last" && ! "$last" < "$last_monday" ]]; then
    say "not due: last rebuild $last, last Monday $last_monday"
    exit 0
  fi
  say "due: last rebuild ${last:-never}, last Monday $last_monday"
fi

# 4. Python environment (created once)
if [ ! -x "$VENV/bin/python" ]; then
  "$BASE_PYTHON" -m venv "$VENV" || fail "could not create the Python environment"
fi
"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r pipeline/requirements.txt \
  || fail "could not install the Python packages"

# 5. API key from the Keychain
ANTHROPIC_API_KEY=$(security find-generic-password -s "$KEYCHAIN_SERVICE" -a "$USER" -w 2>/dev/null) \
  || fail "no API key in the Keychain (service $KEYCHAIN_SERVICE); see README"
export ANTHROPIC_API_KEY RTP_TRANSLATE_MODEL=claude-sonnet-5-5
export RTP_WORKERS=4 RTP_DELAY=0.2             # keep at 4 or below: RTP slows down silently (GOTCHAS.md)

# 6. Rebuild, keeping the Mac awake (-i idle sleep, -s system sleep on power)
cd pipeline
TMP=$(mktemp -d)
cp data/dataset.json "$TMP/previous.json"
say "running the pipeline"
caffeinate -i -s "$VENV/bin/python" run_all.py || fail "the pipeline stopped (see the log above)"

# 7. The same checks the workflow runs; a bad list is never pushed
"$VENV/bin/python" report_changes.py "$TMP/previous.json" --out "$TMP/changes.md" \
  || fail "the new list failed a safety check (see the log above)"

# 8. Commit and push; the push starts the publish workflow
day=$(date -u +%Y-%m-%d)
git add data/dataset.json data/translations.json data/build_info.json data/seen.json \
        data/coverage.json data/classify.json data/pulled.json
if git diff --cached --quiet; then
  say "nothing changed; nothing to push"
  exit 0
fi
git -c user.name="rtp-legendado bot" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit --quiet -m "Weekly rebuild of the list ($day)" || fail "could not commit"
git pull --quiet --rebase -X theirs origin main && git push --quiet origin HEAD:main || fail "could not push to GitHub"
say "pushed: Weekly rebuild of the list ($day); GitHub now publishes and opens the review issue"
