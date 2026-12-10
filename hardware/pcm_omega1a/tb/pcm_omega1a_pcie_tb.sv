`timescale 1ns/1ps

module pcm_omega1a_pcie_tb;
    logic clk = 1'b0;
    logic rst_n = 1'b0;

    logic        req_valid;
    logic        req_write;
    logic [2:0]  req_bar;
    logic [31:0] req_addr;
    logic [31:0] req_wdata;
    logic [3:0]  req_wstrb;
    logic        req_ready;
    logic        req_error;
    logic [31:0] req_rdata;

    logic       auth_valid;
    logic [2:0] auth_action;

    logic        mem_req_valid;
    logic        mem_req_write;
    logic [1:0]  mem_req_bank;
    logic [27:0] mem_req_offset;
    logic [31:0] mem_req_wdata;
    logic [3:0]  mem_req_wstrb;
    logic        mem_req_ready;
    logic        mem_req_error;
    logic [31:0] mem_req_rdata;

    logic [1:0]  mode;
    logic [31:0] journal_seq;

    localparam logic [2:0] AUTH_SET_MODE = 3'd1;

    pcm_omega1a_pcie_endpoint dut (
        .clk_i                     (clk),
        .rst_ni                    (rst_n),
        .req_valid_i               (req_valid),
        .req_write_i               (req_write),
        .req_bar_i                 (req_bar),
        .req_addr_i                (req_addr),
        .req_wdata_i               (req_wdata),
        .req_wstrb_i               (req_wstrb),
        .req_ready_o               (req_ready),
        .req_error_o               (req_error),
        .req_rdata_o               (req_rdata),
        .auth_valid_i              (auth_valid),
        .auth_action_i             (auth_action),
        .temp_millic_i             (32'd41500),
        .voltage_mv_i              (32'd950),
        .current_ma_i              (32'd810),
        .ecc_corrected_event_i     (1'b0),
        .ecc_uncorrectable_event_i (1'b0),
        .mem_req_valid_o           (mem_req_valid),
        .mem_req_write_o           (mem_req_write),
        .mem_req_bank_o            (mem_req_bank),
        .mem_req_offset_o          (mem_req_offset),
        .mem_req_wdata_o           (mem_req_wdata),
        .mem_req_wstrb_o           (mem_req_wstrb),
        .mem_req_ready_i           (mem_req_ready),
        .mem_req_error_i           (mem_req_error),
        .mem_req_rdata_i           (mem_req_rdata),
        .mode_o                     (mode),
        .journal_seq_o              (journal_seq)
    );

    always #5 clk = ~clk;

    always_comb begin
        mem_req_ready = mem_req_valid;
        mem_req_error = 1'b0;
        mem_req_rdata = 32'hA500_0000 | {30'd0, mem_req_bank};
    end

    task automatic transact(
        input logic        write,
        input logic [2:0]  bar,
        input logic [31:0] addr,
        input logic [31:0] wdata,
        input logic        grant,
        input logic [2:0]  action,
        output logic       error_seen,
        output logic [31:0] rdata_seen
    );
        integer guard;
        begin
            @(negedge clk);
            req_write   = write;
            req_bar     = bar;
            req_addr    = addr;
            req_wdata   = wdata;
            req_wstrb   = 4'hf;
            auth_valid  = grant;
            auth_action = action;
            req_valid   = 1'b1;
            guard       = 0;
            while (!req_ready && guard < 8) begin
                @(posedge clk);
                #1;
                guard = guard + 1;
            end
            if (!req_ready)
                $fatal(1, "transaction timeout bar=%0d addr=%h", bar, addr);
            error_seen = req_error;
            rdata_seen = req_rdata;
            @(negedge clk);
            req_valid   = 1'b0;
            auth_valid  = 1'b0;
            auth_action = 3'd0;
        end
    endtask

    logic error_seen;
    logic [31:0] rdata_seen;

    initial begin
        req_valid   = 1'b0;
        req_write   = 1'b0;
        req_bar     = 3'd0;
        req_addr    = 32'd0;
        req_wdata   = 32'd0;
        req_wstrb   = 4'd0;
        auth_valid  = 1'b0;
        auth_action = 3'd0;

        repeat (3) @(posedge clk);
        rst_n = 1'b1;
        @(posedge clk);

        // BAR0 status read.
        transact(1'b0, 3'd0, 32'h0000_0004, 32'd0, 1'b0, 3'd0, error_seen, rdata_seen);
        if (error_seen || rdata_seen !== 32'h0000_0001)
            $fatal(1, "BAR0 status read failed");

        // Mode write must be authorized.
        transact(1'b1, 3'd0, 32'h0000_0008, 32'd1, 1'b0, AUTH_SET_MODE, error_seen, rdata_seen);
        if (!error_seen || mode !== 2'd0)
            $fatal(1, "unauthorized BAR0 mode write was accepted");

        transact(1'b1, 3'd0, 32'h0000_0008, 32'd1, 1'b1, AUTH_SET_MODE, error_seen, rdata_seen);
        if (error_seen || mode !== 2'd1)
            $fatal(1, "authorized BAR0 mode write failed");

        // In PERSISTENT mode, bank A is forwarded to backend.
        transact(1'b0, 3'd2, 32'h1000_1234, 32'd0, 1'b0, 3'd0, error_seen, rdata_seen);
        if (error_seen || rdata_seen !== 32'hA500_0000)
            $fatal(1, "allowed PCM-A memory transaction failed");
        if (mem_req_bank !== 2'd0 || mem_req_offset !== 28'h0001234)
            $fatal(1, "PCM-A forwarding metadata mismatch");

        // Bank B is blocked in PERSISTENT mode.
        transact(1'b0, 3'd2, 32'h2000_1000, 32'd0, 1'b0, 3'd0, error_seen, rdata_seen);
        if (!error_seen)
            $fatal(1, "denied PCM-B window was forwarded");

        // Unsupported BAR is rejected locally.
        transact(1'b0, 3'd5, 32'd0, 32'd0, 1'b0, 3'd0, error_seen, rdata_seen);
        if (!error_seen)
            $fatal(1, "unsupported BAR was not rejected");

        $display("PCM_OMEGA1A_PCIE_TB PASS");
        $finish;
    end
endmodule
