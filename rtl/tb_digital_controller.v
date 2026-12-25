// =============================================================================
// Testbench: tb_digital_controller
// Description:
//   Self-checking Verilog-2001 testbench covering all 16 input combinations
//   from inputs/practice-data.csv (T01-T16) plus mid-run reset dominance.
//
// NOTE: Not executed in this environment (no Verilog simulator installed).
//       To run locally when Icarus Verilog is available:
//         iverilog -o sim.out rtl/digital_controller.v rtl/tb_digital_controller.v
//         vvp sim.out
// =============================================================================

`timescale 1ns/1ps

module tb_digital_controller;

    reg  clk = 1'b0;
    reg  reset = 1'b1;
    reg  enable = 1'b0;
    reg  input_a = 1'b0;
    reg  input_b = 1'b0;
    wire next_y;
    wire output_y;

    integer i;
    integer errors = 0;
    reg expected;

    digital_controller dut (
        .clk      (clk),
        .reset    (reset),
        .enable   (enable),
        .input_a  (input_a),
        .input_b  (input_b),
        .next_y   (next_y),
        .output_y (output_y)
    );

    always #5 clk = ~clk;

    initial begin
        for (i = 0; i < 16; i = i + 1) begin
            {reset, enable, input_a, input_b} = i[3:0];
            expected = (~reset) & enable & input_a & input_b;
            #1;
            if (next_y !== expected) begin
                $display("FAIL comb T%02d: r=%b e=%b a=%b b=%b exp=%b obs=%b",
                         i + 1, reset, enable, input_a, input_b, expected, next_y);
                errors = errors + 1;
            end
            @(posedge clk); #1;
            if (output_y !== expected) begin
                $display("FAIL seq  T%02d: r=%b e=%b a=%b b=%b exp=%b obs=%b",
                         i + 1, reset, enable, input_a, input_b, expected, output_y);
                errors = errors + 1;
            end
        end

        if (errors == 0) begin
            $display("PASS: All 16 combinational and sequential vectors matched.");
        end else begin
            $display("FAIL: %0d error(s) detected.", errors);
        end
        $finish;
    end

endmodule
