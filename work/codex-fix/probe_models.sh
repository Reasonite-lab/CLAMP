#!/usr/bin/env bash
# Probe candidate Codex models with a minimal request; record latency + result.
CODEX="/c/Program Files/WindowsApps/OpenAI.Codex_26.1201.5006.0_x64__2p2nqsd0c76g0/app/resources/codex.exe"
OUT="/c/Users/ASUS/Documents/ChatGPT/clamp/work/codex-fix"
cd /tmp || exit 1

for m in gpt-6.2-astra gpt-6.1-terra gpt-6.2-sol; do
  echo "=== probing $m at $(date +%H:%M:%S) ==="
  start=$(date +%s)
  timeout 300 "$CODEX" exec --skip-git-repo-check --sandbox read-only \
      -c approval_policy=never -c model_reasoning_effort=low \
      -m "$m" "Reply with exactly: PROBE_OK" > "$OUT/probe-$m.log" 2>&1
  rc=$?
  end=$(date +%s)
  echo "model=$m rc=$rc elapsed=$((end-start))s"
  tail -5 "$OUT/probe-$m.log"
  if [ $rc -eq 0 ] && grep -q "PROBE_OK" "$OUT/probe-$m.log"; then
    echo "RESULT: $m OK (elapsed $((end-start))s)"
    echo "$m $((end-start))" > "$OUT/probe-winner.txt"
    exit 0
  fi
  echo "RESULT: $m failed rc=$rc"
done
echo "RESULT: no model succeeded"
exit 1
