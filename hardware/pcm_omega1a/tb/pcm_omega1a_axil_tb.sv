`timescale 1ns/1ps

module pcm_omega1a_axil_tb;
    logic clk = 1'b0;
    logic rst_n = 1'b0;

    logic [15:0] awaddr;
    logic awvalid;
    logic awready;
    logic [31:0] wdata;
    logic [3:0] wstrb;
    logic wvalid;
    logic wready;
    logic [1:0] bresp;
    logic bvalid;
    logic bready;

    logic [15:0] araddr;
    logic arvalid;
    logic arready;
    logic [31:0] rdata;
    logic [1:0] rresp;
    logic rvalid;
    logic rready;

    logic auth_valid;
    logic [2:0] auth_action;
    logic [1:0] mode;
    logic [31:0] journal_seq;

    localparam logic [2:0] AUTH_SET_MODE = 3'd1;

    pcm_omega1a_axil_control dut (
        .s_axi_aclk                (clk),
        .s_axi_aresetn             (rst_n),
        .s_axi_awaddr              (awaddr),
        .s_axi_awvalid             (awvalid),
        .s_axi_awready             (awready),
        .s_axi_wdata               (wdata),
        .s_axi_wstrb               (wstrb),
        .s_axi_wvalid              (wvalid),
        .s_axi_wready              (wready),
        .s_axi_bresp               (bresp),
        .s_axi_bvalid              (bvalid),
        .s_axi_bready              (bready),
        .s_axi_araddr              (araddr),
        .s_axi_arvalid             (arvalid),
        .s_axi_arready             (arready),
        .s_axi_rdata               (rdata),
        .s_axi_rresp               (rresp),
        .s_axi_rvalid              (rvalid),
        .s_axi_rready              (rready),
        .auth_valid_i              (auth_valid),
        .auth_action_i             (auth_action),
        .temp_millic_i             (32'd41500),
        .voltage_mv_i              (32'd950),
        .current_ma_i              (32'd810),
        .ecc_corrected_event_i     (1'b0),
        .ecc_uncorrectable_event_i (1'b0),
        .mode_o                    (mode),
        .journal_seq_o             (journal_seq)
    );

    always #5 clk = ~clk;

    task automatic axil_write(
        input logic [15:0] addr,
        input logic [31:0] data,
        input logic [3:0] strb,
        input logic grant,
        input logic [2:0] action,
        output logic [1:0] response
    );
        logic aw_done;
        logic w_done;
        integer guard;
        begin
            @(negedge clk);
            awaddr      = addr;
            awvalid     = 1'b1;
            wdata       = data;
            wstrb       = strb;
            wvalid      = 1'b1;
            auth_valid  = grant;
            auth_action = action;
            aw_done     = 1'b0;
            w_done      = 1'b0;
            guard       = 0;

            while ((!aw_done || !w_done) && guard < 20) begin
                @(posedge clk);
                #1;
                if (awvalid && awready)
                    aw_done = 1'b1;
                if (wvalid && wready)
                    w_done = 1'b1;
                @(negedge clk);
                if (aw_done)
                    awvalid = 1'b0;
                if (w_done)
                    wvalid = 1'b0;
                guard = guard + 1;
            end

            if (!aw_done || !w_done)
                $fatal(1, "AXI-Lite write address/data handshake timeout");

            bready = 1'b0;
            guard = 0;
            while (!bvalid && guard < 20) begin
                @(posedge clk);
                #1;
                guard = guard + 1;
            end
            if (!bvalid)
                $fatal(1, "AXI-Lite write response timeout");

            response = bresp;
            @(negedge clk);
            bready = 1'b1;
            @(posedge clk);
            #1;
            @(negedge clk);
            bready      = 1'b0;
            auth_valid  = 1'b0;
            auth_action = 3'd0;
        end
    endtask

    task automatic axil_read(
        input logic [15:0] addr,
        output logic [31:0] data,
        output logic [1:0] response
    );
        logic ar_done;
        integer guard;
        begin
            @(negedge clk);
            araddr  = addr;
            arvalid = 1'b1;
            ar_done = 1'b0;
            guard   = 0;

            while (!ar_done && guard < 20) begin
                @(posedge clk);
                #1;
                if (arvalid && arready)
                    ar_done = 1'b1;
                @(negedge clk);
                if (ar_done)
                    arvalid = 1'b0;
                guard = guard + 1;
            end

            if (!ar_done)
                $fatal(1, "AXI-Lite read address handshake timeout");

            rready = 1'b0;
            guard = 0;
            while (!rvalid && guard < 20) begin
                @(posedge clk);
                #1;
                guard = guard + 1;
            end
            if (!rvalid)
                $fatal(1, "AXI-Lite read response timeout");

            data     = rdata;
            response = rresp;
            @(negedge clk);
            rready = 1'b1;
            @(posedge clk);
            #1;
            @(negedge clk);
            rready = 1'b0;
        end
    endtask

    logic [1:0] response;
    logic [31:0] read_data;

    initial begin
        awaddr      = 16'd0;
        awvalid     = 1'b0;
        wdata       = 32'd0;
        wstrb       = 4'hf;
        wvalid      = 1'b0;
        bready      = 1'b0;
        araddr      = 16'd0;
        arvalid     = 1'b0;
        rready      = 1'b0;
        auth_valid  = 1'b0;
        auth_action = 3'd0;

        repeat (4) @(posedge clk);
        rst_n = 1'b1;
        repeat (2) @(posedge clk);

        axil_read(16'h0004, read_data, response);
        if (response !== 2'b00 || read_data !== 32'h0000_0001)
            $fatal(1, "STATUS read failed");

        axil_write(16'h0008, 32'd1, 4'hf, 1'b0, AUTH_SET_MODE, response);
        if (response !== 2'b10 || mode !== 2'd0)
            $fatal(1, "unauthorized mode write was accepted");

        axil_write(16'h0008, 32'd1, 4'hf, 1'b1, AUTH_SET_MODE, response);
        if (response !== 2'b00 || mode !== 2'd1)
            $fatal(1, "authorized PERSISTENT mode write failed");

        axil_read(16'h0020, read_data, response);
        if (response !== 2'b00 || read_data !== 32'd41500)
            $fatal(1, "temperature read failed");

        axil_read(16'h0030, read_data, response);
        if (response !== 2'b00 || read_data !== 32'd1)
            $fatal(1, "journal sequence read failed");

        axil_write(16'h0008, 32'd2, 4'b0011, 1'b1, AUTH_SET_MODE, response);
        if (response !== 2'b10 || mode !== 2'd1)
            $fatal(1, "partial-strobe write was not rejected");

        $display("PCM_OMEGA1A_AXIL_TB PASS");
        $finish;
    end
endmodule
