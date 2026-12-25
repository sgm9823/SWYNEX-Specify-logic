"""Simulated digital controller logic specification and validator.

Implements the combinational truth-table function:
    Y = (~reset) & enable & input_a & input_b

And a single-clock-domain, rising-edge synchronous-reset controller wrapper:
    if reset == 1 -> q_next = 0
    else          -> q_next = enable & input_a & input_b

All inputs are strictly validated to be single-bit binary values in {0, 1}.
Missing/empty values and constraint violations raise explicit exceptions
rather than being silently replaced or coerced.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


class ControllerValidationError(ValueError):
    """Base error for invalid or missing digital controller inputs."""


class MissingInputError(ControllerValidationError):
    """Raised when a required input field is missing, None, or empty."""


class ConstraintViolationError(ControllerValidationError):
    """Raised when an input value violates the single-bit binary {0, 1} domain."""


REQUIRED_INPUT_FIELDS = ("reset", "enable", "input_a", "input_b")
REQUIRED_ROW_FIELDS = ("case_id", *REQUIRED_INPUT_FIELDS, "expected_output")


def parse_bit(raw_value: object, field_name: str, case_id: str) -> int:
    """Strictly parse a single-bit binary value {'0', '1'} or {0, 1}.

    Never silently replaces missing/empty values or coerces non-binary tokens.
    """
    if raw_value is None:
        raise MissingInputError(
            f"case_id={case_id}: missing value for field '{field_name}' (got None)"
        )

    if isinstance(raw_value, bool):
        raise ConstraintViolationError(
            f"case_id={case_id}: field '{field_name}' must be binary integer 0/1, got bool {raw_value!r}"
        )

    if isinstance(raw_value, int):
        if raw_value in (0, 1):
            return raw_value
        raise ConstraintViolationError(
            f"case_id={case_id}: field '{field_name}' value {raw_value} violates binary domain {{0, 1}}"
        )

    text = str(raw_value).strip()
    if text == "":
        raise MissingInputError(
            f"case_id={case_id}: empty or missing value for field '{field_name}'"
        )
    if text in ("0", "1"):
        return int(text)

    raise ConstraintViolationError(
        f"case_id={case_id}: field '{field_name}' value {text!r} violates binary domain {{0, 1}}"
    )


def evaluate_logic(reset: int, enable: int, input_a: int, input_b: int, case_id: str = "inline") -> int:
    """Evaluate the combinational controller output for a single input vector.

    Priority:
      1. reset == 1   -> 0 (active-high reset override)
      2. enable == 0  -> 0 (output gated/disabled)
      3. otherwise    -> input_a & input_b
    """
    r = parse_bit(reset, "reset", case_id)
    e = parse_bit(enable, "enable", case_id)
    a = parse_bit(input_a, "input_a", case_id)
    b = parse_bit(input_b, "input_b", case_id)
    return int((not r) and e and a and b)


def explain_rule(reset: int, enable: int, input_a: int, input_b: int) -> str:
    """Return a concise human-readable label for the active logic branch."""
    if reset == 1:
        return "reset_active_override"
    if enable == 0:
        return "enable_low_gated"
    if input_a == 1 and input_b == 1:
        return "enabled_and_high"
    return "enabled_and_low"


def validate_and_evaluate_row(row: Mapping[str, object]) -> dict[str, object]:
    """Validate one CSV row strictly and compare observed vs expected output."""
    if "case_id" not in row or row["case_id"] is None or str(row["case_id"]).strip() == "":
        raise MissingInputError("Missing or empty 'case_id'")

    case_id = str(row["case_id"]).strip()  # Preserve identifier strictly as text
    for field in REQUIRED_ROW_FIELDS:
        if field not in row:
            raise MissingInputError(f"case_id={case_id}: required column '{field}' is absent")

    reset = parse_bit(row["reset"], "reset", case_id)
    enable = parse_bit(row["enable"], "enable", case_id)
    input_a = parse_bit(row["input_a"], "input_a", case_id)
    input_b = parse_bit(row["input_b"], "input_b", case_id)
    expected = parse_bit(row["expected_output"], "expected_output", case_id)
    observed = evaluate_logic(reset, enable, input_a, input_b, case_id=case_id)

    return {
        "case_id": case_id,
        "reset": reset,
        "enable": enable,
        "input_a": input_a,
        "input_b": input_b,
        "expected_output": expected,
        "observed_output": observed,
        "match_status": "PASS" if observed == expected else "FAIL",
        "rule_applied": explain_rule(reset, enable, input_a, input_b),
    }


@dataclass
class DigitalController:
    """Single-clock-domain, rising-edge synchronous-reset controller model.

    Assumes power-on initial state output_q = 0. On each rising clock edge,
    outputs are updated synchronously according to:
        q_next = 0 if reset == 1 else (enable & input_a & input_b)
    """

    output_q: int = 0
    cycle: int = 0

    def posedge_clk(self, reset: object, enable: object, input_a: object, input_b: object, label: str = "") -> dict[str, object]:
        """Advance simulation by one rising clock edge (posedge clk)."""
        case_id = label or f"cycle_{self.cycle + 1}"
        r = parse_bit(reset, "reset", case_id)
        e = parse_bit(enable, "enable", case_id)
        a = parse_bit(input_a, "input_a", case_id)
        b = parse_bit(input_b, "input_b", case_id)

        prev_q = self.output_q
        next_q = evaluate_logic(r, e, a, b, case_id=case_id)
        self.output_q = next_q
        self.cycle += 1

        return {
            "cycle": self.cycle,
            "vector_label": case_id,
            "reset": r,
            "enable": e,
            "input_a": a,
            "input_b": b,
            "prev_q": prev_q,
            "next_q": next_q,
            "rule_applied": explain_rule(r, e, a, b),
        }
