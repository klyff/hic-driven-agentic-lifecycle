#!/usr/bin/env python3
"""
run_surface.py
HIC Law runner (Arts. 6 and 7): executes the atomic tests declared in the
transient TEST_SURFACE.md in parallel, one isolated worker per test, and writes
one strict log per test into the common temp directory.

Log contract (read later by tools/test-result-glue.py):
  <Class>__<Method>__<Order>.log  ->  "Success"
                                      or "Fail" + newline + "Reason: <one line>"

Rules enforced here:
  - Build Gate must be PASSED in TEST_SURFACE.md before any test runs (Art. 6.2).
  - The log directory is cleaned before the run (Art. 7.1).
  - Every failure is isolated the instant it happens; only the simple counters
    total, success and fail are tracked (Art. 6.4).
  - Each unit has a short timeout (default 500 ms) to kill I/O or network leaks.
  - A surface with nested or interdependent tests is refused (Art. 2.4).

The runner command is a template, because how to run one atomic test depends on
the project. Placeholders: {class} {method} {test} {order}. Exit code 0 of the
command means Success, anything else is Fail.

Examples:
  python3 scripts/run_surface.py --surface TEST_SURFACE.md \\
      --log-dir /tmp/spec-test-run-SPEC-204 \\
      --cmd "mvn -q -o surefire:test -Dtest={class}#{test}"
  python3 scripts/run_surface.py --surface TEST_SURFACE.md \\
      --log-dir /tmp/spec-test-run-SPEC-204 --timeout-ms 5000 \\
      --cmd "npx vitest run {class} -t {test}"

Standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import shlex
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional, Tuple

DEFAULT_TIMEOUT_MS = 500
MAX_WORKERS_DEFAULT = 64
BUILD_GATE_RE = re.compile(r"\*\*Build Gate:\*\*\s*`?PASSED\b", re.IGNORECASE)
SAFE_LOG_DIR_PREFIX = "spec-test-run-"


def load_glue(root: Path):
    glue_path = root / "tools" / "test-result-glue.py"
    spec = importlib.util.spec_from_file_location("test_result_glue", glue_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {glue_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def one_line(text: str, limit: int = 300) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def run_one(item, template: str, timeout_ms: int, log_dir: Path) -> Tuple[str, str, Optional[str]]:
    """Run one atomic test. Returns (display_id, status, reason)."""
    values = {
        "{class}": item.class_name,
        "{method}": item.method_name,
        "{test}": item.test_name,
        "{order}": str(item.order),
    }
    argv = []
    for part in shlex.split(template):
        for placeholder, value in values.items():
            part = part.replace(placeholder, value)
        argv.append(part)
    log_path = log_dir / f"{item.canonical_stem}.log"
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=max(0.05, timeout_ms / 1000.0))
    except subprocess.TimeoutExpired:
        reason = f"Timeout (>{timeout_ms}ms) - suspected I/O or external dependency leak"
        log_path.write_text(f"Fail\nReason: {reason}\n", encoding="utf-8")
        return item.display_id, "Fail", reason
    except OSError as exc:
        reason = f"Runner command failed to launch: {one_line(str(exc))}"
        log_path.write_text(f"Fail\nReason: {reason}\n", encoding="utf-8")
        return item.display_id, "Fail", reason

    if proc.returncode == 0:
        log_path.write_text("Success\n", encoding="utf-8")
        return item.display_id, "Success", None

    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    detail = one_line(tail[-1]) if tail else f"exit code {proc.returncode}"
    reason = f"exit {proc.returncode}: {detail}"
    log_path.write_text(f"Fail\nReason: {reason}\n", encoding="utf-8")
    return item.display_id, "Fail", reason


def prepare_log_dir(log_dir: Path) -> None:
    if not log_dir.name.startswith(SAFE_LOG_DIR_PREFIX):
        raise ValueError(f"Log directory name must start with '{SAFE_LOG_DIR_PREFIX}' (Art. 7.1), got '{log_dir.name}'")
    if log_dir.exists():
        shutil.rmtree(log_dir)
    log_dir.mkdir(parents=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the HIC Law test surface in parallel, one isolated worker per test.")
    parser.add_argument("--surface", required=True, type=Path, help="Transient TEST_SURFACE.md")
    parser.add_argument("--log-dir", required=True, type=Path, help="Common temp dir, e.g. /tmp/spec-test-run-<run_id>")
    parser.add_argument("--cmd", required=True, help="Runner template with {class} {method} {test} {order}")
    parser.add_argument("--timeout-ms", type=int, default=DEFAULT_TIMEOUT_MS, help="Per unit timeout (default 500)")
    parser.add_argument("--workers", type=int, default=0, help=f"Max parallel workers (default: one per test, up to {MAX_WORKERS_DEFAULT})")
    parser.add_argument("--only-class", default=None, help="Run only the tests of this class (Red phase on targeted tests)")
    parser.add_argument("--skip-build-gate", action="store_true", help="Red phase only: allow running before Build Gate is PASSED")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    glue = load_glue(root)

    if not args.surface.exists():
        print(f"Fail\nReason: TEST_SURFACE.md not found: {args.surface}", file=sys.stderr)
        return 2

    if not args.skip_build_gate and not BUILD_GATE_RE.search(args.surface.read_text(encoding="utf-8")):
        print("Fail\nReason: Build Gate is not PASSED in TEST_SURFACE.md (Art. 6.2: run the standalone build first)", file=sys.stderr)
        return 2

    items, violations = glue.parse_test_surface(args.surface)
    if violations:
        for v in violations:
            print(f"Fail\nReason: {v}", file=sys.stderr)
        return 2
    if args.only_class:
        items = [i for i in items if i.class_name == args.only_class]
    if not items:
        print("Fail\nReason: No tests found in the Surface Map", file=sys.stderr)
        return 2

    try:
        prepare_log_dir(args.log_dir)
    except ValueError as exc:
        print(f"Fail\nReason: {exc}", file=sys.stderr)
        return 2

    total, success, fail = len(items), 0, 0
    workers = args.workers if args.workers > 0 else min(total, MAX_WORKERS_DEFAULT)
    print(f"Running {total} atomic tests with {workers} workers, timeout {args.timeout_ms}ms each")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_one, item, args.cmd, args.timeout_ms, args.log_dir) for item in items]
        for future in as_completed(futures):
            display_id, status, reason = future.result()
            if status == "Success":
                success += 1
                print(f"[total={total} success={success} fail={fail}] Success {display_id}")
            else:
                fail += 1
                print(f"[total={total} success={success} fail={fail}] Fail {display_id} - Reason: {reason}")

    print(f"Done: total={total} success={success} fail={fail}")
    print(f"Next: python3 tools/test-result-glue.py --surface {args.surface} --log-dir {args.log_dir} --format json --out summary-input.json")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
