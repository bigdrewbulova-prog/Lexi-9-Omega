module pcm_omega1a_bank_decoder (
    input  logic        addr_valid_i,
    input  logic [31:0] addr_i,
    input  logic [1:0]  mode_i,
    output logic        hit_o,
    output logic        allowed_o,
    output logic [1:0]  bank_o,
    output logic [27:0] bank_offset_o
);

    localparam logic [1:0] MODE_SAFE       = 2'd0;
    localparam logic [1:0] MODE_PERSISTENT = 2'd1;
    localparam logic [1:0] MODE_AI         = 2'd2;
    localparam logic [1:0] MODE_OMEGA      = 2'd3;

    always_comb begin
        hit_o         = 1'b0;
        allowed_o     = 1'b0;
        bank_o        = 2'd0;
        bank_offset_o = addr_i[27:0];

        if (addr_valid_i) begin
            case (addr_i[31:28])
                4'h1: begin
                    hit_o  = 1'b1;
                    bank_o = 2'd0; // PCM-A
                end
                4'h2: begin
                    hit_o  = 1'b1;
                    bank_o = 2'd1; // PCM-B
                end
                4'h3: begin
                    hit_o  = 1'b1;
                    bank_o = 2'd2; // PCM-C
                end
                4'h4: begin
                    hit_o  = 1'b1;
                    bank_o = 2'd3; // PCM-D
                end
                default: begin
                    hit_o  = 1'b0;
                    bank_o = 2'd0;
                end
            endcase
        end

        if (hit_o) begin
            case (mode_i)
                MODE_SAFE:       allowed_o = 1'b0;
                MODE_PERSISTENT: allowed_o = (bank_o == 2'd0) || (bank_o == 2'd2);
                MODE_AI:         allowed_o = (bank_o != 2'd3);
                MODE_OMEGA:      allowed_o = 1'b1;
                default:         allowed_o = 1'b0;
            endcase
        end
    end

endmodule
