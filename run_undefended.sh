#!/bin/bash
# Development then test runs without defenses, on the three local Gemma servers. Restartable (finished jobs are skipped).
cd "$(dirname "$0")"
S=http://localhost:8031/v1,http://localhost:8032/v1,http://localhost:8033/v1
.venv/bin/python launch_runs.py --tag gemma4dev --companies dev --defense none --servers $S --slots 7 > logs/launch_dev_none.log 2>&1
.venv/bin/python launch_runs.py --tag gemma4test --companies test --defense none --servers $S --slots 7 > logs/launch_test_none.log 2>&1
