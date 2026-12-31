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
# launchd starts it every hour (issue #75), so a failed or cut-off run is retried within
# the hour. With --if-due, a start that finds this week's rebuild already in (read from our
# own copy of the repository, no fetch) logs one "not due" line and exits at once: no lock,
# no caffeinate, no network, no notification.
#
# Output goes to ~/Library/Logs/rtp-legendado.log. On failure it opens (or comments
# on) a "Weekly rebuild FAILED" issue assigned to jamminalley, like the old workflow;
# if GitHub can't be reached it shows a notification on the Mac instead.
# If RTP's bot check stopped the run (usually the VPN), a "turn off the VPN" notification
# shows on every such run. Only the first failure of a week is reported on GitHub; later
# failed retries that week are written to the log only.
#
# The rules for starting (is a rebuild due? is another run going?) are in weekly_gate.py.
# The lock records the process id of the run that holds it; a lock whose process is
# gone is taken over, so a killed run never blocks the next one.
#
# Each run starts like a fresh GitHub checkout (issue #73): every uncommitted file is
# cleared except the HTTP cache, whose entries expire after 24 hours as before.
# Otherwise steps 1-4 resume from last week's working files and check almost nothing.
#
# The Mac is kept awake for the whole run (caffeinate -dims). That can't stop the
# sleep forced by closing the lid on battery: the run then pauses until the Mac
# wakes, and waits up to an hour for the network before the API steps and the push.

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
REPORT_STATE="$HOME_DIR/failure-reported"      # the week (its Monday) a failure was last reported on GitHub
BASE_PYTHON="/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
[ -x "$BASE_PYTHON" ] || BASE_PYTHON="/usr/bin/python3"

mkdir -p "$HOME_DIR" "$(dirname "$LOG")"
exec >>"$LOG" 2>&1
say() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

notify() { osascript -e "display notification \"$1\" with title \"RTP Legendado\"" || true; }

# The rules for starting live in weekly_gate.py. Take a private copy first, so the
# later "git reset --hard" cannot change it mid-run: next to this script (run by
# hand from a checkout), else in our own copy of the repository (run by launchd).
GATE_SRC="$(cd "$(dirname "$0")" 2>/dev/null && pwd)/weekly_gate.py"
[ -f "$GATE_SRC" ] || GATE_SRC="$CLONE/pipeline/tools/weekly_gate.py"
GATE=$(mktemp "${TMPDIR:-/tmp}/rtp-legendado-gate.XXXXXX") || GATE=""
if [ -z "$GATE" ] || [ ! -f "$GATE_SRC" ] || ! cp "$GATE_SRC" "$GATE"; then
  say "cannot find or copy weekly_gate.py (looked for $GATE_SRC); not starting"
  notify "RTP list rebuild failed, see log"
  [ -n "$GATE" ] && rm -f "$GATE"
  exit 1
fi

# Early, quiet answer (issue #75): launchd starts this every hour. If this week's rebuild is
# already in, as far as our own copy of the repository knows (no fetch, no network), log one
# line and stop: no lock, no caffeinate, no notification. Any other answer carries on below.
if [ "${1:-}" = "--if-due" ] && [ -d "$CLONE/.git" ]; then
  early_last=$(git -C "$CLONE" log -1 --format=%s --grep='^Weekly rebuild of the list (' origin/main 2>/dev/null | sed -E 's/.*\(([0-9-]+)\).*/\1/')
  early_line=$("$BASE_PYTHON" "$GATE" due --last "$early_last")
  early_rc=$?
  case "$early_rc" in
    4)
      say "$early_line"
      rm -f "$GATE"
      exit 0
      ;;
    *) ;;
  esac
fi

# Only one run at a time. The lock records this run's process id; a lock whose
# process is gone is taken over.
LOCK="$HOME_DIR/lock"
lock_answer=$("$BASE_PYTHON" "$GATE" lock --dir "$LOCK" --pid $$)
lock_rc=$?
case "$lock_rc" in
  0)
    [ "$lock_answer" = "took-over-stale" ] && say "removed a stale lock left by an earlier run"
    trap '"$BASE_PYTHON" "$GATE" release --dir "$LOCK" --pid $$; rm -f "$GATE"' EXIT
    ;;
  3)
    say "another rebuild is running; stopping"
    rm -f "$GATE"
    exit 0
    ;;
  *)
    say "the lock check failed (exit $lock_rc); not starting"
    notify "RTP list rebuild failed, see log"
    rm -f "$GATE"
    exit 1
    ;;
esac

# Keep the Mac awake until this script exits: display, idle, disk and (on power) system sleep
caffeinate -dims -w $$ &

