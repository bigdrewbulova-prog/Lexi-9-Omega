module pcm_omega1a_axil_control (
    input  logic        s_axi_aclk,
    input  logic        s_axi_aresetn,

    input  logic [15:0] s_axi_awaddr,
    input  logic        s_axi_awvalid,
    output logic        s_axi_awready,

    input  logic [31:0] s_axi_wdata,
    input  logic [3:0]  s_axi_wstrb,
    input  logic        s_axi_wvalid,
    output logic        s_axi_wready,

    output logic [1:0]  s_axi_bresp,
    output logic        s_axi_bvalid,
    input  logic        s_axi_bready,

    input  logic [15:0] s_axi_araddr,
    input  logic        s_axi_arvalid,
    output logic        s_axi_arready,

    output logic [31:0] s_axi_rdata,
    output logic [1:0]  s_axi_rresp,
    output logic        s_axi_rvalid,
    input  logic        s_axi_rready,

    input  logic        auth_valid_i,
    input  logic [2:0]  auth_action_i,

    input  logic [31:0] temp_millic_i,
    input  logic [31:0] voltage_mv_i,
    input  logic [31:0] current_ma_i,
    input  logic        ecc_corrected_event_i,
    input  logic        ecc_uncorrectable_event_i,

    output logic [1:0]  mode_o,
    output logic [31:0] journal_seq_o
);

    localparam logic [1:0] AXI_OKAY   = 2'b00;
    localparam logic [1:0] AXI_SLVERR = 2'b10;

    logic        aw_hold_valid_q;
    logic [15:0] aw_hold_addr_q;
    logic        w_hold_valid_q;
    logic [31:0] w_hold_data_q;
    logic [3:0]  w_hold_strb_q;

    logic        write_wait_q;
    logic        read_wait_q;

    logic        reg_wr_en_q;
    logic        reg_rd_en_q;
    logic [15:0] reg_addr_q;
    logic [31:0] reg_wdata_q;
    logic [31:0] reg_rdata;
    logic        reg_ready;
    logic        reg_error;

    pcm_omega1a_regs u_regs (
        .clk_i                     (s_axi_aclk),
        .rst_ni                    (s_axi_aresetn),
        .reg_wr_en_i               (reg_wr_en_q),
        .reg_rd_en_i               (reg_rd_en_q),
        .reg_addr_i                (reg_addr_q),
        .reg_wdata_i               (reg_wdata_q),
        .reg_rdata_o               (reg_rdata),
        .reg_ready_o               (reg_ready),
        .reg_error_o               (reg_error),
        .auth_valid_i              (auth_valid_i),
        .auth_action_i             (auth_action_i),
        .temp_millic_i             (temp_millic_i),
        .voltage_mv_i              (voltage_mv_i),
        .current_ma_i              (current_ma_i),
        .ecc_corrected_event_i     (ecc_corrected_event_i),
        .ecc_uncorrectable_event_i (ecc_uncorrectable_event_i),
        .mode_o                     (mode_o),
        .journal_seq_o              (journal_seq_o)
    );

    always_comb begin
        s_axi_awready = s_axi_aresetn &&
                        !aw_hold_valid_q &&
                        !write_wait_q &&
                        !s_axi_bvalid &&
                        !read_wait_q &&
                        !s_axi_rvalid;

        s_axi_wready  = s_axi_aresetn &&
                        !w_hold_valid_q &&
                        !write_wait_q &&
                        !s_axi_bvalid &&
                        !read_wait_q &&
                        !s_axi_rvalid;

        s_axi_arready = s_axi_aresetn &&
                        !read_wait_q &&
                        !s_axi_rvalid &&
                        !write_wait_q &&
                        !s_axi_bvalid &&
                        !aw_hold_valid_q &&
                        !w_hold_valid_q;
    end

    always_ff @(posedge s_axi_aclk or negedge s_axi_aresetn) begin
        if (!s_axi_aresetn) begin
            aw_hold_valid_q <= 1'b0;
            aw_hold_addr_q  <= 16'd0;
            w_hold_valid_q  <= 1'b0;
            w_hold_data_q   <= 32'd0;
            w_hold_strb_q   <= 4'd0;
            write_wait_q    <= 1'b0;
            read_wait_q     <= 1'b0;
            reg_wr_en_q     <= 1'b0;
            reg_rd_en_q     <= 1'b0;
            reg_addr_q      <= 16'd0;
            reg_wdata_q     <= 32'd0;
            s_axi_bresp     <= AXI_OKAY;
            s_axi_bvalid    <= 1'b0;
            s_axi_rdata     <= 32'd0;
            s_axi_rresp     <= AXI_OKAY;
            s_axi_rvalid    <= 1'b0;
        end else begin
            reg_wr_en_q <= 1'b0;
            reg_rd_en_q <= 1'b0;

            if (s_axi_awready && s_axi_awvalid) begin
                aw_hold_valid_q <= 1'b1;
                aw_hold_addr_q  <= s_axi_awaddr;
            end

            if (s_axi_wready && s_axi_wvalid) begin
                w_hold_valid_q <= 1'b1;
                w_hold_data_q  <= s_axi_wdata;
                w_hold_strb_q  <= s_axi_wstrb;
            end

            if (!write_wait_q &&
                !s_axi_bvalid &&
                aw_hold_valid_q &&
                w_hold_valid_q) begin
                if ((aw_hold_addr_q[1:0] != 2'b00) ||
                    (w_hold_strb_q != 4'hf)) begin
                    s_axi_bresp      <= AXI_SLVERR;
                    s_axi_bvalid     <= 1'b1;
                    aw_hold_valid_q  <= 1'b0;
                    w_hold_valid_q   <= 1'b0;
                end else begin
                    reg_addr_q       <= aw_hold_addr_q;
                    reg_wdata_q      <= w_hold_data_q;
                    reg_wr_en_q      <= 1'b1;
                    write_wait_q     <= 1'b1;
                    aw_hold_valid_q  <= 1'b0;
                    w_hold_valid_q   <= 1'b0;
                end
            end else if (write_wait_q && reg_ready) begin
                s_axi_bresp  <= reg_error ? AXI_SLVERR : AXI_OKAY;
                s_axi_bvalid <= 1'b1;
                write_wait_q <= 1'b0;
            end

            if (s_axi_bvalid && s_axi_bready)
                s_axi_bvalid <= 1'b0;

            if (s_axi_arready && s_axi_arvalid) begin
                if (s_axi_araddr[1:0] != 2'b00) begin
                    s_axi_rdata  <= 32'd0;
                    s_axi_rresp  <= AXI_SLVERR;
                    s_axi_rvalid <= 1'b1;
                end else begin
                    reg_addr_q  <= s_axi_araddr;
                    reg_rd_en_q <= 1'b1;
                    read_wait_q <= 1'b1;
                end
            end else if (read_wait_q && reg_ready) begin
                s_axi_rdata  <= reg_rdata;
                s_axi_rresp  <= reg_error ? AXI_SLVERR : AXI_OKAY;
                s_axi_rvalid <= 1'b1;
                read_wait_q  <= 1'b0;
            end

            if (s_axi_rvalid && s_axi_rready)
                s_axi_rvalid <= 1'b0;
        end
    end

endmodule
