#!/usr/bin/env bash
# Builds release/: a GitHub-ready folder without licensed abstracts, third-party data or bytecode, plus a flat LaTeX submission folder.
set -e; cd "$(dirname "$0")/.."; N=sc-topology; R=release/$N; if [ -e release ]; then echo "Move the existing release directory before packaging." >&2; exit 1; fi; mkdir -p $R/data/processed $R/manuscript
cp -r scripts figures tables README.md LICENSE requirements.txt .gitignore $R/; rm -rf $R/scripts/__pycache__
cp -r manuscript/{main.tex,main.pdf,main.bbl,incremental.tex,references.bib,references_auto.bib,sn-jnl.cls,sn-basic.bst,sections,sections_src,tables} $R/manuscript/
cp data/processed/{cv_*.csv,features_*.parquet,clusters.parquet,fulltext_audit.csv,manual_validation_labels.csv,prisma_stage1.json,raw_counts.csv,id_registry.csv} $R/data/processed/
python3 - "$R" <<'P'
import sys,pandas as pd
R=sys.argv[1]; drop=["abstract","keywords","addresses","nt"]
for f in("final_screen","coded_studies"):
    d=pd.read_csv(f"data/processed/{f}.csv",dtype=str).fillna(""); d.drop(columns=[c for c in drop if c in d]).to_csv(f"{R}/data/processed/{f}.csv",index=False)
P
python3 scripts/flatten_submission.py release/latex_submission
