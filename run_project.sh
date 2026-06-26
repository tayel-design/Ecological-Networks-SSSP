#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
python3 src/ecological_project.py
echo "Finished. Open the results folder to see CSV files, plots, and videos."
