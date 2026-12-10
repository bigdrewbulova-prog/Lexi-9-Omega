module pcm_omega1a_pcie_endpoint (
    input  logic        clk_i,
    input  logic        rst_ni,

    // Vendor-neutral normalized PCIe request interface.
    // req_valid_i must remain asserted until req_ready_o is observed.
    input  logic        req_valid_i,
    input  logic        req_write_i,
    input  logic [2:0]  req_bar_i,
    input  logic [31:0] req_addr_i,
    input  logic [31:0] req_wdata_i,
    input  logic [3:0]  req_wstrb_i,
    output logic        req_ready_o,
    output logic        req_error_o,
    output logic [31:0] req_rdata_o,

    // Trusted authorization grant from the future mailbox/security block.
    input  logic        auth_valid_i,
    input  logic [2:0]  auth_action_i,

    input  logic [31:0] temp_millic_i,
    input  logic [31:0] voltage_mv_i,
    input  logic [31:0] current_ma_i,
    input  logic        ecc_corrected_event_i,
    input  logic        ecc_uncorrectable_event_i,

    // Abstract memory backend. A future FPGA design can connect this to
    // BRAM/DDR/emulated persistent memory without changing the PCIe contract.
    output logic        mem_req_valid_o,
    output logic        mem_req_write_o,
    output logic [1:0]  mem_req_bank_o,
    output logic [27:0] mem_req_offset_o,
    output logic [31:0] mem_req_wdata_o,
    output logic [3:0]  mem_req_wstrb_o,
    input  logic        mem_req_ready_i,
    input  logic        mem_req_error_i,
    input  logic [31:0] mem_req_rdata_i,

    output logic [1:0]  mode_o,
    output logic [31:0] journal_seq_o
);

    localparam logic [2:0] BAR_CONTROL = 3'd0;
    localparam logic [2:0] BAR_MEMORY  = 3'd2;

    logic        core_reg_wr_en;
    logic        core_reg_rd_en;
    logic [31:0] core_reg_rdata;
    logic        core_reg_ready;
    logic        core_reg_error;

    logic        host_window_hit;
    logic        host_window_allowed;
    logic [1:0]  host_bank;
    logic [27:0] host_bank_offset;

    pcm_omega1a_top u_core (
        .clk_i                     (clk_i),
        .rst_ni                    (rst_ni),
        .reg_wr_en_i               (core_reg_wr_en),
        .reg_rd_en_i               (core_reg_rd_en),
        .reg_addr_i                (req_addr_i[15:0]),
        .reg_wdata_i               (req_wdata_i),
        .reg_rdata_o               (core_reg_rdata),
        .reg_ready_o               (core_reg_ready),
        .reg_error_o               (core_reg_error),
        .auth_valid_i              (auth_valid_i),
        .auth_action_i             (auth_action_i),
        .temp_millic_i             (temp_millic_i),
        .voltage_mv_i              (voltage_mv_i),
        .current_ma_i              (current_ma_i),
        .ecc_corrected_event_i     (ecc_corrected_event_i),
        .ecc_uncorrectable_event_i (ecc_uncorrectable_event_i),
        .host_addr_valid_i         (req_valid_i && (req_bar_i == BAR_MEMORY)),
        .host_addr_i               (req_addr_i),
        .host_window_hit_o         (host_window_hit),
        .host_window_allowed_o     (host_window_allowed),
        .host_bank_o               (host_bank),
        .host_bank_offset_o        (host_bank_offset),
        .mode_o                     (mode_o),
        .journal_seq_o              (journal_seq_o)
    );

    always_comb begin
        core_reg_wr_en = 1'b0;
        core_reg_rd_en = 1'b0;

        mem_req_valid_o  = 1'b0;
        mem_req_write_o  = req_write_i;
        mem_req_bank_o   = host_bank;
        mem_req_offset_o = host_bank_offset;
        mem_req_wdata_o  = req_wdata_i;
        mem_req_wstrb_o  = req_wstrb_i;

        req_ready_o = 1'b0;
        req_error_o = 1'b0;
        req_rdata_o = 32'd0;

        if (req_valid_i) begin
            case (req_bar_i)
                BAR_CONTROL: begin
                    core_reg_wr_en = req_write_i;
                    core_reg_rd_en = !req_write_i;
                    req_ready_o    = core_reg_ready;
                    req_error_o    = core_reg_error;
                    req_rdata_o    = core_reg_rdata;
                end

                BAR_MEMORY: begin
                    if (!host_window_hit || !host_window_allowed) begin
                        // Reject unknown or policy-denied memory windows locally.
                        req_ready_o = 1'b1;
                        req_error_o = 1'b1;
                    end else begin
                        mem_req_valid_o = 1'b1;
                        req_ready_o     = mem_req_ready_i;
                        req_error_o     = mem_req_error_i;
                        req_rdata_o     = mem_req_rdata_i;
                    end
                end

                default: begin
                    req_ready_o = 1'b1;
                    req_error_o = 1'b1;
                end
            endcase
        end
    end

endmodule
