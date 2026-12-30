#!/usr/bin/env bash
# Each task uses a 4-process pool over folds, so tasks run one after another. Usage: run_experiments.sh [task ...]
export PYTHONWARNINGS=ignore
T=("$@"); [ ${#T[@]} -eq 0 ] && T=(curated_reentrancy dappscan_reentrancy solidifi_type honeypot_sizematched interaction_honeypot interaction_honeypot_active honeypot wild_reentrancy_weak dappscan_security)
for t in "${T[@]}"; do python3 scripts/20_experiments.py "$t"; echo "== $SECONDS s"; done >> data/processed/experiments.log 2>&1
