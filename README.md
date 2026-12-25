# Simulated Digital Controller — Logic Specification (Task 01)

**Program:** Swynex Technologies VLSI Design Internship — Curriculum V2 / Task 01  
**Assignment:** Specify logic (`Project: Digital controller (simulated)`)  
**Data notice:** Fictional practice case using synthetic inputs only. No credentials, personal data, or production systems are used.

---

## 1. Original-to-Output Workflow

```text
inputs/ (unmodified originals + labeled synthetic edge cases)
  ├── practice-data.csv          (16 rows × 6 fields, supplied original)
  ├── data-dictionary.csv        (field definitions, supplied original)
  ├── validation-template.csv    (3-case template, supplied original)
  └── synthetic-edge-cases.csv   (5 clearly labeled synthetic negative cases)
        │
        ▼
work/initial-assumptions.md      (pre-processing assumptions recorded before runs)
        │
        ▼
src/controller.py                (strict validator + logic model + sync controller)
src/validate.py                  (reproducible validation harness, stdlib only)
        │
        ▼
outputs/
  ├── truth-table.csv            (verified 16-row truth table, working output)
  ├── clock-reset-trace.csv      (8-cycle synchronous rising-edge trace)
  ├── validation-results.csv     (completed validation table, T01–T11)
  └── validation-log.txt         (timestamped run log + SHA-256 checksums)

rtl/ (reference Verilog-2001 artifacts — not simulated locally)
  ├── digital_controller.v
  └── tb_digital_controller.v
```

### Summary of Changes vs. Original Inputs
- **Original inputs untouched:** `inputs/practice-data.csv`, `inputs/data-dictionary.csv`, and `inputs/validation-template.csv` are stored unmodified (verified via SHA-256 pre/post-run checks in `T11`).
- **Added synthetic test vectors:** `inputs/synthetic-edge-cases.csv` adds 5 explicitly labeled `synthetic` negative/boundary cases to test missing values and binary constraint violations without modifying the supplied practice file.
- **Working outputs saved separately:** All derived CSVs and logs live strictly inside `outputs/`.

---

## 2. Data Dictionary

| Field | Example | Type / Domain | Unit / Meaning | Origin |
| --- | --- | --- | --- | --- |
| `case_id` | `T01` | Text string (preserved verbatim) | Synthetic identifier | Supplied |
| `reset` | `0` | 1-bit binary `{0, 1}` | Active-high reset; fictional practice value | Supplied |
| `enable` | `0` | 1-bit binary `{0, 1}` | Active-high enable; fictional practice value | Supplied |
| `input_a` | `0` | 1-bit binary `{0, 1}` | Data input A; fictional practice value | Supplied |
| `input_b` | `0` | 1-bit binary `{0, 1}` | Data input B; fictional practice value | Supplied |
| `expected_output` | `0` | 1-bit binary `{0, 1}` | Expected output; fictional practice value | Supplied |

---

## 3. Logic Specification, Clock/Reset Assumptions & Decisions

### Boolean Specification
From the 16 supplied rows (`T01`–`T16`), only minterm **`T08`** (`reset=0, enable=1, input_a=1, input_b=1`) yields `1`. All other 15 combinations yield `0`:

$$Y = \overline{\text{reset}} \cdot \text{enable} \cdot \text{input\_a} \cdot \text{input\_b}$$

### Priority Hierarchy
1. **Highest — `reset == 1`:** Forces output to `0` regardless of `enable`, `input_a`, or `input_b` (`reset_active_override`).
2. **Second — `enable == 0`:** Gates output to `0` regardless of `input_a` or `input_b` (`enable_low_gated`).
3. **Normal — `reset == 0` and `enable == 1`:** Computes `input_a AND input_b` (`enabled_and_high` / `enabled_and_low`).

### Clock & Reset Assumptions
Because `practice-data.csv` does not include a `clk` column, the following assumptions are explicitly documented:
- **Combinational view (matches CSV directly):** The truth table specifies the instantaneous next-state function `next_y = (~reset) & enable & input_a & input_b`.
- **Sequential controller wrapper (simulated in `src/controller.py` and modeled in `rtl/digital_controller.v`):**
  - Single clock domain, **rising-edge triggered** (`posedge clk`).
  - **Active-high synchronous reset:** sampled on `posedge clk`; takes priority over `enable`, `input_a`, and `input_b`.
  - **Power-on initial state:** `output_q = 0` prior to the first evaluated clock edge.
  - **No silent imputation/coercion:** Missing, blank, or non-binary (`{0, 1}` violations) raise explicit `MissingInputError` or `ConstraintViolationError` exceptions naming both `case_id` and field.

