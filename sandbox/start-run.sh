#!/bin/sh
# Starts one run in this sandbox from its token alone: fetches the run's
# setup script from the studio with the token and runs it, which writes the
# run's AGENTS.md, skills, studio connection and prompt into
# ./open-studio-run-<id>/ and starts the harness there. What it does goes to
# the run's log in the studio as it happens (bin/studio-log). If the harness
# stops before its assistant finished the run, how it ended and its last line of
# output become the run's status, so the owner sees it on the run's page.
#   OPEN_STUDIO_TOKEN   the run token, from its kit: the one thing each run needs
#   OPEN_STUDIO_URL     the studio's API address (https://api.yourdomain.com):
#                       set once for every run, e.g. on the sandbox app
#   OPEN_STUDIO_HARNESS optional: pi (the default) or claude_code
# The harness's own model key must be set too (e.g. OPENROUTER_API_KEY).
set -eu
: "${OPEN_STUDIO_TOKEN:?set OPEN_STUDIO_TOKEN: the run token, from its kit}"
: "${OPEN_STUDIO_URL:?set OPEN_STUDIO_URL: the studio API address, e.g. https://api.yourdomain.com}"
studio="${OPEN_STUDIO_URL%/}"

setup=$(mktemp)
output=$(mktemp)
exit_code=$(mktemp)
failed=$(mktemp)
# Without --fail, a refusal comes back as a script too, which says why and stops.
curl -sS -H "Authorization: Bearer $OPEN_STUDIO_TOKEN" \
  "$studio/api/runs/current/sandbox.sh?harness=${OPEN_STUDIO_HARNESS:-pi}" -o "$setup"
# The run's id, from the setup's first comment (runs/sandbox_script.py writes it).
run=$(sed -n 's/^# Open Studio: sets up run \([0-9a-f]*\) .*/\1/p' "$setup")

# Asks the harness for each step as it happens (runs/pi_setup.py, claude_code_setup.py), which
# studio-log makes readable, prints (the machine's logs) and sends to the run's log; a copy is
# kept for the report below.
export OPEN_STUDIO_STREAM=1
{ set +e; sh "$setup" 2>&1; echo $? > "$exit_code"; } | studio-log "$run" "$failed" | tee "$output"
code=$(cat "$exit_code")
# A model that failed can still end the harness with 0.
if [ "$code" = 0 ] && [ -s "$failed" ]; then code=1; fi

# Refused if the assistant finished its run (its token has stopped working), as it should be.
# The studio's pages know a stopped sandbox by "sandbox stopped" (frontend: runPhase.ts).
if [ -n "$run" ]; then
  # One line, keys blanked, JSON-quoted by python (in the image) rather than by hand.
  body=$(python3 -c '
import json, re, sys
lines = [line.strip() for line in open(sys.argv[2], errors="replace") if line.strip()]
last = re.sub(r"^[0-9:]{8} |(sk|run)[-.][A-Za-z0-9_.-]{8,}", lambda found: "[key]" if found[1] else "", lines[-1] if lines else "no output")
print(json.dumps({"text": f"sandbox stopped (exit {sys.argv[1]}): {last}"[:200]}))
' "$code" "$output")
  curl -sS -o /dev/null -X POST -H "Authorization: Bearer $OPEN_STUDIO_TOKEN" -H "Content-Type: application/json" \
    --data "$body" "$studio/api/runs/$run/status" || true
fi
exit "$code"
