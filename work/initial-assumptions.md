# Initial Work File — Pre-Processing Input & Design Assumptions

**Project:** Swynex Technologies VLSI Design Internship — Curriculum V2 / Task 01  
**Assignment:** Specify logic (Simulated Digital Controller)  
**Stage:** Initial work file recorded *before* generating any derived outputs or running validation.

## 1. Supplied Input Inventory (Read-Only Originals)

- `inputs/practice-data.csv`: 16 rows (`T01`–`T16`), 6 fields (`case_id`, `reset`, `enable`, `input_a`, `input_b`, `expected_output`). Fictional synthetic data covering all $2^4 = 16$ binary input combinations.
- `inputs/data-dictionary.csv`: 6 field definitions documenting types/units (all signal values are fictional practice logic levels).
- `inputs/validation-template.csv`: Blank template with 3 mandatory test categories (`T01` Normal input, `T02` Missing or empty input, `T03` Constraint violation).

Original files in `inputs/` will remain **unmodified**.

## 2. Recorded Input Assumptions (Before Implementation)

1. **Synthetic data only:** All supplied and added test vectors are strictly synthetic; no personal data, credentials, or production data exist.
2. **Identifier preservation:** `case_id` is preserved strictly as text (e.g., `T01`, not numeric `1`).
3. **Signal domain constraint:** `reset`, `enable`, `input_a`, `input_b`, and `expected_output` are single-bit binary logic signals taking values strictly in `{0, 1}` (dimensionless logic levels; `0` = logic LOW / deasserted, `1` = logic HIGH / asserted).
4. **No silent imputation:** Empty, missing, whitespace-only, or null values in any required field are **never** silently replaced with `0` or another default. They must raise an explicit validation error identifying `case_id` and field name.
5. **No silent clamping/coercion:** Non-binary values (e.g., `2`, `-1`, `"x"`, `"true"`) are **never** coerced or masked to `{0, 1}`. They must raise an explicit constraint-violation error.
6. **Polarity assumption:**
   - `reset`: **active-high** (`1` forces output to `0`, overriding all other inputs).
   - `enable`: **active-high** (`1` permits output evaluation; `0` gates/forces output to `0`).
   - `input_a`, `input_b`: **active-high** data inputs.
7. **Clock & reset assumption (not supplied in CSV):**
   - Because `practice-data.csv` has no `clk` column, the functional truth table defines the **next-state / combinational logic** `Y = (~reset) & enable & input_a & input_b`.
   - For the simulated sequential digital controller wrapper, assume a **single-domain, rising-edge clock (`posedge clk`)** with **active-high synchronous reset** (`if (reset) q <= 1'b0; else q <= enable & input_a & input_b;`), zero initial power-on state (`q = 0`), and ideal unit-cycle sampling (no metastability, propagation delay, or clock skew modeled).
8. **Expected combinational rule inferred from `T01`–`T16`:**
   - Row `T08` (`reset=0, enable=1, input_a=1, input_b=1`) is the sole minterm outputting `1`.
   - All other 15 minterms output `0`.
   - Priority order: `reset` > `enable` > (`input_a` AND `input_b`).

## 3. Planned Derived Artifacts

- `src/controller.py` — Strict input validator, combinational logic evaluator, and synchronous rising-edge controller simulator.
- `src/validate.py` — Reproducible validation harness producing `outputs/truth-table.csv`, `outputs/clock-reset-trace.csv`, `outputs/validation-results.csv`, and `outputs/validation-log.txt`.
- `rtl/digital_controller.v` & `rtl/tb_digital_controller.v` — Reference synthesizable Verilog RTL and testbench (explicitly documented as unsimulated if no Verilog simulator is installed locally).
- `README.md` — Final concise report covering workflow, assumptions, truth table, validation evidence, changes, limitations, and checklist.
