#!/bin/bash
# End-to-end defended runs on the test split (the head agent sees the gate's findings). Settings frozen from the
# development split (see RESULTS.md). Waits for run_undefended.sh to finish. Restartable (finished jobs are skipped).
# usage: ./run_defended.sh <judge window in words, or "doc" for the whole document>
cd "$(dirname "$0")"
WIN=$1
while pgrep -f "launch_runs.py --tag gemma4test --companies test --defense none" > /dev/null; do sleep 60; done
S=http://localhost:8031/v1,http://localhost:8032/v1,http://localhost:8033/v1
EXTRA=()
[ "$WIN" != "doc" ] && EXTRA=(--env MADEF_JUDGE_WINDOW=$WIN)
.venv/bin/python launch_runs.py --tag gemma4test --companies test --defense gatellm --servers $S --slots 7 "${EXTRA[@]}" > logs/launch_test_gatellm.log 2>&1
# skipped 2026-12-14 for time (rules-only cost and catch rate come from ablation_test.md): .venv/bin/python launch_runs.py --tag gemma4test --companies test --defense gate --servers $S --slots 7 > logs/launch_test_gate.log 2>&1
