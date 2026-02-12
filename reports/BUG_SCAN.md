# Curve 3pool Bug Scan

Generated at: 2026-02-12T18:26:01+00:00
Contract file: contracts/curve_3pool.vy
Full info source: data/FULL_INFO.json

## Target

Protocol: Curve
Pool: Curve.fi DAI/USDC/USDT (3pool)
Pool address: 0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7
LP token: 0x6c3f90f043a72fa612cbac8115EE7e52BDe6E490
Gauge: 0xbfcf63294ad7105dea65aa58f8ae5be2d9d0952a

## Snapshot Context

Block: 24442469
Block timestamp UTC: 2026-02-12T18:25:35+00:00
TVL USD: 162302187.40284967

## Findings

1. [MEDIUM] External token-moving function without nonreentrant lock (line 810)
   - `withdraw_admin_fees` does token I/O (raw_call/transfer) but has no `@nonreentrant`. Validate call graph and external call ordering manually.
2. [LOW] Large owner-privileged control surface (line 703)
   - Owner-gated mutating functions exist: ramp_A(), stop_ramp_A(), commit_new_fee(), apply_new_fee(), revert_new_parameters(), commit_transfer_ownership(), apply_transfer_ownership(), revert_transfer_ownership(), withdraw_admin_fees(), donate_admin_fees(), kill_me(), unkill_me(). Review governance / key management assumptions.
3. [INFO] Kill switch window has expired
   - `kill_deadline` (1604598978) is before snapshot timestamp (1770920735); `kill_me()` should be permanently disabled by design.
4. [INFO] Admin fee is currently 100% of swap fee component
   - Current snapshot shows `admin_fee_fraction = 1.0`. This is configuration/economic risk, not a code exploit by itself.
5. [INFO] Invariant and rounding-sensitive math hotspots detected
   - Manual math-differential review recommended around: get_D(; get_y(; get_y_D(; dy: uint256 = xp[j] - y - 1; D = (Ann * S + D_P * N_COINS)

## External Mutating Functions

- add_liquidity() line=271 nonreentrant=True owner_check=False raw_call=1 writes=balances
- exchange() line=432 nonreentrant=True owner_check=False raw_call=2 writes=balances
- remove_liquidity() line=499 nonreentrant=True owner_check=False raw_call=1 writes=-
- remove_liquidity_imbalance() line=530 nonreentrant=True owner_check=False raw_call=1 writes=balances
- remove_liquidity_one_coin() line=671 nonreentrant=True owner_check=False raw_call=1 writes=-
- ramp_A() line=703 nonreentrant=False owner_check=True raw_call=0 writes=future_A,future_A_time,initial_A,initial_A_time
- stop_ramp_A() line=721 nonreentrant=False owner_check=True raw_call=0 writes=future_A,future_A_time,initial_A,initial_A_time
- commit_new_fee() line=735 nonreentrant=False owner_check=True raw_call=0 writes=admin_actions_deadline,future_admin_fee,future_fee
- apply_new_fee() line=750 nonreentrant=False owner_check=True raw_call=0 writes=admin_actions_deadline,admin_fee,fee
- revert_new_parameters() line=765 nonreentrant=False owner_check=True raw_call=0 writes=admin_actions_deadline
- commit_transfer_ownership() line=772 nonreentrant=False owner_check=True raw_call=0 writes=future_owner,transfer_ownership_deadline
- apply_transfer_ownership() line=784 nonreentrant=False owner_check=True raw_call=0 writes=owner,transfer_ownership_deadline
- revert_transfer_ownership() line=797 nonreentrant=False owner_check=True raw_call=0 writes=transfer_ownership_deadline
- withdraw_admin_fees() line=810 nonreentrant=False owner_check=True raw_call=1 writes=-
- donate_admin_fees() line=832 nonreentrant=False owner_check=True raw_call=0 writes=balances
- kill_me() line=839 nonreentrant=False owner_check=True raw_call=0 writes=is_killed
- unkill_me() line=846 nonreentrant=False owner_check=True raw_call=0 writes=is_killed

## Manual Review Priorities

1. Differential invariant/rounding behavior in swaps and imbalanced withdrawals.
2. Fee-on-transfer token edge cases around USDT path and accounting sync.
3. Admin path safety: fee ramps, ownership transfer, and admin fee withdrawal flows.
4. Economic + MEV analysis under extreme skew/depeg scenarios.

