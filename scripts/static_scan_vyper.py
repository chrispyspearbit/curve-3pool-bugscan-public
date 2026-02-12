#!/usr/bin/env python3
"""Heuristic static scan for Curve 3pool Vyper contracts.

This is not a formal proof tool. It produces a bug-hunting map:
- external write functions + lock coverage
- privileged/admin-only controls
- raw_call + token transfer surfaces
- fee-on-transfer handling branches
- invariant / rounding hot spots
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


RE_DEF = re.compile(r"^def\s+([A-Za-z0-9_]+)\s*\((.*?)\)")
RE_DECORATOR = re.compile(r"^@([A-Za-z0-9_]+)(?:\((.*?)\))?")
RE_ASSIGN_SELF = re.compile(r"\bself\.([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[.*?\])?\s*=")


@dataclass
class FunctionInfo:
    name: str
    signature: str
    line: int
    decorators: List[str]
    body_start: int
    body_end: int
    external: bool
    view: bool
    internal: bool
    nonreentrant: bool
    raw_call_count: int
    assert_owner: bool
    assert_not_killed: bool
    transfer_from_count: int
    transfer_count: int
    self_writes: List[str]


def parse_functions(text: str) -> List[FunctionInfo]:
    lines = text.splitlines()
    out: List[FunctionInfo] = []
    n = len(lines)

    i = 0
    while i < n:
        stripped = lines[i].strip()
        if not stripped.startswith("def "):
            i += 1
            continue

        # collect decorators directly above def
        decorators: List[str] = []
        j = i - 1
        while j >= 0 and lines[j].strip().startswith("@"):
            d = lines[j].strip()
            m = RE_DECORATOR.match(d)
            decorators.append((m.group(1) if m else d).lower())
            j -= 1
        decorators.reverse()

        mdef = RE_DEF.match(stripped)
        if not mdef:
            i += 1
            continue

        name = mdef.group(1)
        sig = stripped
        body_start = i + 1

        # function ends at next top-level def / decorator block for def
        k = i + 1
        while k < n:
            s = lines[k]
            if s and not s.startswith((" ", "\t")):
                if s.strip().startswith("def ") or s.strip().startswith("@"):
                    # if decorator encountered, likely next function
                    break
            k += 1
        body_end = k
        body = "\n".join(lines[body_start:body_end])

        write_names = sorted(set(RE_ASSIGN_SELF.findall(body)))

        info = FunctionInfo(
            name=name,
            signature=sig,
            line=i + 1,
            decorators=decorators,
            body_start=body_start + 1,
            body_end=body_end,
            external=("external" in decorators),
            view=("view" in decorators),
            internal=("internal" in decorators),
            nonreentrant=("nonreentrant" in decorators),
            raw_call_count=body.count("raw_call("),
            assert_owner=("assert msg.sender == self.owner" in body),
            assert_not_killed=("assert not self.is_killed" in body),
            transfer_from_count=body.count("transferFrom("),
            transfer_count=body.count("transfer("),
            self_writes=write_names,
        )
        out.append(info)
        i = k

    return out


def load_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def severity_rank(s: str) -> int:
    return {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}.get(s, 5)


def build_findings(funcs: List[FunctionInfo], full: Dict[str, Any], source_text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []

    mutating_external = [f for f in funcs if f.external and not f.view]

    # Reentrancy-riskful mutating funcs with token calls and no lock.
    for f in mutating_external:
        token_io = (f.transfer_count + f.transfer_from_count + f.raw_call_count) > 0
        if token_io and not f.nonreentrant:
            findings.append(
                {
                    "id": f"NO_LOCK_{f.name.upper()}",
                    "severity": "medium",
                    "title": "External token-moving function without nonreentrant lock",
                    "function": f.name,
                    "line": f.line,
                    "detail": (
                        f"`{f.name}` does token I/O (raw_call/transfer) but has no `@nonreentrant`. "
                        "Validate call graph and external call ordering manually."
                    ),
                }
            )

    # Privileged owner-only functions are a centralization risk surface.
    owner_funcs = [f for f in mutating_external if f.assert_owner]
    if owner_funcs:
        findings.append(
            {
                "id": "ADMIN_OWNER_SURFACE",
                "severity": "low",
                "title": "Large owner-privileged control surface",
                "line": owner_funcs[0].line,
                "detail": (
                    "Owner-gated mutating functions exist: "
                    + ", ".join(f"{f.name}()" for f in owner_funcs)
                    + ". Review governance / key management assumptions."
                ),
            }
        )

    # Kill switch timing context from on-chain snapshot.
    try:
        kill_deadline = int(full["pool"]["storage_dump"]["kill_deadline"]["u256"])
        is_killed = int(full["pool"]["storage_dump"]["is_killed"]["u256"])
        now_ts = int(full["snapshot"]["block_timestamp"])
        if kill_deadline and kill_deadline < now_ts and is_killed == 0:
            findings.append(
                {
                    "id": "KILL_SWITCH_EXPIRED",
                    "severity": "info",
                    "title": "Kill switch window has expired",
                    "line": None,
                    "detail": (
                        f"`kill_deadline` ({kill_deadline}) is before snapshot timestamp ({now_ts}); "
                        "`kill_me()` should be permanently disabled by design."
                    ),
                }
            )
    except Exception:
        pass

    # High admin fee economic-risk context.
    try:
        admin_fee = float(full["pool"]["onchain_state"]["admin_fee_fraction"])
        if admin_fee >= 1.0:
            findings.append(
                {
                    "id": "ADMIN_FEE_MAXED",
                    "severity": "info",
                    "title": "Admin fee is currently 100% of swap fee component",
                    "line": None,
                    "detail": (
                        "Current snapshot shows `admin_fee_fraction = 1.0`. "
                        "This is configuration/economic risk, not a code exploit by itself."
                    ),
                }
            )
    except Exception:
        pass

    # Rounding/math hot paths for manual review.
    math_hotspots = [
        "get_D(",
        "get_y(",
        "get_y_D(",
        "dy: uint256 = xp[j] - y - 1",
        "D = (Ann * S + D_P * N_COINS)",
    ]
    present = [x for x in math_hotspots if x in source_text]
    if present:
        findings.append(
            {
                "id": "ROUNDING_HOTSPOTS",
                "severity": "info",
                "title": "Invariant and rounding-sensitive math hotspots detected",
                "line": None,
                "detail": "Manual math-differential review recommended around: " + "; ".join(present),
            }
        )

    findings.sort(key=lambda x: severity_rank(x["severity"]))
    return findings


def to_md(
    contract_path: Path,
    full_info_path: Path,
    funcs: List[FunctionInfo],
    findings: List[Dict[str, Any]],
    full: Dict[str, Any],
) -> str:
    generated = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    lines: List[str] = []
    lines.append("# Curve 3pool Bug Scan")
    lines.append("")
    lines.append(f"Generated at: {generated}")
    lines.append(f"Contract file: {contract_path}")
    lines.append(f"Full info source: {full_info_path}")
    lines.append("")

    lines.append("## Target")
    lines.append("")
    lines.append("Protocol: Curve")
    lines.append("Pool: Curve.fi DAI/USDC/USDT (3pool)")
    lines.append("Pool address: 0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7")
    lines.append("LP token: 0x6c3f90f043a72fa612cbac8115EE7e52BDe6E490")
    lines.append("Gauge: 0xbfcf63294ad7105dea65aa58f8ae5be2d9d0952a")
    lines.append("")

    if full:
        snap = full.get("snapshot", {})
        lines.append("## Snapshot Context")
        lines.append("")
        lines.append(f"Block: {snap.get('block')}")
        lines.append(f"Block timestamp UTC: {snap.get('block_timestamp_utc')}")
        lines.append(f"TVL USD: {full.get('pool', {}).get('tvl_usd')}")
        lines.append("")

    lines.append("## Findings")
    lines.append("")
    if not findings:
        lines.append("No obvious critical findings from heuristic static scan.")
        lines.append("")
    else:
        for idx, f in enumerate(findings, start=1):
            loc = "" if f.get("line") is None else f" (line {f['line']})"
            lines.append(f"{idx}. [{f['severity'].upper()}] {f['title']}{loc}")
            lines.append(f"   - {f['detail']}")
        lines.append("")

    lines.append("## External Mutating Functions")
    lines.append("")
    for f in [x for x in funcs if x.external and not x.view]:
        lines.append(
            f"- {f.name}() line={f.line} nonreentrant={f.nonreentrant} owner_check={f.assert_owner} "
            f"raw_call={f.raw_call_count} writes={','.join(f.self_writes) if f.self_writes else '-'}"
        )
    lines.append("")

    lines.append("## Manual Review Priorities")
    lines.append("")
    lines.append("1. Differential invariant/rounding behavior in swaps and imbalanced withdrawals.")
    lines.append("2. Fee-on-transfer token edge cases around USDT path and accounting sync.")
    lines.append("3. Admin path safety: fee ramps, ownership transfer, and admin fee withdrawal flows.")
    lines.append("4. Economic + MEV analysis under extreme skew/depeg scenarios.")
    lines.append("")

    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--contract", default="contracts/curve_3pool.vy")
    ap.add_argument("--full-info", default="data/FULL_INFO.json")
    ap.add_argument("--out-json", default="data/BUG_SCAN.json")
    ap.add_argument("--out-md", default="reports/BUG_SCAN.md")
    args = ap.parse_args()

    contract_path = Path(args.contract)
    full_info_path = Path(args.full_info)
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)

    source = contract_path.read_text(encoding="utf-8")
    funcs = parse_functions(source)
    full = load_json(full_info_path)
    findings = build_findings(funcs, full, source)

    result = {
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "contract": str(contract_path),
        "full_info": str(full_info_path),
        "function_count": len(funcs),
        "external_mutating_count": len([x for x in funcs if x.external and not x.view]),
        "findings": findings,
        "functions": [
            {
                "name": f.name,
                "signature": f.signature,
                "line": f.line,
                "decorators": f.decorators,
                "external": f.external,
                "view": f.view,
                "internal": f.internal,
                "nonreentrant": f.nonreentrant,
                "raw_call_count": f.raw_call_count,
                "assert_owner": f.assert_owner,
                "assert_not_killed": f.assert_not_killed,
                "transfer_from_count": f.transfer_from_count,
                "transfer_count": f.transfer_count,
                "self_writes": f.self_writes,
            }
            for f in funcs
        ],
    }

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    md = to_md(contract_path, full_info_path, funcs, findings, full)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