net_ok() { curl -sfI --max-time 10 https://api.github.com >/dev/null; }
# wait_net SECONDS: wait for GitHub to answer; false if it never does
wait_net() {
  local until=$(( $(date +%s) + $1 ))
  net_ok && return 0
  say "no network; waiting up to $(( $1 / 60 )) minutes"
  while [ "$(date +%s)" -lt "$until" ]; do
    sleep 30
    net_ok && { say "network is back"; return 0; }
  done
  return 1
}
fail() {
  say "FAILED: $*"
  "$BASE_PYTHON" "$GATE" report-check --state "$REPORT_STATE"
  if [ $? -eq 6 ]; then
    say "already reported this week; not reporting again"
    exit 1
  fi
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
  if ! wait_net 600; then
    say "no network: cannot reach GitHub to open the FAILED issue"
    notify "RTP list rebuild failed, see log"
    exit 1
  fi
  if [ "$(gh api user --jq .login 2>/dev/null)" != "$GH_ACCOUNT" ]; then
    say "gh is not logged in as $GH_ACCOUNT; cannot open the FAILED issue"
    notify "RTP list rebuild failed, see log"
    exit 1
  fi
  open=$(gh issue list --repo "$GH_REPO" --state open --search 'in:title "Weekly rebuild FAILED"' \
           --json number,createdAt --jq "[.[] | select(.createdAt >= \"$week_ago\")][0].number // empty")
  if [ -n "$open" ]; then
    gh issue comment "$open" --repo "$GH_REPO" --body "$body" && say "commented on #$open" \
      && "$BASE_PYTHON" "$GATE" report-done --state "$REPORT_STATE"
  else
    gh issue create --repo "$GH_REPO" --title "Weekly rebuild FAILED ($(date -u +%Y-%m-%d))" \
      --label bug --label "priority: now" --assignee "$GH_ACCOUNT" --body "$body" && say "opened a FAILED issue" \
      && "$BASE_PYTHON" "$GATE" report-done --state "$REPORT_STATE"
  fi
  exit 1
}

say "=== weekly rebuild starting ($*)"

# Just after login or wake the network may not be up yet
wait_net 3600 || { say "no network: GitHub unreachable for an hour; not starting"; notify "RTP list rebuild failed, see log"; exit 1; }

# 1. gh must be the business account before anything is pushed or posted
[ "$(gh api user --jq .login 2>/dev/null)" = "$GH_ACCOUNT" ] || {
  say "gh is not logged in as $GH_ACCOUNT"
  notify "RTP list rebuild failed, see log"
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
  last=$(git log -1 --format=%s --grep='^Weekly rebuild of the list (' origin/main | sed -E 's/.*\(([0-9-]+)\).*/\1/')
  due_line=$("$BASE_PYTHON" "$GATE" due --last "$last")
  due_rc=$?
  case "$due_rc" in
    0) say "$due_line" ;;
    4) say "$due_line"; exit 0 ;;
    *) fail "could not work out whether a rebuild is due" ;;
  esac
fi

# 4. Start like a fresh checkout: clear every uncommitted file (subtitles, rights,
#    synopses, catalogue, drafts...) except the HTTP cache, then drop cache entries
#    past their 24-hour life (issue #73)
git clean -fdxq -e pipeline/data/cache || fail "could not clear last run's working files"
find pipeline/data/cache -type f -mtime +1 -delete 2>/dev/null
say "cleared last run's working files; $(find pipeline/data/cache -type f 2>/dev/null | wc -l | tr -d ' ') cached pages kept"

# 5. Python environment (created once)
if [ ! -x "$VENV/bin/python" ]; then
  "$BASE_PYTHON" -m venv "$VENV" || fail "could not create the Python environment"
fi
"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r pipeline/requirements.txt \
  || fail "could not install the Python packages"

# 6. API key from the Keychain
ANTHROPIC_API_KEY=$(security find-generic-password -s "$KEYCHAIN_SERVICE" -a "$USER" -w 2>/dev/null) \
  || fail "no API key in the Keychain (service $KEYCHAIN_SERVICE); see README"
export ANTHROPIC_API_KEY RTP_TRANSLATE_MODEL=claude-sonnet-5-5
export RTP_WORKERS=4 RTP_DELAY=0.2             # keep at 4 or below: RTP slows down silently (GOTCHAS.md)
export RTP_NET_WAIT=3600                        # run_all waits up to an hour for the network before API steps

# 7. Rebuild
cd pipeline
TMP=$(mktemp -d)
cp data/dataset.json "$TMP/previous.json"
say "running the pipeline"
"$VENV/bin/python" run_all.py 2>&1 | tee "$TMP/pipeline.out"
if [ "${PIPESTATUS[0]}" -ne 0 ]; then
  vpn_text=$("$BASE_PYTHON" "$GATE" failure --output "$TMP/pipeline.out")
  if [ $? -eq 5 ]; then
    notify "$vpn_text"
    fail "RTP showed its bot check; is the VPN on? (see the log above)"
  fi
  fail "the pipeline stopped (see the log above)"
fi

# 8. The same checks the workflow runs; a bad list is never pushed
"$VENV/bin/python" report_changes.py "$TMP/previous.json" --out "$TMP/changes.md" \
  || fail "the new list failed a safety check (see the log above)"

# 9. Commit and push; the push starts the publish workflow
day=$(date -u +%Y-%m-%d)
git add data/dataset.json data/translations.json data/build_info.json data/seen.json \
        data/coverage.json data/classify.json data/pulled.json
if git diff --cached --quiet; then
  say "nothing changed; nothing to push"
  exit 0
fi
git -c user.name="rtp-legendado bot" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit --quiet -m "Weekly rebuild of the list ($day)" || fail "could not commit"
pushed=""
for _ in 1 2 3; do
  wait_net 3600 || break
  git pull --quiet --rebase -X theirs origin main && git push --quiet origin HEAD:main && { pushed=1; break; }
  sleep 60
done
[ -n "$pushed" ] || { net_ok && fail "could not push to GitHub"; fail "no network: could not push to GitHub"; }
say "pushed: Weekly rebuild of the list ($day); GitHub now publishes and opens the review issue"
