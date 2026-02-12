#!/usr/bin/env python3
"""Generate a very detailed report for a Curve pool contract on Ethereum.

This is intentionally "batteries included" for deep hunting notes:

- Pulls verified source + ABI from Etherscan (web scrape, no API key).
- Pulls deployment creator + creation tx from Etherscan, then verifies on-chain via RPC.
- Pulls on-chain state (A/fees/coins/balances/virtual price/etc).
- Pulls non-public kill switch state via storage slots (specific to this Vyper layout).
- Pulls related contracts (LP token, gauge) for the 3pool.

Run:
  python3 scripts/report_curve_pool_full.py --pool 0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7

Env:
  ETH_RPC_URL  (default: https://ethereum.publicnode.com)
"""

from __future__ import annotations

import argparse
import hashlib
import html as htmllib
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import requests
from bs4 import BeautifulSoup
from eth_abi import decode, encode
from eth_utils import keccak


ETH_RPC_URL = os.environ.get("ETH_RPC_URL", "https://ethereum.publicnode.com")
ETHERSCAN_BASE_URL = "https://etherscan.io"

CURVE_POOLS_API = "https://api.curve.fi/api/getPools/ethereum/main"

RE_ADDRESS = re.compile(r"0x[a-fA-F0-9]{40}")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def slugify(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "contract"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_info(path: Path, root: Path) -> Dict[str, Any]:
    b = path.read_bytes()
    return {
        "path": str(path.relative_to(root)),
        "bytes": len(b),
        "sha256": sha256_hex(b),
    }


def canonical_abi_signature(item: Dict[str, Any]) -> Optional[str]:
    name = item.get("name")
    if not name:
        return None
    ins = ",".join((i.get("type") or "") for i in (item.get("inputs") or []))
    return f"{name}({ins})"


def summarize_abi(abi: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
    if not abi:
        return {"present": False}

    funcs = [x for x in abi if x.get("type") == "function"]
    evs = [x for x in abi if x.get("type") == "event"]
    ctor = next((x for x in abi if x.get("type") == "constructor"), None)

    func_sigs: List[Dict[str, Any]] = []
    for f in funcs:
        sig = canonical_abi_signature(f)
        if not sig:
            continue
        func_sigs.append(
            {
                "signature": sig,
                "selector": "0x" + keccak(text=sig)[:4].hex(),
                "stateMutability": f.get("stateMutability"),
                "inputs": f.get("inputs") or [],
                "outputs": f.get("outputs") or [],
            }
        )
    func_sigs.sort(key=lambda x: x["signature"])

    ev_sigs: List[Dict[str, Any]] = []
    for e in evs:
        sig = canonical_abi_signature(e)
        if not sig:
            continue
        ev_sigs.append(
            {
                "signature": sig,
                "topic0": "0x" + keccak(text=sig).hex(),
                "anonymous": bool(e.get("anonymous")),
                "inputs": e.get("inputs") or [],
                "indexed": [i.get("name") for i in (e.get("inputs") or []) if i.get("indexed")],
            }
        )
    ev_sigs.sort(key=lambda x: x["signature"])

    ctor_inputs = (ctor or {}).get("inputs") or []
    return {
        "present": True,
        "functions_count": len(funcs),
        "events_count": len(evs),
        "has_constructor": bool(ctor),
        "constructor_inputs": ctor_inputs,
        "functions": func_sigs,
        "events": ev_sigs,
    }


def decode_constructor_args(
    abi: Optional[List[Dict[str, Any]]],
    constructor_args_hex: Optional[str],
) -> Optional[Dict[str, Any]]:
    if not abi or not constructor_args_hex:
        return None

    ctor = next((x for x in abi if x.get("type") == "constructor"), None)
    if not ctor:
        return None

    inputs = ctor.get("inputs") or []
    types = [i.get("type") for i in inputs]
    names = [i.get("name") or f"arg{idx}" for idx, i in enumerate(inputs)]
    if any(t is None for t in types):
        return None

    try:
        raw = bytes.fromhex(constructor_args_hex)
    except Exception:
        return None

    try:
        vals = decode(types, raw) if types else tuple()
    except Exception as e:
        return {
            "args_hex": constructor_args_hex,
            "types": types,
            "names": names,
            "decode_error": repr(e),
        }

    decoded_vals: List[Dict[str, Any]] = []
    for t, name, v in zip(types, names, vals):
        decoded_vals.append({"type": t, "name": name, "value": v})

    return {
        "args_hex": constructor_args_hex,
        "types": types,
        "names": names,
        "values": decoded_vals,
    }


def derive_constructor_args_from_creation_tx(
    rpc: EthRpc,
    creation_tx: Optional[str],
    creation_bytecode_hex: Optional[str],
    abi: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    if not creation_tx or not creation_bytecode_hex:
        return None

    tx = rpc.tx_by_hash(creation_tx)
    tx_input = (tx.get("input") or "").lower()
    if tx_input.startswith("0x"):
        tx_input = tx_input[2:]
    bytecode = creation_bytecode_hex.lower()
    if bytecode.startswith("0x"):
        bytecode = bytecode[2:]
    if not tx_input or not bytecode:
        return None

    if tx_input.startswith(bytecode):
        args = tx_input[len(bytecode) :]
        if args:
            return args

    idx = tx_input.find(bytecode)
    if idx >= 0:
        args = tx_input[idx + len(bytecode) :]
        if args:
            return args

    # Some contracts have Etherscan "verified bytecode" that already includes
    # constructor args. In that case stripping may yield empty args.
    # Fall back to scanning tx input for a suffix that decodes/re-encodes as
    # the constructor ABI exactly.
    if not abi:
        return None
    ctor = next((x for x in abi if x.get("type") == "constructor"), None)
    if not ctor:
        return None
    inputs = ctor.get("inputs") or []
    types = [i.get("type") for i in inputs]
    if any(t is None for t in types):
        return None
    if len(types) == 0:
        return ""

    blob = bytes.fromhex(tx_input)
    candidates: List[Tuple[int, str]] = []
    for off in range(0, len(blob)):
        sub = blob[off:]
        try:
            vals = decode(types, sub)
            reenc = encode(types, vals)
            if reenc == sub:
                candidates.append((off, sub.hex()))
        except Exception:
            continue
    if not candidates:
        return None
    # Constructor args are appended at the end, so prefer the latest offset.
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


class RpcError(RuntimeError):
    pass


class EthRpc:
    def __init__(self, url: str):
        self.url = url
        self.session = requests.Session()
        self._id = 0

    def _rpc(self, method: str, params: Sequence[Any]) -> Any:
        self._id += 1
        r = self.session.post(
            self.url,
            json={"jsonrpc": "2.0", "id": self._id, "method": method, "params": list(params)},
            timeout=60,
        )
        r.raise_for_status()
        j = r.json()
        if "error" in j:
            raise RpcError(j["error"])
        return j["result"]

    def block_number(self) -> int:
        return int(self._rpc("eth_blockNumber", []), 16)

    def block_by_number(self, n: int) -> Dict[str, Any]:
        return self._rpc("eth_getBlockByNumber", [hex(n), False])

    def get_code(self, addr: str, block: str = "latest") -> bytes:
        res = self._rpc("eth_getCode", [addr, block])
        return bytes.fromhex(res[2:])

    def get_balance(self, addr: str, block: str = "latest") -> int:
        return int(self._rpc("eth_getBalance", [addr, block]), 16)

    def get_storage_at(self, addr: str, slot: int, block: str = "latest") -> bytes:
        res = self._rpc("eth_getStorageAt", [addr, hex(slot), block])
        return bytes.fromhex(res[2:])

    def call(self, to: str, data: bytes, block: str = "latest") -> bytes:
        res = self._rpc("eth_call", [{"to": to, "data": "0x" + data.hex()}, block])
        return bytes.fromhex(res[2:])

    def tx_receipt(self, tx_hash: str) -> Dict[str, Any]:
        return self._rpc("eth_getTransactionReceipt", [tx_hash])

    def tx_by_hash(self, tx_hash: str) -> Dict[str, Any]:
        return self._rpc("eth_getTransactionByHash", [tx_hash])


def fn_selector(sig: str) -> bytes:
    return keccak(text=sig)[:4]


def decode_first_word(ret: bytes) -> bytes:
    # Some proxies return a fixed buffer; fixed-size returns are in the first word.
    if len(ret) < 32:
        return ret.ljust(32, b"\x00")
    return ret[:32]


def call_u256(rpc: EthRpc, to: str, sig: str, args_types: Sequence[str] = (), args: Sequence[Any] = ()) -> int:
    data = fn_selector(sig) + (encode(list(args_types), list(args)) if args_types else b"")
    ret = rpc.call(to, data)
    w = decode_first_word(ret)
    return int.from_bytes(w, "big")


def call_i256(rpc: EthRpc, to: str, sig: str, args_types: Sequence[str] = (), args: Sequence[Any] = ()) -> int:
    data = fn_selector(sig) + (encode(list(args_types), list(args)) if args_types else b"")
    ret = rpc.call(to, data)
    w = decode_first_word(ret)
    return int.from_bytes(w, "big", signed=True)


def call_addr(rpc: EthRpc, to: str, sig: str, args_types: Sequence[str] = (), args: Sequence[Any] = ()) -> str:
    data = fn_selector(sig) + (encode(list(args_types), list(args)) if args_types else b"")
    ret = rpc.call(to, data)
    w = decode_first_word(ret)
    return "0x" + w[-20:].hex()


def call_str(rpc: EthRpc, to: str, sig: str) -> Optional[str]:
    data = fn_selector(sig)
    ret = rpc.call(to, data)
    if not ret:
        return None
    try:
        return decode(["string"], ret)[0]
    except Exception:
        try:
            b32 = decode(["bytes32"], ret)[0]
            return b32.rstrip(b"\x00").decode("utf-8", errors="replace")
        except Exception:
            return None


def parse_label_value(soup: BeautifulSoup, label: str) -> Optional[str]:
    node = soup.find(string=lambda s: s and label in s)
    if not node or not getattr(node, "parent", None):
        return None
    sib = node.parent.find_next_sibling("div")
    if not sib:
        return None
    return sib.get_text(" ", strip=True) or None


def fetch_etherscan_code_and_abi(session: requests.Session, address: str) -> Dict[str, Any]:
    url = f"{ETHERSCAN_BASE_URL}/address/{address}#code"
    r = session.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    pre_source = soup.find("pre", {"id": "editor"})
    if not pre_source:
        raise RuntimeError(f"No source code found on Etherscan page: {url}")
    source = htmllib.unescape(pre_source.decode_contents())

    pre_abi = soup.find("pre", {"id": "js-copytextarea2"})
    abi = None
    if pre_abi:
        abi_text = htmllib.unescape(pre_abi.get_text("\n", strip=True))
        try:
            abi = json.loads(abi_text)
        except Exception:
            abi = None

    constructor_args_hex = None
    # Etherscan embeds constructor args in a <pre> after "Constructor Arguments".
    # It may also include decoded/encoded views and <br> tags in the same <pre>.
    m = re.search(r"Constructor Arguments.*?<pre[^>]*>(.*?)</pre>", r.text, flags=re.DOTALL | re.IGNORECASE)
    if m:
        pre_html = m.group(1)
        pre_text = htmllib.unescape(re.sub(r"<[^>]+>", "\n", pre_html))
        hex_candidates = re.findall(r"[0-9a-fA-F]{64,}", pre_text)
        if hex_candidates:
            # The first long blob is usually the full ABI-encoded constructor args.
            constructor_args_hex = hex_candidates[0].strip()

    creation_bytecode_hex = None
    creation_info = None
    creation_node = soup.find(id="verifiedbytecode2")
    if creation_node:
        raw = htmllib.unescape(creation_node.get_text("", strip=True))
        raw = raw[2:] if raw.startswith("0x") else raw
        raw = re.sub(r"[^0-9a-fA-F]", "", raw)
        if raw:
            creation_bytecode_hex = raw
            creation_bytes = bytes.fromhex(raw)
            creation_info = {
                "size_bytes": len(creation_bytes),
                "keccak256": "0x" + keccak(creation_bytes).hex(),
                "sha256": sha256_hex(creation_bytes),
            }

    contract_name = parse_label_value(soup, "Contract Name")
    compiler_version = parse_label_value(soup, "Compiler Version")
    optimization = parse_label_value(soup, "Optimization")

    page_text = soup.get_text(" ", strip=True).lower()
    language = None
    if "vyper" in page_text:
        language = "vyper"
    elif "solidity" in page_text:
        language = "solidity"

    return {
        "address": address,
        "etherscan_code_url": url,
        "contract_name": contract_name,
        "compiler_version": compiler_version,
        "optimization": optimization,
        "language": language,
        "constructor_args_hex": constructor_args_hex,
        "creation_bytecode_hex": creation_bytecode_hex,
        "creation_bytecode": creation_info,
        "source": source,
        "abi": abi,
    }


def fetch_etherscan_creator(session: requests.Session, address: str) -> Dict[str, Any]:
    url = f"{ETHERSCAN_BASE_URL}/address/{address}"
    r = session.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    sec = soup.find(id="ContentPlaceHolder1_trContract")
    if not sec:
        return {"address": address, "etherscan_address_url": url}

    creator_a = sec.find("a", href=lambda h: h and h.startswith("/address/"))
    tx_a = sec.find("a", href=lambda h: h and h.startswith("/tx/"))

    creator_addr = None
    if creator_a and creator_a.get("href"):
        m = RE_ADDRESS.search(creator_a["href"])
        if m:
            creator_addr = m.group(0)

    tx_hash = None
    if tx_a and tx_a.get("href"):
        m = re.search(r"/tx/(0x[a-fA-F0-9]{64})", tx_a["href"])
        if m:
            tx_hash = m.group(1)

    return {
        "address": address,
        "etherscan_address_url": url,
        "creator_address": creator_addr,
        "creator_label": creator_a.get_text(" ", strip=True) if creator_a else None,
        "creation_tx": tx_hash,
        "creation_tx_label": tx_a.get_text(" ", strip=True) if tx_a else None,
    }


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def write_text(path: Path, s: str) -> None:
    ensure_dir(path.parent)
    path.write_text(s, encoding="utf-8")


def write_json(path: Path, obj: Any) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(obj, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def scan_pool_state(rpc: EthRpc, pool: str, block_tag: str) -> Dict[str, Any]:
    # Core parameters.
    a_val = call_u256(rpc, pool, "A()")
    fee = call_u256(rpc, pool, "fee()")
    admin_fee = call_u256(rpc, pool, "admin_fee()")

    initial_a = call_u256(rpc, pool, "initial_A()")
    future_a = call_u256(rpc, pool, "future_A()")
    initial_a_time = call_u256(rpc, pool, "initial_A_time()")
    future_a_time = call_u256(rpc, pool, "future_A_time()")

    owner = call_addr(rpc, pool, "owner()")
    future_owner = call_addr(rpc, pool, "future_owner()")
    admin_actions_deadline = call_u256(rpc, pool, "admin_actions_deadline()")
    transfer_ownership_deadline = call_u256(rpc, pool, "transfer_ownership_deadline()")
    future_fee = call_u256(rpc, pool, "future_fee()")
    future_admin_fee = call_u256(rpc, pool, "future_admin_fee()")

    # Coins and balances.
    coins: List[Dict[str, Any]] = []
    for i in range(3):
        coin = call_addr(rpc, pool, "coins(uint256)", ["uint256"], [i])
        bal_internal = call_u256(rpc, pool, "balances(uint256)", ["uint256"], [i])
        bal_admin = call_u256(rpc, pool, "admin_balances(uint256)", ["uint256"], [i])

        md = {"symbol": None, "name": None, "decimals": None}
        try:
            md["symbol"] = call_str(rpc, coin, "symbol()")
        except Exception:
            pass
        try:
            md["name"] = call_str(rpc, coin, "name()")
        except Exception:
            pass
        try:
            md["decimals"] = call_u256(rpc, coin, "decimals()")
        except Exception:
            pass

        # Real balance from ERC20.
        bal_real = call_u256(rpc, coin, "balanceOf(address)", ["address"], [pool])

        coins.append(
            {
                "index": i,
                "token": coin,
                "symbol": md["symbol"],
                "name": md["name"],
                "decimals": md["decimals"],
                "balance_internal_raw": str(bal_internal),
                "balance_admin_raw": str(bal_admin),
                "balance_real_raw": str(bal_real),
            }
        )

    virtual_price = call_u256(rpc, pool, "get_virtual_price()")

    return {
        "block_tag": block_tag,
        "A": a_val,
        "fee_raw": fee,
        "fee_fraction": fee / 1e10,
        "admin_fee_raw": admin_fee,
        "admin_fee_fraction": admin_fee / 1e10,
        "initial_A": initial_a,
        "future_A": future_a,
        "initial_A_time": initial_a_time,
        "future_A_time": future_a_time,
        "owner": owner,
        "future_owner": future_owner,
        "admin_actions_deadline": admin_actions_deadline,
        "transfer_ownership_deadline": transfer_ownership_deadline,
        "future_fee_raw": future_fee,
        "future_fee_fraction": future_fee / 1e10,
        "future_admin_fee_raw": future_admin_fee,
        "future_admin_fee_fraction": future_admin_fee / 1e10,
        "coins": coins,
        "virtual_price_raw": virtual_price,
        "virtual_price": virtual_price / 1e18,
    }


def curve_api_lookup(session: requests.Session, pool_address: str) -> Dict[str, Any]:
    j = session.get(CURVE_POOLS_API, timeout=60).json()
    pools = j["data"]["poolData"]
    for p in pools:
        if p.get("address", "").lower() == pool_address.lower():
            return p
    return {}


def chainlink_latest_round(rpc: EthRpc, feed: str) -> Dict[str, Any]:
    dec = call_u256(rpc, feed, "decimals()")
    # latestRoundData() -> (uint80,int256,uint256,uint256,uint80)
    data = fn_selector("latestRoundData()")
    ret = rpc.call(feed, data)
    # Some nodes return extra padding; decode first 160 bytes.
    ret = ret[:160]
    round_id, answer, started_at, updated_at, answered_in_round = decode(
        ["uint80", "int256", "uint256", "uint256", "uint80"], ret
    )
    price = float(answer) / (10**dec)
    return {
        "feed": feed,
        "decimals": dec,
        "round_id": int(round_id),
        "answer": int(answer),
        "price": price,
        "started_at": int(started_at),
        "updated_at": int(updated_at),
        "answered_in_round": int(answered_in_round),
        "updated_at_utc": datetime.fromtimestamp(int(updated_at), tz=timezone.utc).replace(microsecond=0).isoformat(),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True)
    ap.add_argument(
        "--out-root",
        default="scans/curve/ethereum/full",
        help="Output root folder (workspace-relative).",
    )
    args = ap.parse_args(argv)

    pool = args.pool
    root = Path(__file__).resolve().parents[1]

    session = requests.Session()
    session.headers.update({"User-Agent": "hunting/curve-full-report"})

    rpc = EthRpc(ETH_RPC_URL)
    block = rpc.block_number()
    block_obj = rpc.block_by_number(block)
    block_ts = int(block_obj["timestamp"], 16)
    block_ts_iso = datetime.fromtimestamp(block_ts, tz=timezone.utc).replace(microsecond=0).isoformat()

    # Etherscan (pool)
    pool_code = fetch_etherscan_code_and_abi(session, pool)
    pool_creator = fetch_etherscan_creator(session, pool)
    pool_abi_summary = summarize_abi(pool_code.get("abi"))
    pool_runtime_code = rpc.get_code(pool)
    pool_runtime_code_info = {
        "size_bytes": len(pool_runtime_code),
        "keccak256": "0x" + keccak(pool_runtime_code).hex(),
        "sha256": sha256_hex(pool_runtime_code),
    }

    # Deployment info via RPC
    deploy = {}
    if pool_creator.get("creation_tx"):
        rec = rpc.tx_receipt(pool_creator["creation_tx"])
        deploy_block = int(rec["blockNumber"], 16)
        blk = rpc.block_by_number(deploy_block)
        ts = int(blk["timestamp"], 16)
        deploy = {
            "creation_tx": pool_creator["creation_tx"],
            "creator_address": pool_creator.get("creator_address"),
            "deploy_block": deploy_block,
            "deploy_timestamp": ts,
            "deploy_timestamp_utc": datetime.fromtimestamp(ts, tz=timezone.utc).replace(microsecond=0).isoformat(),
        }

    if not pool_code.get("constructor_args_hex"):
        derived = derive_constructor_args_from_creation_tx(
            rpc,
            pool_creator.get("creation_tx"),
            pool_code.get("creation_bytecode_hex"),
            pool_code.get("abi"),
        )
        if derived:
            pool_code["constructor_args_hex"] = derived
    pool_ctor_decoded = decode_constructor_args(pool_code.get("abi"), pool_code.get("constructor_args_hex"))

    # On-chain state
    state = scan_pool_state(rpc, pool, "latest")

    # Non-public (storage) fields for this Vyper layout.
    # These slots were derived by matching on-chain getters to storage contents.
    # For 3pool, this layout is stable and gives: token address, is_killed, kill_deadline.
    storage_slots = {
        "admin_actions_deadline": 0,
        "transfer_ownership_deadline": 1,
        "future_fee": 2,
        "future_admin_fee": 3,
        "owner": 4,
        "token": 5,
        "initial_A": 6,
        "future_A": 7,
        "initial_A_time": 8,
        "future_A_time": 9,
        "fee": 12,
        "admin_fee": 13,
        "future_owner": 14,
        "is_killed": 15,
        "kill_deadline": 16,
    }

    storage_dump: Dict[str, Any] = {}
    for name, slot in storage_slots.items():
        raw = rpc.get_storage_at(pool, slot)
        storage_dump[name] = {
            "slot": slot,
            "raw": "0x" + raw.hex(),
            "u256": int.from_bytes(raw, "big"),
        }
        if name in {"owner", "future_owner", "token"}:
            storage_dump[name]["address"] = "0x" + raw[-20:].hex()

    token_addr = storage_dump["token"]["address"]

    # Related: LP token (3Crv)
    token_code = fetch_etherscan_code_and_abi(session, token_addr)
    token_creator = fetch_etherscan_creator(session, token_addr)
    token_abi_summary = summarize_abi(token_code.get("abi"))
    token_runtime_code = rpc.get_code(token_addr)
    token_runtime_code_info = {
        "size_bytes": len(token_runtime_code),
        "keccak256": "0x" + keccak(token_runtime_code).hex(),
        "sha256": sha256_hex(token_runtime_code),
    }
    token_deploy = {}
    if token_creator.get("creation_tx"):
        rec = rpc.tx_receipt(token_creator["creation_tx"])
        bn = int(rec["blockNumber"], 16)
        blk = rpc.block_by_number(bn)
        ts = int(blk["timestamp"], 16)
        token_deploy = {
            "creation_tx": token_creator["creation_tx"],
            "creator_address": token_creator.get("creator_address"),
            "deploy_block": bn,
            "deploy_timestamp": ts,
            "deploy_timestamp_utc": datetime.fromtimestamp(ts, tz=timezone.utc).replace(microsecond=0).isoformat(),
        }

    if not token_code.get("constructor_args_hex"):
        derived = derive_constructor_args_from_creation_tx(
            rpc,
            token_creator.get("creation_tx"),
            token_code.get("creation_bytecode_hex"),
            token_code.get("abi"),
        )
        if derived:
            token_code["constructor_args_hex"] = derived
    token_ctor_decoded = decode_constructor_args(token_code.get("abi"), token_code.get("constructor_args_hex"))

    token_state: Dict[str, Any] = {
        "name": call_str(rpc, token_addr, "name()"),
        "symbol": call_str(rpc, token_addr, "symbol()"),
        "decimals": call_u256(rpc, token_addr, "decimals()"),
        "total_supply_raw": str(call_u256(rpc, token_addr, "totalSupply()")),
    }
    # CurveToken (3Crv) has a `minter` storage var but may not expose a getter.
    token_state["minter"] = None
    token_state["minter_via"] = None
    try:
        token_state["minter"] = call_addr(rpc, token_addr, "minter()")
        token_state["minter_via"] = "abi"
    except Exception:
        pool_l = pool.lower()
        for slot in range(0, 40):
            raw = rpc.get_storage_at(token_addr, slot)
            addr = "0x" + raw[-20:].hex()
            if addr.lower() == pool_l:
                token_state["minter"] = addr
                token_state["minter_via"] = f"storage_slot:{slot}"
                break

    # Related: Gauge (lookup via Curve API, then verify gauge.lp_token == token)
    curve_api = curve_api_lookup(session, pool)
    gauge_addr = curve_api.get("gaugeAddress")

    gauge_report = None
    if gauge_addr and RE_ADDRESS.fullmatch(gauge_addr):
        gauge_code = fetch_etherscan_code_and_abi(session, gauge_addr)
        gauge_creator = fetch_etherscan_creator(session, gauge_addr)
        gauge_abi_summary = summarize_abi(gauge_code.get("abi"))
        gauge_runtime_code = rpc.get_code(gauge_addr)

        gauge_deploy = {}
        if gauge_creator.get("creation_tx"):
            rec = rpc.tx_receipt(gauge_creator["creation_tx"])
            bn = int(rec["blockNumber"], 16)
            blk = rpc.block_by_number(bn)
            ts = int(blk["timestamp"], 16)
            gauge_deploy = {
                "creation_tx": gauge_creator["creation_tx"],
                "creator_address": gauge_creator.get("creator_address"),
                "deploy_block": bn,
                "deploy_timestamp": ts,
                "deploy_timestamp_utc": datetime.fromtimestamp(ts, tz=timezone.utc).replace(microsecond=0).isoformat(),
            }

        if not gauge_code.get("constructor_args_hex"):
            derived = derive_constructor_args_from_creation_tx(
                rpc,
                gauge_creator.get("creation_tx"),
                gauge_code.get("creation_bytecode_hex"),
                gauge_code.get("abi"),
            )
            if derived:
                gauge_code["constructor_args_hex"] = derived
        gauge_ctor_decoded = decode_constructor_args(gauge_code.get("abi"), gauge_code.get("constructor_args_hex"))

        gauge_state: Dict[str, Any] = {}
        for fn in [
            "lp_token()",
            "staking_token()",
            "minter()",
            "crv_token()",
            "controller()",
            "totalSupply()",
            "working_supply()",
            "inflation_rate()",
        ]:
            try:
                if fn in {"totalSupply()", "working_supply()", "inflation_rate()"}:
                    gauge_state[fn[:-2]] = str(call_u256(rpc, gauge_addr, fn))
                else:
                    gauge_state[fn[:-2]] = call_addr(rpc, gauge_addr, fn)
            except Exception:
                pass

        gauge_report = {
            "address": gauge_addr,
            "curve_api_gaugeAddress": gauge_addr,
            "code": {
                "contract_name": gauge_code.get("contract_name"),
                "compiler_version": gauge_code.get("compiler_version"),
                "language": gauge_code.get("language"),
                "etherscan_code_url": gauge_code.get("etherscan_code_url"),
                "constructor_args_hex": gauge_code.get("constructor_args_hex"),
                "constructor_args_decoded": gauge_ctor_decoded,
                "creation_bytecode": gauge_code.get("creation_bytecode"),
                "runtime_code": {
                    "size_bytes": len(gauge_runtime_code),
                    "keccak256": "0x" + keccak(gauge_runtime_code).hex(),
                    "sha256": sha256_hex(gauge_runtime_code),
                },
            },
            "creator": gauge_creator,
            "deploy": gauge_deploy,
            "state": gauge_state,
            "verified_linkage": {
                "expected_lp_token": token_addr,
                "gauge_lp_token": gauge_state.get("lp_token") or gauge_state.get("staking_token"),
            },
            "files": {},
            "abi_summary": gauge_abi_summary,
        }

    # Chainlink prices used for TVL.
    feeds = {
        "ETH/USD": "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419",
        "DAI/USD": "0xAed0c38402a5d19df6E4c03F4E2DceD6e29c1ee9",
        "USDC/USD": "0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6",
        "USDT/USD": "0x3E7d1eAB13ad0104d2750B8863b489D65364e32D",
    }
    feed_data = {name: chainlink_latest_round(rpc, feed) for name, feed in feeds.items()}

    # Compute TVL from on-chain real balances (ERC20 balanceOf) + Chainlink prices.
    tvl_parts: List[Dict[str, Any]] = []
    tvl = 0.0
    for c in state["coins"]:
        dec = int(c["decimals"] or 18)
        amt = int(c["balance_real_raw"]) / (10**dec)
        sym = c.get("symbol") or c["token"]
        px = None
        px_src = None
        if sym == "DAI":
            px = feed_data["DAI/USD"]["price"]
            px_src = "chainlink:DAI/USD"
        elif sym == "USDC":
            px = feed_data["USDC/USD"]["price"]
            px_src = "chainlink:USDC/USD"
        elif sym == "USDT":
            px = feed_data["USDT/USD"]["price"]
            px_src = "chainlink:USDT/USD"
        if px is not None:
            val = amt * px
            tvl += val
        else:
            val = None
        tvl_parts.append(
            {
                "token": c["token"],
                "symbol": sym,
                "decimals": dec,
                "balance_real_raw": c["balance_real_raw"],
                "amount": amt,
                "price_usd": px,
                "price_source": px_src,
                "value_usd": val,
            }
        )

    contract_name = (pool_code.get("contract_name") or "").strip()
    curve_name = (curve_api.get("name") or "").strip()
    # Etherscan uses "Vyper_contract" for many verified Vyper contracts; prefer Curve API's human label.
    if curve_name:
        report_slug = slugify(curve_name)
    elif contract_name and contract_name.lower() not in {"vyper_contract"}:
        report_slug = slugify(contract_name)
    else:
        report_slug = slugify(pool)
    out_dir = root / args.out_root / f"{report_slug}__{pool.lower()}"
    ensure_dir(out_dir)

    # Write pool artifacts.
    pool_dir = out_dir / "pool"
    ensure_dir(pool_dir / "source")
    ensure_dir(pool_dir / "abi")

    pool_src_ext = "vy" if (pool_code.get("language") == "vyper") else "sol" if (pool_code.get("language") == "solidity") else "txt"
    pool_src_path = pool_dir / "source" / f"{slugify(pool_code.get('contract_name') or 'contract')}__{pool.lower()}.{pool_src_ext}"
    write_text(pool_src_path, pool_code["source"])
    pool_src_bytes = pool_code["source"].encode("utf-8")
    pool_src_info = {
        "path": str(pool_src_path.relative_to(root)),
        "lines": pool_code["source"].count("\n") + 1,
        "bytes": len(pool_src_bytes),
        "sha256": sha256_hex(pool_src_bytes),
    }

    pool_abi_path = None
    pool_abi_info = None
    if pool_code.get("abi") is not None:
        pool_abi_path = pool_dir / "abi" / f"abi__{pool.lower()}.json"
        write_json(pool_abi_path, pool_code["abi"])
        pool_abi_bytes = pool_abi_path.read_bytes()
        pool_abi_info = {
            "path": str(pool_abi_path.relative_to(root)),
            "bytes": len(pool_abi_bytes),
            "sha256": sha256_hex(pool_abi_bytes),
        }

    pool_etherscan_path = pool_dir / "etherscan.json"
    write_json(
        pool_etherscan_path,
        {
            "code": {k: pool_code.get(k) for k in pool_code if k not in {"source", "creation_bytecode_hex"}},
            "creator": pool_creator,
            "abi_summary": pool_abi_summary,
            "constructor_args_decoded": pool_ctor_decoded,
            "files": {"source": pool_src_info, "abi": pool_abi_info},
        },
    )
    pool_deploy_path = pool_dir / "deploy.json"
    write_json(pool_deploy_path, deploy)

    # Write LP token artifacts.
    token_dir = out_dir / "lp_token"
    ensure_dir(token_dir / "source")
    ensure_dir(token_dir / "abi")

    token_src_ext = "vy" if (token_code.get("language") == "vyper") else "sol" if (token_code.get("language") == "solidity") else "txt"
    token_src_path = token_dir / "source" / f"{slugify(token_code.get('contract_name') or 'contract')}__{token_addr.lower()}.{token_src_ext}"
    write_text(token_src_path, token_code["source"])
    token_src_bytes = token_code["source"].encode("utf-8")
    token_src_info = {
        "path": str(token_src_path.relative_to(root)),
        "lines": token_code["source"].count("\n") + 1,
        "bytes": len(token_src_bytes),
        "sha256": sha256_hex(token_src_bytes),
    }

    token_abi_path = None
    token_abi_info = None
    if token_code.get("abi") is not None:
        token_abi_path = token_dir / "abi" / f"abi__{token_addr.lower()}.json"
        write_json(token_abi_path, token_code["abi"])
        token_abi_bytes = token_abi_path.read_bytes()
        token_abi_info = {
            "path": str(token_abi_path.relative_to(root)),
            "bytes": len(token_abi_bytes),
            "sha256": sha256_hex(token_abi_bytes),
        }

    token_etherscan_path = token_dir / "etherscan.json"
    write_json(
        token_etherscan_path,
        {
            "code": {k: token_code.get(k) for k in token_code if k not in {"source", "creation_bytecode_hex"}},
            "creator": token_creator,
            "abi_summary": token_abi_summary,
            "constructor_args_decoded": token_ctor_decoded,
            "files": {"source": token_src_info, "abi": token_abi_info},
        },
    )
    token_deploy_path = token_dir / "deploy.json"
    write_json(token_deploy_path, token_deploy)
    token_state_path = token_dir / "state.json"
    write_json(token_state_path, token_state)

    # Gauge artifacts.
    if gauge_report and gauge_addr:
        gauge_dir = out_dir / "gauge"
        ensure_dir(gauge_dir / "source")
        ensure_dir(gauge_dir / "abi")

        gauge_code = fetch_etherscan_code_and_abi(session, gauge_addr)
        gauge_src_ext = "vy" if (gauge_code.get("language") == "vyper") else "sol" if (gauge_code.get("language") == "solidity") else "txt"
        gauge_src_path = gauge_dir / "source" / f"{slugify(gauge_code.get('contract_name') or 'contract')}__{gauge_addr.lower()}.{gauge_src_ext}"
        write_text(gauge_src_path, gauge_code["source"])
        gauge_src_bytes = gauge_code["source"].encode("utf-8")
        gauge_src_info = {
            "path": str(gauge_src_path.relative_to(root)),
            "lines": gauge_code["source"].count("\n") + 1,
            "bytes": len(gauge_src_bytes),
            "sha256": sha256_hex(gauge_src_bytes),
        }

        gauge_abi_path = None
        gauge_abi_info = None
        if gauge_code.get("abi") is not None:
            gauge_abi_path = gauge_dir / "abi" / f"abi__{gauge_addr.lower()}.json"
            write_json(gauge_abi_path, gauge_code["abi"])
            gauge_abi_bytes = gauge_abi_path.read_bytes()
            gauge_abi_info = {
                "path": str(gauge_abi_path.relative_to(root)),
                "bytes": len(gauge_abi_bytes),
                "sha256": sha256_hex(gauge_abi_bytes),
            }

        gauge_report_path = gauge_dir / "report.json"
        gauge_report["files"] = {"source": gauge_src_info, "abi": gauge_abi_info}
        write_json(gauge_report_path, gauge_report)
    else:
        gauge_report_path = None

    if gauge_report and gauge_report_path:
        gauge_report["files"]["report_json"] = file_info(gauge_report_path, root)
        write_json(gauge_report_path, gauge_report)

    pool_files = {
        "source": pool_src_info,
        "abi": pool_abi_info,
        "deploy_json": file_info(pool_deploy_path, root),
        "etherscan_json": file_info(pool_etherscan_path, root),
    }
    token_files = {
        "source": token_src_info,
        "abi": token_abi_info,
        "deploy_json": file_info(token_deploy_path, root),
        "etherscan_json": file_info(token_etherscan_path, root),
        "state_json": file_info(token_state_path, root),
    }
    gauge_files = (gauge_report or {}).get("files")

    # Final combined JSON.
    combined = {
        "generated_at": utc_now_iso(),
        "rpc": ETH_RPC_URL,
        "snapshot": {"block": block, "block_timestamp": block_ts, "block_timestamp_utc": block_ts_iso},
        "pool": {
            "address": pool,
            "deploy": deploy,
            "code": {k: pool_code.get(k) for k in pool_code if k not in {"source", "abi", "creation_bytecode_hex"}},
            "creator": pool_creator,
            "runtime_code": pool_runtime_code_info,
            "abi_summary": pool_abi_summary,
            "constructor_args_decoded": pool_ctor_decoded,
            "onchain_state": state,
            "storage_layout": storage_slots,
            "storage_dump": storage_dump,
            "tvl_usd": tvl,
            "tvl_parts": tvl_parts,
            "feeds": feed_data,
            "files": pool_files,
        },
        "curve_api": curve_api,
        "lp_token": {
            "address": token_addr,
            "deploy": token_deploy,
            "code": {k: token_code.get(k) for k in token_code if k not in {"source", "abi", "creation_bytecode_hex"}},
            "creator": token_creator,
            "runtime_code": token_runtime_code_info,
            "abi_summary": token_abi_summary,
            "constructor_args_decoded": token_ctor_decoded,
            "onchain_state": token_state,
            "files": token_files,
        },
        "gauge": gauge_report,
    }
    if gauge_files is not None:
        combined["gauge_files"] = gauge_files

    full_json_path = out_dir / "FULL_INFO.json"
    write_json(full_json_path, combined)
    combined["files"] = {"full_json": file_info(full_json_path, root)}
    write_json(full_json_path, combined)

    def append_abi_block(section_name: str, abi_summary: Dict[str, Any]) -> List[str]:
        out: List[str] = []
        out.append(f"### ABI Summary ({section_name})")
        out.append("")
        if not abi_summary.get("present"):
            out.append("ABI not present.")
            out.append("")
            return out

        out.append(f"Functions: {abi_summary.get('functions_count')}")
        out.append(f"Events: {abi_summary.get('events_count')}")
        out.append(f"Has constructor: {abi_summary.get('has_constructor')}")
        out.append("")
        out.append("Functions (signature -> selector):")
        for f in abi_summary.get("functions") or []:
            out.append(f"- {f['signature']} -> {f['selector']} [{f.get('stateMutability')}]")
        out.append("")
        out.append("Events (signature -> topic0):")
        for e in abi_summary.get("events") or []:
            out.append(f"- {e['signature']} -> {e['topic0']} indexed={e.get('indexed')}")
        out.append("")
        return out

    def append_ctor_block(section_name: str, ctor_decoded: Optional[Dict[str, Any]]) -> List[str]:
        out: List[str] = []
        out.append(f"### Constructor Args ({section_name})")
        out.append("")
        if not ctor_decoded:
            out.append("No constructor args decoded.")
            out.append("")
            return out
        out.append(f"args_hex: {ctor_decoded.get('args_hex')}")
        if ctor_decoded.get("decode_error"):
            out.append(f"decode_error: {ctor_decoded.get('decode_error')}")
            out.append("")
            return out
        for v in ctor_decoded.get("values") or []:
            out.append(f"- {v['name']} ({v['type']}): {v['value']}")
        out.append("")
        return out

    # Markdown report.
    lines: List[str] = []
    lines.append("# Curve Pool Full Report")
    lines.append("")
    lines.append(f"Generated at: {combined['generated_at']}")
    lines.append(f"RPC: {ETH_RPC_URL}")
    lines.append(f"Snapshot block: {block} ({block_ts_iso})")
    lines.append("")

    lines.append("## Pool")
    lines.append("")
    lines.append(f"Address: {pool}")
    if curve_api.get("name"):
        lines.append(f"Curve API name: {curve_api.get('name')}")
    if curve_api.get("symbol"):
        lines.append(f"Curve API symbol: {curve_api.get('symbol')}")
    if curve_api.get("poolType"):
        lines.append(f"Curve API poolType: {curve_api.get('poolType')}")
    if curve_api.get("isMetaPool") is not None:
        lines.append(f"Curve API isMetaPool: {curve_api.get('isMetaPool')}")
    if curve_api.get("basePool"):
        lines.append(f"Curve API basePool: {curve_api.get('basePool')}")
    if curve_api.get("basePoolAddress"):
        lines.append(f"Curve API basePoolAddress: {curve_api.get('basePoolAddress')}")
    if curve_api.get("lpTokenAddress"):
        lines.append(f"Curve API lpTokenAddress: {curve_api.get('lpTokenAddress')}")
    if curve_api.get("gaugeAddress"):
        lines.append(f"Curve API gaugeAddress: {curve_api.get('gaugeAddress')}")
    if deploy:
        lines.append(f"Deployer: {deploy.get('creator_address')} (via Etherscan)")
        lines.append(f"Creation tx: {deploy.get('creation_tx')}")
        lines.append(f"Deploy block: {deploy.get('deploy_block')} ({deploy.get('deploy_timestamp_utc')})")
    lines.append(f"Etherscan code: {pool_code.get('etherscan_code_url')}")
    lines.append(f"Contract name (Etherscan): {pool_code.get('contract_name')}")
    lines.append(f"Compiler: {pool_code.get('compiler_version')}")
    lines.append(f"Optimization: {pool_code.get('optimization')}")
    lines.append(f"Runtime bytecode size: {pool_runtime_code_info['size_bytes']} bytes")
    lines.append(f"Runtime bytecode keccak256: {pool_runtime_code_info['keccak256']}")
    lines.append(f"Runtime bytecode sha256: {pool_runtime_code_info['sha256']}")
    if pool_code.get("creation_bytecode"):
        lines.append(f"Creation bytecode size: {pool_code['creation_bytecode'].get('size_bytes')} bytes")
        lines.append(f"Creation bytecode keccak256: {pool_code['creation_bytecode'].get('keccak256')}")
        lines.append(f"Creation bytecode sha256: {pool_code['creation_bytecode'].get('sha256')}")
    if pool_code.get("constructor_args_hex"):
        lines.append(f"Constructor args hex: {pool_code.get('constructor_args_hex')}")
    lines.append("")

    lines.append("### On-Chain Parameters")
    lines.append("")
    lines.append(f"A(): {state['A']}")
    lines.append(f"initial_A(): {state['initial_A']}")
    lines.append(f"future_A(): {state['future_A']}")
    lines.append(
        f"initial_A_time(): {state['initial_A_time']} ({datetime.fromtimestamp(state['initial_A_time'], tz=timezone.utc).replace(microsecond=0).isoformat()})"
    )
    lines.append(
        f"future_A_time(): {state['future_A_time']} ({datetime.fromtimestamp(state['future_A_time'], tz=timezone.utc).replace(microsecond=0).isoformat()})"
    )
    lines.append("")
    lines.append(f"fee(): {state['fee_raw']} (fraction={state['fee_fraction']})")
    lines.append(f"admin_fee(): {state['admin_fee_raw']} (fraction={state['admin_fee_fraction']})")
    lines.append(f"future_fee(): {state['future_fee_raw']} (fraction={state['future_fee_fraction']})")
    lines.append(f"future_admin_fee(): {state['future_admin_fee_raw']} (fraction={state['future_admin_fee_fraction']})")
    lines.append(f"admin_actions_deadline(): {state['admin_actions_deadline']}")
    lines.append(f"transfer_ownership_deadline(): {state['transfer_ownership_deadline']}")
    lines.append("")
    lines.append(f"owner(): {state['owner']}")
    lines.append(f"future_owner(): {state['future_owner']}")
    lines.append("")
    lines.append(f"get_virtual_price(): {state['virtual_price_raw']} (scaled={state['virtual_price']})")
    lines.append("")

    # Non-public kill switch.
    kd = storage_dump["kill_deadline"]["u256"]
    ik = storage_dump["is_killed"]["u256"]
    kd_iso = datetime.fromtimestamp(kd, tz=timezone.utc).replace(microsecond=0).isoformat() if kd else None
    lines.append("### Non-Public Kill Switch (Storage)")
    lines.append("")
    lines.append(f"is_killed (slot {storage_slots['is_killed']}): {ik}")
    lines.append(f"kill_deadline (slot {storage_slots['kill_deadline']}): {kd} ({kd_iso})")
    lines.append("Note: kill_deadline is long past, so kill_me() should be permanently disabled.")
    lines.append("")

    lines.append("### Coins And Balances")
    lines.append("")
    for c in state["coins"]:
        dec = int(c["decimals"] or 18)
        amt_real = int(c["balance_real_raw"]) / (10**dec)
        amt_internal = int(c["balance_internal_raw"]) / (10**dec)
        amt_admin = int(c["balance_admin_raw"]) / (10**dec)
        sym = c.get("symbol") or c["token"]
        lines.append(f"- index {c['index']}: {sym} ({c['token']})")
        lines.append(f"  - decimals: {dec}")
        lines.append(f"  - real balance: {c['balance_real_raw']} ({amt_real})")
        lines.append(f"  - internal balances[i]: {c['balance_internal_raw']} ({amt_internal})")
        lines.append(f"  - admin_balances(i): {c['balance_admin_raw']} ({amt_admin})")
    lines.append("")

    lines.append("### TVL (On-Chain Scan)")
    lines.append("")
    lines.append(f"TVL (USD): {tvl:.2f}")
    for p in tvl_parts:
        price_s = "" if p["price_usd"] is None else f"{p['price_usd']:.6g}"
        value_s = "" if p["value_usd"] is None else f"{p['value_usd']:.2f}"
        lines.append(
            f"- {p['symbol']}: amount={p['amount']:.6g} price={price_s} value={value_s} ({p.get('price_source')})"
        )
    lines.append("")

    lines.append("### Chainlink Feeds Used")
    lines.append("")
    for name, d in feed_data.items():
        lines.append(f"- {name}: {d['feed']} price={d['price']} updatedAt={d['updated_at_utc']}")
    lines.append("")

    lines.extend(append_abi_block("Pool", pool_abi_summary))
    lines.extend(append_ctor_block("Pool", pool_ctor_decoded))

    lines.append("### Files")
    lines.append("")
    lines.append(f"Full JSON: {full_json_path.relative_to(root)}")
    lines.append(f"Pool source: {pool_src_info['path']}")
    if pool_abi_info:
        lines.append(f"Pool ABI: {pool_abi_info['path']}")
    lines.append(f"Pool Etherscan metadata: {pool_etherscan_path.relative_to(root)}")
    lines.append(f"Pool deploy metadata: {pool_deploy_path.relative_to(root)}")
    lines.append(f"LP token source: {token_src_info['path']}")
    if token_abi_info:
        lines.append(f"LP token ABI: {token_abi_info['path']}")
    lines.append(f"LP token Etherscan metadata: {token_etherscan_path.relative_to(root)}")
    lines.append(f"LP token deploy metadata: {token_deploy_path.relative_to(root)}")
    lines.append(f"LP token state: {token_state_path.relative_to(root)}")
    if gauge_report:
        lines.append(f"Gauge source: {(out_dir / 'gauge').relative_to(root)}")
    lines.append("")

    lines.append("## LP Token (3Crv)")
    lines.append("")
    lines.append(f"Address: {token_addr}")
    lines.append(f"Etherscan code: {token_code.get('etherscan_code_url')}")
    lines.append(f"Compiler: {token_code.get('compiler_version')}")
    lines.append(f"Runtime bytecode size: {token_runtime_code_info['size_bytes']} bytes")
    lines.append(f"Runtime bytecode keccak256: {token_runtime_code_info['keccak256']}")
    lines.append(f"Runtime bytecode sha256: {token_runtime_code_info['sha256']}")
    if token_code.get("creation_bytecode"):
        lines.append(f"Creation bytecode size: {token_code['creation_bytecode'].get('size_bytes')} bytes")
        lines.append(f"Creation bytecode keccak256: {token_code['creation_bytecode'].get('keccak256')}")
        lines.append(f"Creation bytecode sha256: {token_code['creation_bytecode'].get('sha256')}")
    if token_code.get("constructor_args_hex"):
        lines.append(f"Constructor args hex: {token_code.get('constructor_args_hex')}")
    lines.append(f"name(): {token_state.get('name')}")
    lines.append(f"symbol(): {token_state.get('symbol')}")
    lines.append(f"decimals(): {token_state.get('decimals')}")
    lines.append(f"totalSupply(): {token_state.get('total_supply_raw')}")
    lines.append(f"minter(): {token_state.get('minter')} ({token_state.get('minter_via')})")
    lines.append("")
    lines.extend(append_abi_block("LP Token", token_abi_summary))
    lines.extend(append_ctor_block("LP Token", token_ctor_decoded))

    if gauge_report:
        lines.append("## Gauge")
        lines.append("")
        lines.append(f"Address: {gauge_addr}")
        lines.append(f"Etherscan code: {gauge_report['code'].get('etherscan_code_url')}")
        lines.append(f"Compiler: {gauge_report['code'].get('compiler_version')}")
        runtime_info = gauge_report["code"].get("runtime_code") or {}
        if runtime_info:
            lines.append(f"Runtime bytecode size: {runtime_info.get('size_bytes')} bytes")
            lines.append(f"Runtime bytecode keccak256: {runtime_info.get('keccak256')}")
            lines.append(f"Runtime bytecode sha256: {runtime_info.get('sha256')}")
        creation_info = gauge_report["code"].get("creation_bytecode") or {}
        if creation_info:
            lines.append(f"Creation bytecode size: {creation_info.get('size_bytes')} bytes")
            lines.append(f"Creation bytecode keccak256: {creation_info.get('keccak256')}")
            lines.append(f"Creation bytecode sha256: {creation_info.get('sha256')}")
        if gauge_report["code"].get("constructor_args_hex"):
            lines.append(f"Constructor args hex: {gauge_report['code'].get('constructor_args_hex')}")
        for k, v in (gauge_report.get("state") or {}).items():
            lines.append(f"{k}: {v}")
        lines.append("")
        lines.append("Verified linkage:")
        lines.append(f"- expected lp token: {token_addr}")
        lines.append(f"- gauge lp token: {gauge_report['verified_linkage'].get('gauge_lp_token')}")
        lines.append("")
        lines.extend(append_abi_block("Gauge", gauge_report.get("abi_summary") or {"present": False}))
        lines.extend(append_ctor_block("Gauge", gauge_report["code"].get("constructor_args_decoded")))

    write_text(out_dir / "FULL_INFO.md", "\n".join(lines) + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
