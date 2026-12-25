"""Reproducible validation harness for Swynex VLSI Task 01 (Digital Controller).

Reads unmodified input files from inputs/, validates the controller logic and
edge-case handling, and writes all derived outputs and raw evidence logs to
outputs/. Uses Python standard library only.
"""

from __future__ import annotations

import csv
import hashlib
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

from controller import (
    ConstraintViolationError,
    DigitalController,
    MissingInputError,
    validate_and_evaluate_row,
)

ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = ROOT / "inputs"
OUTPUTS_DIR = ROOT / "outputs"

PRACTICE_DATA = INPUTS_DIR / "practice-data.csv"
DATA_DICTIONARY = INPUTS_DIR / "data-dictionary.csv"
VALIDATION_TEMPLATE = INPUTS_DIR / "validation-template.csv"
SYNTHETIC_EDGE_CASES = INPUTS_DIR / "synthetic-edge-cases.csv"

OUT_TRUTH_TABLE = OUTPUTS_DIR / "truth-table.csv"
OUT_CLOCK_TRACE = OUTPUTS_DIR / "clock-reset-trace.csv"
OUT_VALIDATION_RESULTS = OUTPUTS_DIR / "validation-results.csv"
OUT_VALIDATION_LOG = OUTPUTS_DIR / "validation-log.txt"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv_rows(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        print(msg)
        log_lines.append(msg)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    log("=== Swynex VLSI Design Internship — Task 01 Validation Run ===")
    log(f"Timestamp (UTC): {timestamp}")
    log(f"Python: {platform.python_version()} ({platform.platform()})")
    log("")

    # 1. Record input file fingerprints before reading/evaluating
    log("[1] Supplied & synthetic input integrity (SHA-256)")
    input_files = [PRACTICE_DATA, DATA_DICTIONARY, VALIDATION_TEMPLATE, SYNTHETIC_EDGE_CASES]
    pre_hashes = {}
    for p in input_files:
        h = sha256_file(p)
        pre_hashes[p.name] = h
        log(f"  - {p.relative_to(ROOT).as_posix()}: {h}")
    log("")

    # 2. Load supplied data and synthetic edge cases
    practice_rows = read_csv_rows(PRACTICE_DATA)
    edge_rows = {row["case_id"]: row for row in read_csv_rows(SYNTHETIC_EDGE_CASES)}
    log(f"[2] Loaded practice-data.csv: {len(practice_rows)} rows")
    log(f"    Loaded synthetic-edge-cases.csv: {len(edge_rows)} rows")
    log("")

    # 3. Exhaustive truth table evaluation (T01-T16)
    truth_results: list[dict[str, object]] = []
    for raw in practice_rows:
        truth_results.append(validate_and_evaluate_row(raw))

    truth_fields = [
        "case_id",
        "reset",
        "enable",
        "input_a",
        "input_b",
        "expected_output",
        "observed_output",
        "match_status",
        "rule_applied",
    ]
    write_csv_rows(OUT_TRUTH_TABLE, truth_fields, truth_results)
    log(f"[3] Wrote {OUT_TRUTH_TABLE.relative_to(ROOT).as_posix()} ({len(truth_results)} rows)")
    mismatches = [r for r in truth_results if r["match_status"] != "PASS"]
    ones = [r["case_id"] for r in truth_results if r["observed_output"] == 1]
    log(f"    Matches: {len(truth_results) - len(mismatches)}/{len(truth_results)} | Output=1 cases: {ones}")
    log("")

    # 4. Synchronous rising-edge clock/reset simulation trace
    controller = DigitalController(output_q=0, cycle=0)
    stimulus = [
        ("C01_reset_idle", 1, 0, 0, 0, 0),
        ("C02_reset_dominance", 1, 1, 1, 1, 0),
        ("C03_release_disabled", 0, 0, 1, 1, 0),
        ("C04_enabled_partial_a", 0, 1, 1, 0, 0),
        ("C05_enabled_partial_b", 0, 1, 0, 1, 0),
        ("C06_enabled_both_high", 0, 1, 1, 1, 1),
        ("C07_mid_run_reset", 1, 1, 1, 1, 0),
        ("C08_post_reset_high", 0, 1, 1, 1, 1),
    ]
    trace_rows: list[dict[str, object]] = []
    trace_failures = []
    for label, r, e, a, b, exp_q in stimulus:
        step = controller.posedge_clk(r, e, a, b, label=label)
        step["expected_q"] = exp_q
        step["match_status"] = "PASS" if step["next_q"] == exp_q else "FAIL"
        if step["match_status"] != "PASS":
            trace_failures.append(label)
        trace_rows.append(step)

    trace_fields = [
        "cycle",
        "vector_label",
        "reset",
        "enable",
        "input_a",
        "input_b",
        "prev_q",
        "expected_q",
        "next_q",
        "match_status",
        "rule_applied",
    ]
    write_csv_rows(OUT_CLOCK_TRACE, trace_fields, trace_rows)
    log(f"[4] Wrote {OUT_CLOCK_TRACE.relative_to(ROOT).as_posix()} ({len(trace_rows)} cycles)")
    log(f"    Clock/reset sequence matches: {len(trace_rows) - len(trace_failures)}/{len(trace_rows)}")
    log("")

    # 5. Build validation results table (matching validation-template.csv schema)
    results_by_id = {r["case_id"]: r for r in truth_results}
    validation_rows: list[dict[str, object]] = []

    def add_validation(test_id: str, test_case: str, expected: str, observed: str, passed: bool, evidence: str) -> None:
        status = "PASS" if passed else "FAIL"
        validation_rows.append({
            "test_id": test_id,
            "test_case": test_case,
            "expected": expected,
            "observed": observed,
            "pass_fail": status,
            "evidence": evidence,
        })
        log(f"  [{status}] {test_id} ({test_case}): expected={expected} | observed={observed}")
        log(f"         evidence: {evidence}")

    log("[5] Validation Test Cases")

    # Mandatory T01: Normal input (using T08: sole active-high output case)
    t08 = results_by_id["T08"]
    add_validation(
        "T01",
        "Normal input (practice-data.csv case T08: reset=0, enable=1, input_a=1, input_b=1)",
        "output=1",
        f"output={t08['observed_output']}",
        t08["observed_output"] == 1 and t08["expected_output"] == 1,
        f"outputs/truth-table.csv row T08; rule={t08['rule_applied']}; match={t08['match_status']}",
    )

    # Mandatory T02: Missing or empty input (SYN_EMPTY_01: empty input_a)
    try:
        validate_and_evaluate_row(edge_rows["SYN_EMPTY_01"])
        obs_t02 = "No error raised (unexpected)"
        pass_t02 = False
    except MissingInputError as exc:
        obs_t02 = f"MissingInputError: {exc}"
        pass_t02 = "input_a" in str(exc) and "SYN_EMPTY_01" in str(exc)
    add_validation(
        "T02",
        "Missing or empty input (synthetic SYN_EMPTY_01: input_a blank, expected_output blank)",
        "Reject with MissingInputError naming input_a (no silent default)",
        obs_t02,
        pass_t02,
        "inputs/synthetic-edge-cases.csv row SYN_EMPTY_01; outputs/validation-log.txt",
    )

    # Mandatory T03: Constraint violation (SYN_CONST_01: input_a=2)
    try:
        validate_and_evaluate_row(edge_rows["SYN_CONST_01"])
        obs_t03 = "No error raised (unexpected)"
        pass_t03 = False
    except ConstraintViolationError as exc:
        obs_t03 = f"ConstraintViolationError: {exc}"
        pass_t03 = "input_a" in str(exc) and "2" in str(exc)
    add_validation(
        "T03",
        "Constraint violation (synthetic SYN_CONST_01: input_a=2 outside {0, 1})",
        "Reject with ConstraintViolationError for binary domain {0, 1}",
        obs_t03,
        pass_t03,
        "inputs/synthetic-edge-cases.csv row SYN_CONST_01; outputs/validation-log.txt",
    )

    # Extended T04: Exhaustive 16-row truth table verification
    pass_t04 = len(truth_results) == 16 and len(mismatches) == 0 and ones == ["T08"]
    add_validation(
        "T04",
        "Exhaustive truth table (all 16 rows T01-T16 in practice-data.csv)",
        "16/16 match; only T08 outputs 1",
        f"{len(truth_results) - len(mismatches)}/16 match; output=1 rows={ones}",
        pass_t04,
        "outputs/truth-table.csv (T01-T16)",
    )

    # Extended T05: Active-high reset override (T09-T16)
    reset_rows = [r for r in truth_results if r["reset"] == 1]
    reset_nonzero = [r["case_id"] for r in reset_rows if r["observed_output"] != 0]
    add_validation(
        "T05",
        "Active-high reset override (practice-data.csv T09-T16, incl. T16 reset=1,enable=1,a=1,b=1)",
        "8/8 rows output 0 regardless of enable/input_a/input_b",
        f"{len(reset_rows) - len(reset_nonzero)}/8 rows output 0; nonzero={reset_nonzero}",
        len(reset_rows) == 8 and len(reset_nonzero) == 0,
        "outputs/truth-table.csv (T09-T16); T16 rule=reset_active_override",
    )

    # Extended T06: Enable gating check (T01-T04)
    disabled_rows = [r for r in truth_results if r["reset"] == 0 and r["enable"] == 0]
    disabled_nonzero = [r["case_id"] for r in disabled_rows if r["observed_output"] != 0]
    add_validation(
        "T06",
        "Enable gating (practice-data.csv T01-T04, incl. T04 reset=0,enable=0,a=1,b=1)",
        "4/4 rows output 0 when enable=0",
        f"{len(disabled_rows) - len(disabled_nonzero)}/4 rows output 0; nonzero={disabled_nonzero}",
        len(disabled_rows) == 4 and len(disabled_nonzero) == 0,
        "outputs/truth-table.csv (T01-T04); T04 rule=enable_low_gated",
    )

    # Extended T07: Missing reset field (SYN_EMPTY_02)
    try:
        validate_and_evaluate_row(edge_rows["SYN_EMPTY_02"])
        obs_t07 = "No error raised (unexpected)"
        pass_t07 = False
    except MissingInputError as exc:
        obs_t07 = f"MissingInputError: {exc}"
        pass_t07 = "reset" in str(exc) and "SYN_EMPTY_02" in str(exc)
    add_validation(
        "T07",
        "Missing reset input (synthetic SYN_EMPTY_02: reset blank)",
        "Reject with MissingInputError naming reset",
        obs_t07,
        pass_t07,
        "inputs/synthetic-edge-cases.csv row SYN_EMPTY_02",
    )

    # Extended T08: Non-numeric 'x' token (SYN_CONST_02)
    try:
        validate_and_evaluate_row(edge_rows["SYN_CONST_02"])
        obs_t08 = "No error raised (unexpected)"
        pass_t08 = False
    except ConstraintViolationError as exc:
        obs_t08 = f"ConstraintViolationError: {exc}"
        pass_t08 = "input_b" in str(exc) and "x" in str(exc)
    add_validation(
        "T08",
        "Non-binary token violation (synthetic SYN_CONST_02: input_b='x')",
        "Reject with ConstraintViolationError naming input_b='x'",
        obs_t08,
        pass_t08,
        "inputs/synthetic-edge-cases.csv row SYN_CONST_02",
    )

    # Extended T09: Negative integer constraint violation (SYN_CONST_03)
    try:
        validate_and_evaluate_row(edge_rows["SYN_CONST_03"])
        obs_t09 = "No error raised (unexpected)"
        pass_t09 = False
    except ConstraintViolationError as exc:
        obs_t09 = f"ConstraintViolationError: {exc}"
        pass_t09 = "reset" in str(exc) and "-1" in str(exc)
    add_validation(
        "T09",
        "Negative value constraint violation (synthetic SYN_CONST_03: reset=-1)",
        "Reject with ConstraintViolationError naming reset=-1",
        obs_t09,
        pass_t09,
        "inputs/synthetic-edge-cases.csv row SYN_CONST_03",
    )

    # Extended T10: Synchronous rising-edge clock/reset sequence
    pass_t10 = len(trace_failures) == 0 and len(trace_rows) == 8
    add_validation(
        "T10",
        "Synchronous rising-edge clock/reset sequence (8-cycle trace C01-C08)",
        "8/8 clock cycles match expected registered q (reset overrides mid-run)",
        f"{len(trace_rows) - len(trace_failures)}/8 cycles match; failures={trace_failures}",
        pass_t10,
        "outputs/clock-reset-trace.csv (C01-C08, incl. C06 prev=0->next=1 and C07 prev=1->next=0)",
    )

    # Extended T11: Original input immutability check
    post_hashes = {p.name: sha256_file(p) for p in input_files}
    unchanged = post_hashes == pre_hashes
    add_validation(
        "T11",
        "Original input file immutability check (SHA-256 pre vs post run)",
        "All 4 input file SHA-256 checksums unchanged",
        "All unchanged" if unchanged else "Checksum mismatch detected",
        unchanged,
        f"practice-data.csv sha256={post_hashes['practice-data.csv'][:16]}...",
    )

    val_fields = ["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
    write_csv_rows(OUT_VALIDATION_RESULTS, val_fields, validation_rows)

    passed_count = sum(1 for r in validation_rows if r["pass_fail"] == "PASS")
    log("")
    log(f"[6] Summary: {passed_count}/{len(validation_rows)} validation tests PASSED")
    log(f"    Wrote {OUT_VALIDATION_RESULTS.relative_to(ROOT).as_posix()}")
    log(f"    Wrote {OUT_VALIDATION_LOG.relative_to(ROOT).as_posix()}")

    OUT_VALIDATION_LOG.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return 0 if passed_count == len(validation_rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
