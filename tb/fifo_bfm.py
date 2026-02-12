"""
Bus Functional Model for async FIFO.

Singleton BFM with synchronous (blocking) write/read methods.
Monitors are integrated: each successful write/read is reported
to the corresponding queue for the pyuvm monitors to consume.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import FallingEdge, RisingEdge


class FifoBfm:
    """
    Singleton BFM for the async FIFO DUT.

    Write and read methods are blocking coroutines that wait for
    the FIFO to be not-full / not-empty before proceeding.  Each
    successful transaction is placed on the corresponding monitor
    queue so that pyuvm monitors can forward it to the scoreboard.
    """

    _instance = None

    def __init__(self):
        self.dut = None
        self.cmd_mon_queue = Queue()
        self.result_mon_queue = Queue()

    @classmethod
    def get_bfm(cls):
        """Return the singleton BFM instance, creating if needed."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def set_dut(self, dut):
        """Bind the BFM to the DUT handle and drain stale queue data."""
        self.dut = dut
        # Drain queues without replacing the objects — monitors may already
        # be awaiting .get() on the existing instances.
        while not self.cmd_mon_queue.empty():
            self.cmd_mon_queue.get_nowait()
        while not self.result_mon_queue.empty():
            self.result_mon_queue.get_nowait()

    async def reset(self):
        """Assert both resets, hold for several cycles, then release."""
        self.dut.wrst_n.value = 0
        self.dut.rrst_n.value = 0
        self.dut.winc.value = 0
        self.dut.rinc.value = 0
        self.dut.wdata.value = 0
        for _ in range(5):
            await RisingEdge(self.dut.wclk)
        for _ in range(5):
            await RisingEdge(self.dut.rclk)
        self.dut.wrst_n.value = 1
        self.dut.rrst_n.value = 1
        # Allow reset release to propagate through synchronizers
        for _ in range(5):
            await RisingEdge(self.dut.wclk)
        for _ in range(5):
            await RisingEdge(self.dut.rclk)

    async def write(self, data: int):
        """
        Perform a single blocking write.

        Waits on the falling edge of wclk until wfull is deasserted,
        then drives wdata/winc for one clock cycle.  The value of wfull
        sampled at the falling edge is the registered value that will be
        used by the RTL at the next rising edge, so the write is
        guaranteed to succeed.
        """
        await FallingEdge(self.dut.wclk)
        while int(self.dut.wfull.value):
            await FallingEdge(self.dut.wclk)
        self.dut.wdata.value = data
        self.dut.winc.value = 1
        await RisingEdge(self.dut.wclk)
        await FallingEdge(self.dut.wclk)
        self.dut.winc.value = 0
        await self.cmd_mon_queue.put({"type": "write", "data": data})

    async def read(self) -> int | None:
        """
        Perform a single blocking read.

        Waits on the falling edge of rclk until rempty is deasserted,
        then captures rdata (asynchronous read port) and asserts rinc
        for one clock cycle to advance the read pointer.
        """
        await FallingEdge(self.dut.rclk)
        while int(self.dut.rempty.value):
            await FallingEdge(self.dut.rclk)
        rdata = int(self.dut.rdata.value)
        self.dut.rinc.value = 1
        await RisingEdge(self.dut.rclk)
        await FallingEdge(self.dut.rclk)
        self.dut.rinc.value = 0
        await self.result_mon_queue.put({"type": "read", "data": rdata})
        return rdata

    async def get_cmd_mon(self) -> dict:
        """Get next write-monitor transaction."""
        return await self.cmd_mon_queue.get()

    async def get_result_mon(self) -> dict:
        """Get next read-monitor transaction."""
        return await self.result_mon_queue.get()
