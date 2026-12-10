`timescale 1ns/1ps

module pcm_omega1a_tb;

    logic clk;
    logic rst_n;

    logic        reg_wr_en;
    logic        reg_rd_en;
    logic [15:0] reg_addr;
    logic [31:0] reg_wdata;
    logic [31:0] reg_rdata;
    logic        reg_ready;
    logic        reg_error;

    logic       auth_valid;
    logic [2:0] auth_action;

    logic [31:0] temp_millic;
    logic [31:0] voltage_mv;
    logic [31:0] current_ma;

    logic ecc_corrected_event;
    logic ecc_uncorrectable_event;

    logic        host_addr_valid;
    logic [31:0] host_addr;
    logic        host_window_hit;
    logic        host_window_allowed;
    logic [1:0]  host_bank;
    logic [27:0] host_bank_offset;

    logic [1:0]  mode;
    logic [31:0] journal_seq;

    localparam logic [2:0] AUTH_SET_MODE      = 3'd1;
    localparam logic [2:0] AUTH_INJECT_CORR   = 3'd2;
    localparam logic [2:0] AUTH_INJECT_UNCORR = 3'd3;

    localparam logic [15:0] REG_MODE              = 16'h0008;
    localparam logic [15:0] REG_ERROR_INJECT      = 16'h0010;
    localparam logic [15:0] REG_ECC_CORRECTABLE   = 16'h0014;
    localparam logic [15:0] REG_ECC_UNCORRECTABLE = 16'h0018;
    localparam logic [15:0] REG_TEMP_MILLIC       = 16'h0020;
    localparam logic [15:0] REG_VOLTAGE_MV        = 16'h0024;
    localparam logic [15:0] REG_CURRENT_MA        = 16'h0028;
    localparam logic [15:0] REG_JOURNAL_SEQ       = 16'h0030;

    pcm_omega1a_top dut (
        .clk_i                     (clk),
        .rst_ni                    (rst_n),
        .reg_wr_en_i               (reg_wr_en),
        .reg_rd_en_i               (reg_rd_en),
        .reg_addr_i                (reg_addr),
        .reg_wdata_i               (reg_wdata),
        .reg_rdata_o               (reg_rdata),
        .reg_ready_o               (reg_ready),
        .reg_error_o               (reg_error),
        .auth_valid_i              (auth_valid),
        .auth_action_i             (auth_action),
        .temp_millic_i             (temp_millic),
        .voltage_mv_i              (voltage_mv),
        .current_ma_i              (current_ma),
        .ecc_corrected_event_i     (ecc_corrected_event),
        .ecc_uncorrectable_event_i (ecc_uncorrectable_event),
        .host_addr_valid_i         (host_addr_valid),
        .host_addr_i               (host_addr),
        .host_window_hit_o         (host_window_hit),
        .host_window_allowed_o     (host_window_allowed),
        .host_bank_o               (host_bank),
        .host_bank_offset_o        (host_bank_offset),
        .mode_o                     (mode),
        .journal_seq_o              (journal_seq)
    );

    always #5 clk = ~clk;

    task automatic write_reg(
        input logic [15:0] addr,
        input logic [31:0] data,
        input logic        grant,
        input logic [2:0]  action,
        output logic       error_seen
    );
        begin
            @(negedge clk);
            reg_addr    = addr;
            reg_wdata   = data;
            auth_valid  = grant;
            auth_action = action;
            reg_wr_en   = 1'b1;
            reg_rd_en   = 1'b0;
            @(posedge clk);
            #1;
            error_seen = reg_error;
            @(negedge clk);
            reg_wr_en   = 1'b0;
            auth_valid  = 1'b0;
            auth_action = 3'd0;
        end
    endtask

    task automatic read_reg(
        input  logic [15:0] addr,
        output logic [31:0] data,
        output logic        error_seen
    );
        begin
            @(negedge clk);
            reg_addr  = addr;
            reg_rd_en = 1'b1;
            reg_wr_en = 1'b0;
            @(posedge clk);
            #1;
            data       = reg_rdata;
            error_seen = reg_error;
            @(negedge clk);
            reg_rd_en  = 1'b0;
        end
    endtask

    task automatic check_window(
        input logic [31:0] addr,
        input logic        expected_hit,
        input logic        expected_allowed,
        input logic [1:0]  expected_bank
    );
        begin
            host_addr       = addr;
            host_addr_valid = 1'b1;
            #1;
            if (host_window_hit !== expected_hit)
                $fatal(1, "window hit mismatch for address %h", addr);
            if (host_window_allowed !== expected_allowed)
                $fatal(1, "window allow mismatch for address %h", addr);
            if (expected_hit && (host_bank !== expected_bank))
                $fatal(1, "bank mismatch for address %h", addr);
            host_addr_valid = 1'b0;
        end
    endtask

    logic error_seen;
    logic [31:0] read_data;

    initial begin
        clk                     = 1'b0;
        rst_n                   = 1'b0;
        reg_wr_en               = 1'b0;
        reg_rd_en               = 1'b0;
        reg_addr                = 16'd0;
        reg_wdata               = 32'd0;
        auth_valid              = 1'b0;
        auth_action             = 3'd0;
        temp_millic             = 32'd41500;
        voltage_mv              = 32'd950;
        current_ma              = 32'd810;
        ecc_corrected_event     = 1'b0;
        ecc_uncorrectable_event = 1'b0;
        host_addr_valid         = 1'b0;
        host_addr               = 32'd0;

        repeat (3) @(posedge clk);
        rst_n = 1'b1;
        @(posedge clk);
        #1;

        if (mode !== 2'd0)
            $fatal(1, "reset must enter SAFE mode");

        check_window(32'h1000_1000, 1'b1, 1'b0, 2'd0);

        // Unauthorized mode change must fail.
        write_reg(REG_MODE, 32'd1, 1'b0, AUTH_SET_MODE, error_seen);
        if (!error_seen || (mode !== 2'd0))
            $fatal(1, "unauthorized mode change was not rejected");

        // PERSISTENT permits A/C, blocks B/D.
        write_reg(REG_MODE, 32'd1, 1'b1, AUTH_SET_MODE, error_seen);
        if (error_seen || (mode !== 2'd1))
            $fatal(1, "authorized PERSISTENT mode write failed");
        check_window(32'h1000_1000, 1'b1, 1'b1, 2'd0);
        check_window(32'h2000_1000, 1'b1, 1'b0, 2'd1);
        check_window(32'h3000_1000, 1'b1, 1'b1, 2'd2);
        check_window(32'h4000_1000, 1'b1, 1'b0, 2'd3);

        // AI permits B but still blocks D.
        write_reg(REG_MODE, 32'd2, 1'b1, AUTH_SET_MODE, error_seen);
        if (error_seen || (mode !== 2'd2))
            $fatal(1, "authorized AI mode write failed");
        check_window(32'h2000_2000, 1'b1, 1'b1, 2'd1);
        check_window(32'h4000_2000, 1'b1, 1'b0, 2'd3);

        // OMEGA is the only mode that permits D.
        write_reg(REG_MODE, 32'd3, 1'b1, AUTH_SET_MODE, error_seen);
        if (error_seen || (mode !== 2'd3))
            $fatal(1, "authorized OMEGA mode write failed");
        check_window(32'h4000_3000, 1'b1, 1'b1, 2'd3);

        // Telemetry register reads.
        read_reg(REG_TEMP_MILLIC, read_data, error_seen);
        if (error_seen || (read_data !== 32'd41500))
            $fatal(1, "temperature register mismatch");
        read_reg(REG_VOLTAGE_MV, read_data, error_seen);
        if (error_seen || (read_data !== 32'd950))
            $fatal(1, "voltage register mismatch");
        read_reg(REG_CURRENT_MA, read_data, error_seen);
        if (error_seen || (read_data !== 32'd810))
            $fatal(1, "current register mismatch");

        // Controlled ECC fault injection.
        write_reg(REG_ERROR_INJECT, 32'h1, 1'b1, AUTH_INJECT_CORR, error_seen);
        if (error_seen)
            $fatal(1, "correctable ECC injection failed");
        read_reg(REG_ECC_CORRECTABLE, read_data, error_seen);
        if (error_seen || (read_data !== 32'd1))
            $fatal(1, "correctable ECC count mismatch");

        write_reg(REG_ERROR_INJECT, 32'h2, 1'b1, AUTH_INJECT_UNCORR, error_seen);
        if (error_seen)
            $fatal(1, "uncorrectable ECC injection failed");
        read_reg(REG_ECC_UNCORRECTABLE, read_data, error_seen);
        if (error_seen || (read_data !== 32'd1))
            $fatal(1, "uncorrectable ECC count mismatch");

        // Return to SAFE and ensure windows close.
        write_reg(REG_MODE, 32'd0, 1'b1, AUTH_SET_MODE, error_seen);
        if (error_seen || (mode !== 2'd0))
            $fatal(1, "SAFE mode transition failed");
        check_window(32'h1000_4000, 1'b1, 1'b0, 2'd0);

        read_reg(REG_JOURNAL_SEQ, read_data, error_seen);
        if (error_seen || (read_data !== 32'd6))
            $fatal(1, "journal sequence mismatch: expected 6, got %0d", read_data);

        $display("PCM_OMEGA1A_TB PASS");
        $finish;
    end

endmodule
