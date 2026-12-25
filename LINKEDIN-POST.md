# Ready-to-Paste LinkedIn Post Draft

> Remember to replace `@SWYNEX Technologies` by typing `@SWYNEX` in LinkedIn and selecting the official **SWYNEX Technologies** page tag from the dropdown. Attach `outputs/result-summary.html` (screenshot), a short screen recording, or `outputs/truth-table.csv` / `outputs/validation-log.txt` screenshot before posting.

---

Just wrapped up **Task 01 (Specify Logic)** of my **VLSI Design Internship** with @SWYNEX Technologies! 🎉

The assignment was to specify and validate the control logic for a **simulated digital controller** using the supplied synthetic 16-row truth-table dataset.

🔹 **Logic Specification**
From the 16 binary input combinations (`reset`, `enable`, `input_a`, `input_b`), only `T08` (`reset=0, enable=1, input_a=1, input_b=1`) drives the output HIGH:
`Y = (~reset) & enable & input_a & input_b`

🔹 **Priority & Clock/Reset Assumptions**
• Active-high **synchronous reset** (highest priority — forces output to `0`)
• Active-high **enable gating** (forces output to `0` when disabled)
• Single-clock-domain, rising-edge (`posedge clk`) wrapper with power-on state `q = 0`
• Strict input validation: missing/empty or non-binary (`{0, 1}` violations) raise explicit errors rather than being silently replaced

🔹 **Validation Results (Python 3.12 stdlib)**
✅ **11/11 checks passed** — including:
• Normal input (`T08` → `1`)
• Missing/empty input rejection (`MissingInputError`)
• Constraint violation rejection (`ConstraintViolationError`)
• Exhaustive 16/16 truth table match & 8-cycle synchronous clock/reset trace
• SHA-256 verification confirming original input files remained untouched

I also included reference Verilog-2001 RTL and a self-checking testbench (clearly documented as unsimulated locally since Icarus Verilog/Verilator wasn't available).

📂 **GitHub Repository:** https://github.com/sgm9823/SWYNEX-Specify-logic

#SWYNEX #Internship #VLSI #DigitalDesign #RTL #Verification
