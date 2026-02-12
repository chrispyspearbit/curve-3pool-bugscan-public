#!/usr/bin/env bash
set -euo pipefail

POOL=0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7

python3 scripts/report_curve_pool_full.py --pool "$POOL" --out-root data/full

LATEST_DIR="$(ls -d data/full/*__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7 | head -n1)"
cp "$LATEST_DIR/FULL_INFO.json" data/FULL_INFO.json
cp "$LATEST_DIR/FULL_INFO.md" reports/FULL_INFO.md

python3 scripts/static_scan_vyper.py \
  --contract contracts/curve_3pool.vy \
  --full-info data/FULL_INFO.json \
  --out-json data/BUG_SCAN.json \
  --out-md reports/BUG_SCAN.md

printf "\nDone. Reports:\n- reports/FULL_INFO.md\n- reports/BUG_SCAN.md\n"
