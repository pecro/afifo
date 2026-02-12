// Read pointer and empty flag generation
module rptr_empty #(
    parameter ADDR_WIDTH = 4
) (
    input  logic                  rclk,
    input  logic                  rrst_n,
    input  logic                  rinc,
    input  logic [ADDR_WIDTH:0]   rq2_wptr,
    output logic                  rempty,
    output logic [ADDR_WIDTH-1:0] raddr,
    output logic [ADDR_WIDTH:0]   rptr
);

    logic [ADDR_WIDTH:0] rbin;
    logic [ADDR_WIDTH:0] rbinnext;
    logic [ADDR_WIDTH:0] rgraynext;
    logic                rempty_val;

    // Binary counter - next value
    assign rbinnext  = rbin + (rinc & ~rempty);
    // Binary to Gray conversion
    assign rgraynext = (rbinnext >> 1) ^ rbinnext;

    // Register binary and Gray pointers
    always_ff @(posedge rclk or negedge rrst_n) begin
        if (!rrst_n)
            {rbin, rptr} <= '0;
        else
            {rbin, rptr} <= {rbinnext, rgraynext};
    end

    // Memory address is the lower bits of the binary counter
    assign raddr = rbin[ADDR_WIDTH-1:0];

    // Empty flag: Gray pointers are equal
    assign rempty_val = (rgraynext == rq2_wptr);

    always_ff @(posedge rclk or negedge rrst_n) begin
        if (!rrst_n)
            rempty <= 1'b1;
        else
            rempty <= rempty_val;
    end

endmodule
