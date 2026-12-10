module pcm_omega1a_regs (
    input  logic        clk_i,
    input  logic        rst_ni,

    input  logic        reg_wr_en_i,
    input  logic        reg_rd_en_i,
    input  logic [15:0] reg_addr_i,
    input  logic [31:0] reg_wdata_i,
    output logic [31:0] reg_rdata_o,
    output logic        reg_ready_o,
    output logic        reg_error_o,

    // EVT-0 authenticated-mailbox boundary.
    // auth_valid_i is asserted only by a future verified mailbox front end.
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

    localparam logic [15:0] REG_CONTROL           = 16'h0000;
    localparam logic [15:0] REG_STATUS            = 16'h0004;
    localparam logic [15:0] REG_MODE              = 16'h0008;
    localparam logic [15:0] REG_ERROR_INJECT      = 16'h0010;
    localparam logic [15:0] REG_ECC_CORRECTABLE   = 16'h0014;
    localparam logic [15:0] REG_ECC_UNCORRECTABLE = 16'h0018;
    localparam logic [15:0] REG_TEMP_MILLIC       = 16'h0020;
    localparam logic [15:0] REG_VOLTAGE_MV        = 16'h0024;
    localparam logic [15:0] REG_CURRENT_MA        = 16'h0028;
    localparam logic [15:0] REG_JOURNAL_SEQ       = 16'h0030;
    localparam logic [15:0] REG_MAILBOX_COMMAND   = 16'h0040;
    localparam logic [15:0] REG_MAILBOX_STATUS    = 16'h0044;

    localparam logic [1:0] MODE_SAFE = 2'd0;

    localparam logic [2:0] AUTH_SET_MODE     = 3'd1;
    localparam logic [2:0] AUTH_INJECT_CORR  = 3'd2;
    localparam logic [2:0] AUTH_INJECT_UNCORR = 3'd3;

    logic [31:0] ecc_correctable_q;
    logic [31:0] ecc_uncorrectable_q;

    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            mode_o              <= MODE_SAFE;
            journal_seq_o       <= 32'd0;
            ecc_correctable_q   <= 32'd0;
            ecc_uncorrectable_q <= 32'd0;
            reg_ready_o         <= 1'b0;
            reg_error_o         <= 1'b0;
        end else begin
            reg_ready_o <= reg_wr_en_i | reg_rd_en_i;
            reg_error_o <= 1'b0;

            if (ecc_corrected_event_i)
                ecc_correctable_q <= ecc_correctable_q + 32'd1;

            if (ecc_uncorrectable_event_i)
                ecc_uncorrectable_q <= ecc_uncorrectable_q + 32'd1;

            if (reg_wr_en_i) begin
                case (reg_addr_i)
                    REG_MODE: begin
                        if (auth_valid_i &&
                            (auth_action_i == AUTH_SET_MODE) &&
                            (reg_wdata_i[31:2] == 30'd0)) begin
                            mode_o        <= reg_wdata_i[1:0];
                            journal_seq_o <= journal_seq_o + 32'd1;
                        end else begin
                            reg_error_o <= 1'b1;
                        end
                    end

                    REG_ERROR_INJECT: begin
                        if (mode_o == MODE_SAFE) begin
                            reg_error_o <= 1'b1;
                        end else if ((reg_wdata_i == 32'h0000_0001) &&
                                     auth_valid_i &&
                                     (auth_action_i == AUTH_INJECT_CORR)) begin
                            ecc_correctable_q <= ecc_correctable_q + 32'd1;
                            journal_seq_o     <= journal_seq_o + 32'd1;
                        end else if ((reg_wdata_i == 32'h0000_0002) &&
                                     auth_valid_i &&
                                     (auth_action_i == AUTH_INJECT_UNCORR)) begin
                            ecc_uncorrectable_q <= ecc_uncorrectable_q + 32'd1;
                            journal_seq_o       <= journal_seq_o + 32'd1;
                        end else begin
                            reg_error_o <= 1'b1;
                        end
                    end

                    REG_CONTROL,
                    REG_MAILBOX_COMMAND: begin
                        // Reserved until the PCIe wrapper and authenticated
                        // mailbox transport are implemented.
                        reg_error_o <= 1'b1;
                    end

                    default: begin
                        reg_error_o <= 1'b1;
                    end
                endcase
            end

            if (reg_rd_en_i) begin
                case (reg_addr_i)
                    REG_CONTROL,
                    REG_STATUS,
                    REG_MODE,
                    REG_ERROR_INJECT,
                    REG_ECC_CORRECTABLE,
                    REG_ECC_UNCORRECTABLE,
                    REG_TEMP_MILLIC,
                    REG_VOLTAGE_MV,
                    REG_CURRENT_MA,
                    REG_JOURNAL_SEQ,
                    REG_MAILBOX_COMMAND,
                    REG_MAILBOX_STATUS: reg_error_o <= 1'b0;
                    default:            reg_error_o <= 1'b1;
                endcase
            end
        end
    end

    always_comb begin
        case (reg_addr_i)
            REG_CONTROL:           reg_rdata_o = 32'd0;
            REG_STATUS:            reg_rdata_o = 32'h0000_0001; // ready
            REG_MODE:              reg_rdata_o = {30'd0, mode_o};
            REG_ERROR_INJECT:      reg_rdata_o = 32'd0;
            REG_ECC_CORRECTABLE:   reg_rdata_o = ecc_correctable_q;
            REG_ECC_UNCORRECTABLE: reg_rdata_o = ecc_uncorrectable_q;
            REG_TEMP_MILLIC:       reg_rdata_o = temp_millic_i;
            REG_VOLTAGE_MV:        reg_rdata_o = voltage_mv_i;
            REG_CURRENT_MA:        reg_rdata_o = current_ma_i;
            REG_JOURNAL_SEQ:       reg_rdata_o = journal_seq_o;
            REG_MAILBOX_COMMAND:   reg_rdata_o = 32'd0;
            REG_MAILBOX_STATUS:    reg_rdata_o = {31'd0, auth_valid_i};
            default:               reg_rdata_o = 32'd0;
        endcase
    end

endmodule
