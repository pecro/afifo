// Asynchronous FIFO — Cummings SNUG 2002 style
// Gray-coded pointers with 2-FF synchronizers for safe CDC
module async_fifo #(
    parameter DATA_WIDTH = 8,
    parameter ADDR_WIDTH = 4
) (
    // Write domain
    input  logic                      wclk,
    input  logic                      wrst_n,
    input  logic                      winc,
    input  logic [DATA_WIDTH-1:0]     wdata,
    output logic                      wfull,
    // Read domain
    input  logic                      rclk,
    input  logic                      rrst_n,
    input  logic                      rinc,
    output logic [DATA_WIDTH-1:0]     rdata,
    output logic                      rempty
);

    logic [ADDR_WIDTH-1:0] waddr, raddr;
    logic [ADDR_WIDTH:0]   wptr, rptr, wq2_rptr, rq2_wptr;

    // Synchronize read pointer into write clock domain
    sync_r2w #(.ADDR_WIDTH(ADDR_WIDTH)) sync_r2w_inst (
        .wclk     (wclk),
        .wrst_n   (wrst_n),
        .rptr     (rptr),
        .wq2_rptr (wq2_rptr)
    );

    // Synchronize write pointer into read clock domain
    sync_w2r #(.ADDR_WIDTH(ADDR_WIDTH)) sync_w2r_inst (
        .rclk     (rclk),
        .rrst_n   (rrst_n),
        .wptr     (wptr),
        .rq2_wptr (rq2_wptr)
    );

    // Dual-port memory
    fifo_mem #(.DATA_WIDTH(DATA_WIDTH), .ADDR_WIDTH(ADDR_WIDTH)) fifo_mem_inst (
        .wclk   (wclk),
        .wclken (winc & ~wfull),
        .waddr  (waddr),
        .wdata  (wdata),
        .raddr  (raddr),
        .rdata  (rdata)
    );

    // Write pointer and full flag
    wptr_full #(.ADDR_WIDTH(ADDR_WIDTH)) wptr_full_inst (
        .wclk     (wclk),
        .wrst_n   (wrst_n),
        .winc     (winc),
        .wq2_rptr (wq2_rptr),
        .wfull    (wfull),
        .waddr    (waddr),
        .wptr     (wptr)
    );

    // Read pointer and empty flag
    rptr_empty #(.ADDR_WIDTH(ADDR_WIDTH)) rptr_empty_inst (
        .rclk     (rclk),
        .rrst_n   (rrst_n),
        .rinc     (rinc),
        .rq2_wptr (rq2_wptr),
        .rempty   (rempty),
        .raddr    (raddr),
        .rptr     (rptr)
    );

endmodule
