// =============================================================================
// Module: digital_controller
// Project: Swynex Technologies VLSI Design Internship (Curriculum V2 / Task 01)
// Description:
//   Reference synthesizable Verilog-2001 implementation of the specified
//   digital controller logic:
//     next_y = (~reset) & enable & input_a & input_b
//
// Clock / Reset Assumptions:
//   - Single clock domain, rising-edge triggered (posedge clk)
//   - Active-high synchronous reset (highest priority)
//   - Active-high enable and data inputs (input_a, input_b)
//
// NOTE: Provided as a reference RTL artifact. Not simulated in the local
//       environment because no Verilog simulator (iverilog/verilator) is
//       installed. Python behavioral validation results are in outputs/.
// =============================================================================

`timescale 1ns/1ps

module digital_controller (
    input  wire clk,
    input  wire reset,      // Active-high synchronous reset
    input  wire enable,     // Active-high output enable
    input  wire input_a,    // Data input A (1-bit)
    input  wire input_b,    // Data input B (1-bit)
    output wire next_y,     // Combinational next-state output (matches truth table)
    output reg  output_y    // Registered output updated on posedge clk
);

    // Combinational specification matching practice-data.csv (T01-T16)
    assign next_y = (~reset) & enable & input_a & input_b;

    // Sequential rising-edge synchronous-reset controller register
    always @(posedge clk) begin
        if (reset) begin
            output_y <= 1'b0;
        end else begin
            output_y <= enable & input_a & input_b;
        end
    end

endmodule
