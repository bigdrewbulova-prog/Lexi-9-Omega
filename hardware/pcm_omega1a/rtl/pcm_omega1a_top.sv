module pcm_omega1a_top (
    input  logic        clk_i,
    input  logic        rst_ni,

    // Vendor-neutral BAR register interface. A PCIe hard-IP wrapper will
    // translate vendor-specific transactions into this interface.
    input  logic        reg_wr_en_i,
    input  logic        reg_rd_en_i,
    input  logic [15:0] reg_addr_i,
    input  logic [31:0] reg_wdata_i,
    output logic [31:0] reg_rdata_o,
    output logic        reg_ready_o,
    output logic        reg_error_o,

    // Trusted grant from the future authenticated mailbox front end.
    input  logic        auth_valid_i,
    input  logic [2:0]  auth_action_i,

    input  logic [31:0] temp_millic_i,
    input  logic [31:0] voltage_mv_i,
    input  logic [31:0] current_ma_i,

    input  logic        ecc_corrected_event_i,
    input  logic        ecc_uncorrectable_event_i,

    // Host memory-window probe used by the future BAR/address bridge.
    input  logic        host_addr_valid_i,
    input  logic [31:0] host_addr_i,
    output logic        host_window_hit_o,
    output logic        host_window_allowed_o,
    output logic [1:0]  host_bank_o,
    output logic [27:0] host_bank_offset_o,

    output logic [1:0]  mode_o,
    output logic [31:0] journal_seq_o
);

    pcm_omega1a_regs u_regs (
        .clk_i                    (clk_i),
        .rst_ni                   (rst_ni),
        .reg_wr_en_i              (reg_wr_en_i),
        .reg_rd_en_i              (reg_rd_en_i),
        .reg_addr_i               (reg_addr_i),
        .reg_wdata_i              (reg_wdata_i),
        .reg_rdata_o              (reg_rdata_o),
        .reg_ready_o              (reg_ready_o),
        .reg_error_o              (reg_error_o),
        .auth_valid_i             (auth_valid_i),
        .auth_action_i            (auth_action_i),
        .temp_millic_i            (temp_millic_i),
        .voltage_mv_i             (voltage_mv_i),
        .current_ma_i             (current_ma_i),
        .ecc_corrected_event_i    (ecc_corrected_event_i),
        .ecc_uncorrectable_event_i(ecc_uncorrectable_event_i),
        .mode_o                    (mode_o),
        .journal_seq_o             (journal_seq_o)
    );

    pcm_omega1a_bank_decoder u_bank_decoder (
        .addr_valid_i (host_addr_valid_i),
        .addr_i       (host_addr_i),
        .mode_i       (mode_o),
        .hit_o        (host_window_hit_o),
        .allowed_o    (host_window_allowed_o),
        .bank_o       (host_bank_o),
        .bank_offset_o(host_bank_offset_o)
    );

endmodule
