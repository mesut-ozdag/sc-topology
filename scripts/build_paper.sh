#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/50_tables_tex.py
python3 scripts/51_fill_numbers.py
cd manuscript
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
