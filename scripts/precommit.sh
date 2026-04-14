#!/bin/bash
# scripts/precommit.sh
# LocalCents: High-Rigor Parallel Quality Gate
# NOTE: CI gates are mirrored in .github/workflows/ci.yml.
# If you change a gate here, update ci.yml too (and vice versa).

set -e

QUICK=false
FIX=false

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -q|--quick) QUICK=true ;;
        -f|--fix) FIX=true ;;
        *) echo "Unknown parameter: $1"; exit 1 ;;
    esac
    shift
done

echo "=== LocalCents Pre-commit: Quality Gate ==="

export PYTHONPATH=$(pwd)/src
export PYTHONUNBUFFERED=1

if [ ! -d ".venv" ]; then
    echo "[!] .venv not found. Run 'uv sync' first."
    exit 1
fi

# Fix Mode
if [ "$FIX" = true ]; then
    echo "[*] Applying Fixes..."
    uv run ruff format .
    uv run ruff check . --fix
    echo "[ok] Fixes complete."
fi

# Quick Mode (Lint Only)
if [ "$QUICK" = true ]; then
    echo "[*] Quick Mode: lint only..."
    uv run ruff format --check .
    uv run ruff check .
    echo "[ok] Fast checks passed."
    exit 0
fi

# Parallel Execution
LOG_DIR=".precommit_logs"
mkdir -p "$LOG_DIR"
rm -f "$LOG_DIR"/*

pids=()
jobs=()

echo "[*] Launching Parallel Jobs..."

# --- 01-lint ---
(
    if { uv run ruff format --check . && uv run ruff check . ; } > "$LOG_DIR/lint.log" 2>&1; then
        echo 0 > "$LOG_DIR/lint.exit"
    else
        echo 1 > "$LOG_DIR/lint.exit"
    fi
) &
pids+=($!)
jobs+=("01-lint")

# --- 02-typecheck ---
(
    if uv run mypy src/ > "$LOG_DIR/typecheck.log" 2>&1; then
        echo 0 > "$LOG_DIR/typecheck.exit"
    else
        echo 1 > "$LOG_DIR/typecheck.exit"
    fi
) &
pids+=($!)
jobs+=("02-typecheck")

# --- 03-unit_tests ---
(
    if uv run pytest -v tests/unit -m "not integration" > "$LOG_DIR/unit.log" 2>&1; then
        echo 0 > "$LOG_DIR/unit.exit"
    else
        echo 1 > "$LOG_DIR/unit.exit"
    fi
) &
pids+=($!)
jobs+=("03-unit_tests")

# Wait and Report
echo "    Running ${#jobs[@]} jobs in background..."

for pid in "${pids[@]}"; do
    wait "$pid" || true
done

echo ""
echo "=== Quality Gate Results ==="

FAILED=false
for i in "${!jobs[@]}"; do
    job_name="${jobs[$i]}"
    exit_file=""
    case "$job_name" in
        "01-lint") exit_file="$LOG_DIR/lint.exit" ;;
        "02-typecheck") exit_file="$LOG_DIR/typecheck.exit" ;;
        "03-unit_tests") exit_file="$LOG_DIR/unit.exit" ;;
    esac

    if [ -f "$exit_file" ] && [ "$(cat "$exit_file")" -eq 0 ]; then
        printf "  %-20s ✅ PASS\n" "$job_name"
    else
        printf "  %-20s ❌ FAIL  (Check %s/)\n" "$job_name" "$LOG_DIR"
        FAILED=true
    fi
done

if [ "$FAILED" = true ]; then
    echo ""
    echo "[!] Quality Gates FAILED."
    exit 1
else
    PY_COV_PCT="Unknown"
    if [ -f "$LOG_DIR/unit.log" ]; then
        COV_LINE=$(grep "TOTAL" "$LOG_DIR/unit.log" | tail -n 1)
        if [ ! -z "$COV_LINE" ]; then
            PY_COV_PCT=$(echo "$COV_LINE" | awk '{print $NF}')
        fi
    fi

    echo ""
    echo "[ok] All Quality Gates PASSED."
    echo "     🐍 Python Coverage: $PY_COV_PCT"
    exit 0
fi
