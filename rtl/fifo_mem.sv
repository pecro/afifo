// Dual-port RAM for async FIFO
module fifo_mem #(
    parameter DATA_WIDTH = 8,
    parameter ADDR_WIDTH = 4
) (
    input  logic                      wclk,
    input  logic                      wclken,
    input  logic [ADDR_WIDTH-1:0]     waddr,
    input  logic [DATA_WIDTH-1:0]     wdata,
    input  logic [ADDR_WIDTH-1:0]     raddr,
    output logic [DATA_WIDTH-1:0]     rdata
);

    localparam DEPTH = 1 << ADDR_WIDTH;

    logic [DATA_WIDTH-1:0] mem [0:DEPTH-1];

    // Synchronous write
    always_ff @(posedge wclk) begin
        if (wclken)
            mem[waddr] <= wdata;
    end

    // Asynchronous read
    assign rdata = mem[raddr];

endmodule
