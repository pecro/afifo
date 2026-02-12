module dump;
    initial begin
        string f;
        integer d;
        if ($value$plusargs("DUMP_FILE=%s", f))
            $dumpfile(f);
        if ($value$plusargs("DUMP_DEPTH=%d", d))
            $dumpvars(d, async_fifo);
        else
            $dumpvars(1, async_fifo);   // top-level only by default
    end
endmodule
