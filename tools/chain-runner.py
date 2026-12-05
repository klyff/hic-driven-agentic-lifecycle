#!/usr/bin/env python3
"""
chain-runner.py
HIC Law Tool (Art. 5): External unitary chaining runner executed outside
Maven, pure Python test runners, or React/Node test suites.

Enforces:
1. Relevance Gate: refuses to run unless the spec explicitly confirms the
   chain directly touches the Spec implementation.
2. Max 3 Actors Rule: hard-rejects any chain with more than 3 actors.
3. Unitary Chaining: executes each actor sequentially, piping Actor N stdout
   into Actor N+1 stdin (and HIC_PREV_OUTPUT), and writes a strict binary
   log (Success / Fail + Reason:) into the common temp log directory.

Standard library only. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


MAX_ACTORS = 3


def sanitize(token: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", token).strip("_") or "chain"


def write_binary_log(log_dir: Optional[Path], chain_name: str, success: bool, reason: Optional[str] = None) -> Optional[Path]:
    if log_dir is None:
        return None
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"ExternalChain__{sanitize(chain_name)}__1.log"
    if success:
        log_path.write_text("Success\n", encoding="utf-8")
    else:
        clean_reason = (reason or "Unknown failure").replace("\n", " ").strip()
        log_path.write_text(f"Fail\nReason: {clean_reason}\n", encoding="utf-8")
    return log_path


def validate_actor_output(actor_name: str, stdout: str, actor: Dict[str, Any]) -> Optional[str]:
    expect_contains = actor.get("expect_contains")
    if expect_contains and expect_contains not in stdout:
        return f"Actor '{actor_name}' output missing expected text '{expect_contains}'"

    expect_json_keys = actor.get("expect_json_keys")
    if expect_json_keys:
        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError as exc:
            return f"Actor '{actor_name}' expected JSON output but failed to parse ({exc})"
        if not isinstance(payload, dict):
            return f"Actor '{actor_name}' JSON output must be an object to check keys"
        missing = [k for k in expect_json_keys if k not in payload]
        if missing:
            return f"Actor '{actor_name}' JSON output missing keys: {', '.join(missing)}"

    return None


def run_chain(spec: Dict[str, Any], log_dir: Optional[Path]) -> int:
    chain_name = str(spec.get("name") or "unnamed_chain")

    # Gate 1: Relevance check (Art. 5, paragraph 4)
    touches_impl = spec.get("touches_implementation")
    touched_target = str(spec.get("implementation_target") or "").strip()
    if touches_impl is not True or not touched_target:
        reason = (
            "Gate blocked (Art. 5): chain does not declare touches_implementation=true "
            "and a concrete implementation_target; must not be written or executed"
        )
        write_binary_log(log_dir, chain_name, False, reason)
        print(f"Fail\nReason: {reason}")
        return 1

    actors: List[Dict[str, Any]] = spec.get("actors") or []
    if not isinstance(actors, list) or len(actors) == 0:
        reason = "Invalid chain spec: 'actors' must be a non-empty list (1 to 3 actors)"
        write_binary_log(log_dir, chain_name, False, reason)
        print(f"Fail\nReason: {reason}")
        return 1

    # Gate 2: Max 3 actors (Art. 5, paragraph 3)
    if len(actors) > MAX_ACTORS:
        reason = f"Gate blocked (Art. 5): chain defines {len(actors)} actors, exceeding max limit of {MAX_ACTORS}"
        write_binary_log(log_dir, chain_name, False, reason)
        print(f"Fail\nReason: {reason}")
        return 1

    prev_output: str = str(spec.get("initial_input") or "")

    for idx, actor in enumerate(actors, start=1):
        actor_name = str(actor.get("name") or f"Actor{idx}")
        command = actor.get("command")
        if not command or not isinstance(command, list):
            reason = f"Actor '{actor_name}' missing 'command' array"
            write_binary_log(log_dir, chain_name, False, reason)
            print(f"Fail\nReason: {reason}")
            return 1

        timeout_ms = int(actor.get("timeout_ms") or 2000)
        timeout_sec = max(0.05, timeout_ms / 1000.0)

        env = os.environ.copy()
        env["HIC_PREV_OUTPUT"] = prev_output
        env["HIC_ACTOR_INDEX"] = str(idx)
        env["HIC_IMPLEMENTATION_TARGET"] = touched_target

        try:
            proc = subprocess.run(
                command,
                input=prev_output,
                text=True,
                capture_output=True,
                timeout=timeout_sec,
                env=env,
            )
        except subprocess.TimeoutExpired:
            reason = f"Actor '{actor_name}' timed out after {timeout_ms}ms (possible I/O leak)"
            write_binary_log(log_dir, chain_name, False, reason)
            print(f"Fail\nReason: {reason}")
            return 1
        except OSError as exc:
            reason = f"Actor '{actor_name}' failed to launch: {exc}"
            write_binary_log(log_dir, chain_name, False, reason)
            print(f"Fail\nReason: {reason}")
            return 1

        if proc.returncode != 0:
            err_tail = (proc.stderr or proc.stdout or "").strip().splitlines()
            detail = err_tail[-1] if err_tail else f"exit code {proc.returncode}"
            reason = f"Actor '{actor_name}' failed (exit {proc.returncode}): {detail}"
            write_binary_log(log_dir, chain_name, False, reason)
            print(f"Fail\nReason: {reason}")
            return 1

        validation_err = validate_actor_output(actor_name, proc.stdout, actor)
        if validation_err:
            write_binary_log(log_dir, chain_name, False, validation_err)
            print(f"Fail\nReason: {validation_err}")
            return 1

        prev_output = proc.stdout

    write_binary_log(log_dir, chain_name, True)
    print("Success")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="External unitary chaining tool (max 3 actors) compliant with HIC Law Art. 5."
    )
    parser.add_argument("--spec", required=True, type=Path, help="Path to JSON chain specification file")
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=None,
        help="Common temp log directory to write ExternalChain__<name>__1.log",
    )
    args = parser.parse_args()

    if not args.spec.exists():
        print(f"Fail\nReason: Chain spec file not found: {args.spec}")
        return 2

    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Fail\nReason: Invalid chain spec JSON: {exc}")
        return 2

    return run_chain(spec, args.log_dir)


if __name__ == "__main__":
    raise SystemExit(main())
