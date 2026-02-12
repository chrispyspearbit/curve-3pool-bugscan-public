# Curve 3pool Bug Scan Kit (Public)

This repository targets one contract from the top Curve pools by TVL:
- Target: Curve.fi DAI/USDC/USDT (3pool)
- Pool address: `0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7`

I picked 3pool because it is highly liquid, battle-tested, and has dense invariant/math + fee-accounting logic that is ideal for deep bug hunting.

## What Is Included

- Verified source code snapshots:
  - `contracts/curve_3pool.vy`
  - `contracts/curve_3crv_token.vy`
  - `contracts/curve_3pool_gauge.vy`
- Verified ABIs in `abi/`
- Full on-chain intelligence dump:
  - `reports/FULL_INFO.md`
  - `data/FULL_INFO.json`
- Heuristic bug scan output:
  - `reports/BUG_SCAN.md`
  - `data/BUG_SCAN.json`
- Scanning scripts:
  - `scripts/report_curve_pool_full.py`
  - `scripts/static_scan_vyper.py`
  - `scripts/run_all.sh`

## Quick Start

```bash
python3 -m pip install -r requirements.txt
./scripts/run_all.sh
```

Outputs are refreshed in:
- `reports/FULL_INFO.md`
- `reports/BUG_SCAN.md`

## Manual Commands

Refresh full on-chain report:

```bash
python3 scripts/report_curve_pool_full.py --pool 0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7 --out-root data/full
```

Run static heuristic scan:

```bash
python3 scripts/static_scan_vyper.py \
  --contract contracts/curve_3pool.vy \
  --full-info data/FULL_INFO.json \
  --out-json data/BUG_SCAN.json \
  --out-md reports/BUG_SCAN.md
```

## Scope Notes

- This repo is intended for bug hunting and review acceleration.
- Heuristic static scan is not a formal audit or proof.
- Always validate findings with targeted tests, differential simulation, and on-chain replay.
