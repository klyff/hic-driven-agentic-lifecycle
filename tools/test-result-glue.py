#!/usr/bin/env python3
"""
test-result-glue.py
HIC Law Tool: Consolidates isolated per-test logs from a common temp directory
against the transient TEST_SURFACE.md declaration and produces a deduplicated
payload for the Summary Agent.

Standard library only. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


CLASS_HEADING_RE = re.compile(r"^###\s+`?([A-Za-z0-9_$.-]+)`?(?:\s+\(.*\))?\s*$")
METHOD_LINE_RE = re.compile(r"^\s{0,2}-\s+`?([A-Za-z0-9_$.-]+)(?:\([^)]*\))?`?\s*$")
TEST_ITEM_RE = re.compile(r"^\s{2,4}(\d+)\.\s+`?([A-Za-z0-9_$.:-]+)`?\s*$")
NESTED_TEST_RE = re.compile(r"^\s{5,}(\d+\.|[-*])\s+(.+)$")


@dataclass
class SurfaceItem:
    class_name: str
    method_name: str
    order: int
    test_name: str

    @property
    def canonical_stem(self) -> str:
        return f"{sanitize(self.class_name)}__{sanitize(self.method_name)}__{self.order}"

    @property
    def named_stem(self) -> str:
        return f"{sanitize(self.class_name)}__{sanitize(self.method_name)}__{sanitize(self.test_name)}"

    @property
    def display_id(self) -> str:
        return f"{self.class_name}.{self.method_name} (#{self.order} {self.test_name})"


@dataclass
class TestOutcome:
    target: str
    status: str  # "Success" | "Fail"
    cached: bool = False
    reason: Optional[str] = None
    log_file: Optional[str] = None
    source: str = "surface"  # "surface" | "external_chain" | "extra_log"


def sanitize(token: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", token).strip("_")


def parse_test_surface(surface_path: Path) -> Tuple[List[SurfaceItem], List[str]]:
    if not surface_path.exists():
        raise FileNotFoundError(f"TEST_SURFACE.md not found: {surface_path}")

    items: List[SurfaceItem] = []
    violations: List[str] = []

    current_class: Optional[str] = None
    current_method: Optional[str] = None
    in_surface_section = False

    for lineno, raw_line in enumerate(surface_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.rstrip()

        if line.startswith("## "):
            in_surface_section = "Surface Map" in line
            current_class = None
            current_method = None
            continue

        if not in_surface_section:
            continue

        class_match = CLASS_HEADING_RE.match(line)
        if class_match:
            current_class = class_match.group(1)
            current_method = None
            continue

        if current_class:
            method_match = METHOD_LINE_RE.match(line)
            if method_match:
                current_method = method_match.group(1)
                continue

        if current_class and current_method:
            nested_match = NESTED_TEST_RE.match(line)
            if nested_match:
                violations.append(
                    f"Line {lineno}: Nested or interdependent test detected under "
                    f"{current_class}.{current_method} ('{nested_match.group(2)}'). Violates Art. 2."
                )
                continue

            test_match = TEST_ITEM_RE.match(line)
            if test_match:
                order = int(test_match.group(1))
                test_name = test_match.group(2)
                items.append(
                    SurfaceItem(
                        class_name=current_class,
                        method_name=current_method,
                        order=order,
                        test_name=test_name,
                    )
                )

    return items, violations


def parse_log_file(log_path: Path) -> Tuple[str, bool, Optional[str]]:
    try:
        raw_lines = [ln.strip() for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    except OSError as exc:
        return "Fail", False, f"Unreadable log file ({exc})"

    if not raw_lines:
        return "Fail", False, "Empty log file (expected Success or Fail)"

    first = raw_lines[0]
    if first == "Success":
        return "Success", False, None
    if first == "Success (cached)":
        return "Success", True, None

    if first == "Fail":
        reason: Optional[str] = None
        for ln in raw_lines[1:]:
            if ln.startswith("Reason:"):
                reason = ln[len("Reason:"):].strip()
                break
        if not reason:
            return "Fail", False, "Log reported Fail without mandatory 'Reason:' line"
        return "Fail", False, reason

    return "Fail", False, f"Invalid log contract first line '{first}' (expected Success or Fail)"


def glue_results(surface_path: Optional[Path], log_dir: Path) -> Dict:
    if not log_dir.exists() or not log_dir.is_dir():
        raise FileNotFoundError(f"Log directory not found: {log_dir}")

    surface_items: List[SurfaceItem] = []
    violations: List[str] = []

    if surface_path is not None:
        surface_items, violations = parse_test_surface(surface_path)

    log_files: Dict[str, Path] = {p.stem: p for p in sorted(log_dir.glob("*.log"))}
    consumed_stems = set()
    outcomes: List[TestOutcome] = []

    for item in surface_items:
        matched_path: Optional[Path] = None
        for candidate in (item.canonical_stem, item.named_stem):
            if candidate in log_files:
                matched_path = log_files[candidate]
                consumed_stems.add(candidate)
                break

        if matched_path is None:
            outcomes.append(
                TestOutcome(
                    target=item.display_id,
                    status="Fail",
                    reason="Missing log file (worker aborted or crashed before reporting)",
                    source="surface",
                )
            )
            continue

        status, cached, reason = parse_log_file(matched_path)
        outcomes.append(
            TestOutcome(
                target=item.display_id,
                status=status,
                cached=cached,
                reason=reason,
                log_file=str(matched_path),
                source="surface",
            )
        )

    for stem, extra_path in log_files.items():
        if stem in consumed_stems:
            continue
        status, cached, reason = parse_log_file(extra_path)
        source = "external_chain" if stem.startswith("ExternalChain__") else "extra_log"
        outcomes.append(
            TestOutcome(
                target=stem,
                status=status,
                cached=cached,
                reason=reason,
                log_file=str(extra_path),
                source=source,
            )
        )

    total = len(outcomes) + len(violations)
    success_count = sum(1 for o in outcomes if o.status == "Success")
    cached_count = sum(1 for o in outcomes if o.cached)
    fail_outcomes = [o for o in outcomes if o.status == "Fail"]
    fail_count = len(fail_outcomes) + len(violations)

    grouped_failures: Dict[str, List[str]] = defaultdict(list)
    for o in fail_outcomes:
        grouped_failures[o.reason or "Unknown reason"].append(o.target)
    for v in violations:
        grouped_failures[v].append("TEST_SURFACE.md")

    deduplicated_failures = [
        {"reason": reason, "count": len(targets), "targets": targets}
        for reason, targets in sorted(grouped_failures.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    next_phase = "Closure" if fail_count == 0 and total > 0 else ("Fix" if fail_count > 0 else "NoTestsExecuted")

    return {
        "counters": {
            "total": total,
            "success": success_count,
            "cached": cached_count,
            "fail": fail_count,
        },
        "recommended_next_phase": next_phase,
        "surface_violations": violations,
        "deduplicated_failures": deduplicated_failures,
        "outcomes": [asdict(o) for o in outcomes],
    }


def render_markdown(report: Dict) -> str:
    c = report["counters"]
    lines: List[str] = [
        "# Glued Test Surface Report",
        "",
        f"- **Counters:** Total: {c['total']} | Success: {c['success']} (Cached: {c['cached']}) | Fail: {c['fail']}",
        f"- **Recommended Phase:** `{report['recommended_next_phase']}`",
        "",
    ]

    if report["deduplicated_failures"]:
        lines.append("## Failures (Deduplicated by Reason)")
        for idx, item in enumerate(report["deduplicated_failures"], start=1):
            lines.append(f"{idx}. **[{item['count']}x Fail]** `Reason:` {item['reason']}")
            for t in item["targets"]:
                lines.append(f"   - `{t}`")
        lines.append("")

    successes = [o for o in report["outcomes"] if o["status"] == "Success"]
    if successes:
        lines.append("## Passed Units")
        for o in successes:
            suffix = " (cached)" if o["cached"] else ""
            lines.append(f"- `{o['target']}`: Success{suffix}")
        lines.append("")

    if c["total"] == 0:
        lines.append("No tests were found in TEST_SURFACE.md or log directory.")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Glue isolated test execution logs against TEST_SURFACE.md for the Summary Agent."
    )
    parser.add_argument("--log-dir", required=True, type=Path, help="Common temporary directory containing .log files")
    parser.add_argument("--surface", type=Path, default=None, help="Path to transient TEST_SURFACE.md")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format")
    parser.add_argument("--out", type=Path, default=None, help="Optional output file path")
    parser.add_argument(
        "--always-zero",
        action="store_true",
        help="Exit 0 even when failures exist (useful when Summary Agent handles triage)",
    )
    args = parser.parse_args()

    try:
        report = glue_results(args.surface, args.log_dir)
    except FileNotFoundError as exc:
        print(f"Fail\nReason: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, indent=2) if args.format == "json" else render_markdown(report)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
    else:
        print(rendered)

    if args.always_zero:
        return 0
    return 0 if report["counters"]["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
