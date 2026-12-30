#!/usr/bin/env bash
# Full analysis chain after 00_setup.sh / 10*_compile / 11_fetch_traces / 13_interaction_features
set -e; export PYTHONWARNINGS=ignore; L=data/processed/analysis.log; : > $L
for d in curated honeypot ponzi solidifi dappscan wild; do python3 scripts/12_topology_features.py $d >> $L 2>&1; done
python3 scripts/14_dataset_audit.py >> $L 2>&1
python3 scripts/13b_deployer_groups.py >> $L 2>&1
python3 scripts/21_h1_test.py >> $L 2>&1
python3 scripts/24_minimal_pairs.py >> $L 2>&1
: > data/processed/experiments.log
bash scripts/run_experiments.sh curated_reentrancy dappscan_reentrancy solidifi_type honeypot_sizematched interaction_honeypot interaction_honeypot_active
python3 scripts/23_filtration_ablation.py > data/processed/ablation.log 2>&1
python3 scripts/22_redundancy.py > data/processed/redundancy.log 2>&1
bash scripts/run_experiments.sh wild_reentrancy_weak honeypot dappscan_security
echo ALLDONE >> $L