### Key Design Decisions
- Used **Python 3.12 standard library only** (`csv`, `hashlib`, `pathlib`, `dataclasses`) so any reviewer can reproduce the run with zero third-party packages.
- Preserved `case_id` strictly as text.
- Separated combinational rule verification (`outputs/truth-table.csv`) from synchronous cycle verification (`outputs/clock-reset-trace.csv`).
- Included reference Verilog-2001 RTL (`rtl/digital_controller.v`) and testbench (`rtl/tb_digital_controller.v`) while transparently noting that no Verilog simulator is installed locally (so Verilog tests are **not** marked passed).

---

## 4. Truth Table (Verified Output)

Full verified output from `outputs/truth-table.csv` (16/16 rows match `inputs/practice-data.csv`):

| case_id | reset | enable | input_a | input_b | expected_output | observed_output | match_status | rule_applied |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| T01 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | `enable_low_gated` |
| T02 | 0 | 0 | 0 | 1 | 0 | 0 | PASS | `enable_low_gated` |
| T03 | 0 | 0 | 1 | 0 | 0 | 0 | PASS | `enable_low_gated` |
| T04 | 0 | 0 | 1 | 1 | 0 | 0 | PASS | `enable_low_gated` |
| T05 | 0 | 1 | 0 | 0 | 0 | 0 | PASS | `enabled_and_low` |
| T06 | 0 | 1 | 0 | 1 | 0 | 0 | PASS | `enabled_and_low` |
| T07 | 0 | 1 | 1 | 0 | 0 | 0 | PASS | `enabled_and_low` |
| **T08** | **0** | **1** | **1** | **1** | **1** | **1** | **PASS** | **`enabled_and_high`** |
| T09 | 1 | 0 | 0 | 0 | 0 | 0 | PASS | `reset_active_override` |
| T10 | 1 | 0 | 0 | 1 | 0 | 0 | PASS | `reset_active_override` |
| T11 | 1 | 0 | 1 | 0 | 0 | 0 | PASS | `reset_active_override` |
| T12 | 1 | 0 | 1 | 1 | 0 | 0 | PASS | `reset_active_override` |
| T13 | 1 | 1 | 0 | 0 | 0 | 0 | PASS | `reset_active_override` |
| T14 | 1 | 1 | 0 | 1 | 0 | 0 | PASS | `reset_active_override` |
| T15 | 1 | 1 | 1 | 0 | 0 | 0 | PASS | `reset_active_override` |
| T16 | 1 | 1 | 1 | 1 | 0 | 0 | PASS | `reset_active_override` |

### Synchronous Rising-Edge Clock/Reset Trace (8 Cycles)

From `outputs/clock-reset-trace.csv` (power-on `prev_q = 0`):

| cycle | vector_label | reset | enable | input_a | input_b | prev_q | expected_q | next_q | match_status | rule_applied |
| :---: | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | --- |
| 1 | `C01_reset_idle` | 1 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | `reset_active_override` |
| 2 | `C02_reset_dominance` | 1 | 1 | 1 | 1 | 0 | 0 | 0 | PASS | `reset_active_override` |
| 3 | `C03_release_disabled` | 0 | 0 | 1 | 1 | 0 | 0 | 0 | PASS | `enable_low_gated` |
| 4 | `C04_enabled_partial_a` | 0 | 1 | 1 | 0 | 0 | 0 | 0 | PASS | `enabled_and_low` |
| 5 | `C05_enabled_partial_b` | 0 | 1 | 0 | 1 | 0 | 0 | 0 | PASS | `enabled_and_low` |
| 6 | `C06_enabled_both_high` | 0 | 1 | 1 | 1 | 0 | 1 | 1 | PASS | `enabled_and_high` |
| 7 | `C07_mid_run_reset` | 1 | 1 | 1 | 1 | 1 | 0 | 0 | PASS | `reset_active_override` |
| 8 | `C08_post_reset_high` | 0 | 1 | 1 | 1 | 0 | 1 | 1 | PASS | `enabled_and_high` |

---

## 5. Validation Summary & Evidence

Executed on `2026-12-25T09:42:07Z` using Python `3.12.10`. Full raw log: `outputs/validation-log.txt`. Structured CSV matching `validation-template.csv` schema: `outputs/validation-results.csv`.

| test_id | test_case | expected | observed | pass_fail | evidence |
| --- | --- | --- | --- | :---: | --- |
| **T01** | Normal input (`T08`: `r=0,e=1,a=1,b=1`) | `output=1` | `output=1` | PASS | `outputs/truth-table.csv` row `T08`; `rule=enabled_and_high` |
| **T02** | Missing/empty input (`SYN_EMPTY_01`: blank `input_a`) | Raise `MissingInputError` naming `input_a` | `MissingInputError: case_id=SYN_EMPTY_01: empty or missing value for field 'input_a'` | PASS | `inputs/synthetic-edge-cases.csv`; `outputs/validation-log.txt` |
| **T03** | Constraint violation (`SYN_CONST_01`: `input_a=2`) | Raise `ConstraintViolationError` for `{0, 1}` | `ConstraintViolationError: case_id=SYN_CONST_01: field 'input_a' value '2' violates binary domain {0, 1}` | PASS | `inputs/synthetic-edge-cases.csv`; `outputs/validation-log.txt` |
| T04 | Exhaustive truth table (`T01`–`T16`) | 16/16 match; only `T08` outputs `1` | 16/16 match; `output=1 rows=['T08']` | PASS | `outputs/truth-table.csv` |
| T05 | Active-high reset override (`T09`–`T16`) | 8/8 rows output `0` | 8/8 rows output `0` | PASS | `outputs/truth-table.csv` (`T09`–`T16`) |
| T06 | Enable gating (`T01`–`T04`) | 4/4 rows output `0` | 4/4 rows output `0` | PASS | `outputs/truth-table.csv` (`T01`–`T04`) |
| T07 | Missing `reset` field (`SYN_EMPTY_02`) | Raise `MissingInputError` naming `reset` | `MissingInputError: case_id=SYN_EMPTY_02: empty or missing value for field 'reset'` | PASS | `inputs/synthetic-edge-cases.csv` |
| T08 | Non-binary token (`SYN_CONST_02`: `input_b='x'`) | Raise `ConstraintViolationError` naming `input_b='x'` | `ConstraintViolationError: case_id=SYN_CONST_02: field 'input_b' value 'x' violates binary domain {0, 1}` | PASS | `inputs/synthetic-edge-cases.csv` |
| T09 | Negative integer (`SYN_CONST_03`: `reset=-1`) | Raise `ConstraintViolationError` naming `reset=-1` | `ConstraintViolationError: case_id=SYN_CONST_03: field 'reset' value '-1' violates binary domain {0, 1}` | PASS | `inputs/synthetic-edge-cases.csv` |
| T10 | Synchronous rising-edge sequence (`C01`–`C08`) | 8/8 cycles match registered `q` | 8/8 cycles match; failures=`[]` | PASS | `outputs/clock-reset-trace.csv` |
| T11 | Original input immutability (SHA-256) | All 4 input hashes unchanged | All unchanged | PASS | `practice-data.csv` sha256 `7a358bd7251c1747...` |

**Result:** `11/11` Python validation tests **PASSED**.

---

## 6. How to Reproduce

### Environment
- Python 3.10+ (tested on Python 3.12.10, Windows 10)
- No external Python packages required

### Command
```powershell
python src/validate.py
```

This command validates all inputs, regenerates `outputs/truth-table.csv`, `outputs/clock-reset-trace.csv`, `outputs/validation-results.csv`, and `outputs/validation-log.txt`, and exits with code `0` iff all 11 checks pass.

*(Optional — when Icarus Verilog is installed locally)*:
```powershell
iverilog -o sim.out rtl/digital_controller.v rtl/tb_digital_controller.v
vvp sim.out
```

---

## 7. Limitations

1. **No clock column in supplied CSV:** Synchronous rising-edge (`posedge clk`) timing and power-on state (`q = 0`) are documented design assumptions, not measurements from the supplied dataset.
2. **Ideal functional simulation only:** No gate-level propagation delay, setup/hold timing, clock skew, power analysis, metastability, or FPGA/ASIC synthesis checks were performed.
3. **Verilog RTL not simulated locally:** `iverilog`, `vvp`, and `verilator` were not installed in this environment; therefore `rtl/digital_controller.v` and `rtl/tb_digital_controller.v` are provided strictly as reference artifacts and are not claimed as executed/passed.
4. **4-state logic (`X`/`Z`) not modeled:** In the Python validator, `'x'` is rejected as a constraint violation; real HDL simulation supports 4-state propagation (`0`, `1`, `X`, `Z`).
5. **Single-bit scalar inputs:** Multi-bit buses, state transitions beyond one output bit, and asynchronous reset behavior are outside the scope of this practice specification.

---

## 8. Submission Checklist Verification

- [x] Truth table present (`outputs/truth-table.csv` and Section 4 above).
- [x] Working files open successfully; original inputs (`inputs/`) and outputs (`outputs/`) are clearly separated and identifiable.
- [x] README describes tools, steps, assumptions, design decisions, and limitations.
- [x] Clock/reset assumptions and truth table explicitly documented (`work/initial-assumptions.md` and Section 3).
- [x] At least three validation cases include expected result, observed result, and evidence (11 total logged in `outputs/validation-results.csv` and `outputs/validation-log.txt`).
- [x] Inputs, assumptions, setup, and limitations documented for full reproducibility.
- [x] No passwords, API keys, personal data, or confidential records included; all synthetic data explicitly labeled.
- [x] No test marked passed without observed execution evidence (Verilog RTL explicitly noted as unsimulated).
