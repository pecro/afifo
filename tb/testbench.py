"""
pyuvm testbench for async FIFO verification.

Uses cocotb clocks and the FifoBfm singleton to drive and monitor the DUT.
Separate write and read drivers / sequencers allow truly concurrent
operations across the two clock domains.
"""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Combine, RisingEdge

import pyuvm
from pyuvm import (
    uvm_component,
    uvm_driver,
    uvm_env,
    uvm_monitor,
    uvm_sequence,
    uvm_sequence_item,
    uvm_sequencer,
    uvm_test,
    uvm_tlm_analysis_fifo,
)

from fifo_bfm import FifoBfm

# ---------------------------------------------------------------------------
# Sequence Items
# ---------------------------------------------------------------------------


class WriteSeqItem(uvm_sequence_item):
    """Transaction carrying write data."""

    def __init__(self, name, data=0):
        super().__init__(name)
        self.data = data

    def __str__(self):
        return f"WriteSeqItem(data=0x{self.data:02x})"


class ReadSeqItem(uvm_sequence_item):
    """Transaction requesting a read (no payload needed)."""

    def __init__(self, name):
        super().__init__(name)

    def __str__(self):
        return "ReadSeqItem()"


# ---------------------------------------------------------------------------
# Sequences
# ---------------------------------------------------------------------------


class WriteNSeq(uvm_sequence):
    """
    Write *count* items with sequential data values (0, 1, …, count-1).

    Parameters
    ----------
    name : str
        UVM name.
    count : int
        Number of items to write.
    """

    def __init__(self, name, count=16):
        super().__init__(name)
        self.count = count

    async def body(self):
        for i in range(self.count):
            item = WriteSeqItem("item", data=(i & 0xFF))
            await self.start_item(item)
            await self.finish_item(item)


class ReadNSeq(uvm_sequence):
    """
    Read *count* items from the FIFO.

    Parameters
    ----------
    name : str
        UVM name.
    count : int
        Number of items to read.
    """

    def __init__(self, name, count=16):
        super().__init__(name)
        self.count = count

    async def body(self):
        for _ in range(self.count):
            item = ReadSeqItem("item")
            await self.start_item(item)
            await self.finish_item(item)


class RandomWriteSeq(uvm_sequence):
    """Write *count* items with random data values."""

    def __init__(self, name, count=32):
        super().__init__(name)
        self.count = count

    async def body(self):
        for _ in range(self.count):
            item = WriteSeqItem("item", data=random.randint(0, 255))
            await self.start_item(item)
            await self.finish_item(item)


# ---------------------------------------------------------------------------
# Drivers
# ---------------------------------------------------------------------------


class WriteDriver(uvm_driver):
    """Drives write operations through the BFM (blocking)."""

    def start_of_simulation_phase(self):
        self.bfm = FifoBfm.get_bfm()

    async def run_phase(self):
        while True:
            item = await self.seq_item_port.get_next_item()
            await self.bfm.write(item.data)
            self.seq_item_port.item_done()


class ReadDriver(uvm_driver):
    """Drives read operations through the BFM (blocking)."""

    def start_of_simulation_phase(self):
        self.bfm = FifoBfm.get_bfm()

    async def run_phase(self):
        while True:
            item = await self.seq_item_port.get_next_item()
            await self.bfm.read()
            self.seq_item_port.item_done()


# ---------------------------------------------------------------------------
# Monitors
# ---------------------------------------------------------------------------


class FifoWriteMonitor(uvm_monitor):
    """Forwards write transactions from the BFM queue to an analysis port."""

    def build_phase(self):
        self.ap = pyuvm.uvm_analysis_port("ap", self)

    def start_of_simulation_phase(self):
        self.bfm = FifoBfm.get_bfm()

    async def run_phase(self):
        while True:
            txn = await self.bfm.get_cmd_mon()
            self.ap.write(txn)


class FifoReadMonitor(uvm_monitor):
    """Forwards read transactions from the BFM queue to an analysis port."""

    def build_phase(self):
        self.ap = pyuvm.uvm_analysis_port("ap", self)

    def start_of_simulation_phase(self):
        self.bfm = FifoBfm.get_bfm()

    async def run_phase(self):
        while True:
            txn = await self.bfm.get_result_mon()
            self.ap.write(txn)


# ---------------------------------------------------------------------------
# Scoreboard
# ---------------------------------------------------------------------------


class FifoScoreboard(uvm_component):
    """
    Compares write data (in order) against read data (in order).

    The FIFO must preserve ordering: read data must match a prefix
    (or all) of the write data.
    """

    def build_phase(self):
        self.cmd_fifo = uvm_tlm_analysis_fifo("cmd_fifo", self)
        self.result_fifo = uvm_tlm_analysis_fifo("result_fifo", self)
        self.cmd_export = self.cmd_fifo.analysis_export
        self.result_export = self.result_fifo.analysis_export

    def check_phase(self):
        write_data = []
        while self.cmd_fifo.can_get():
            _, txn = self.cmd_fifo.try_get()
            write_data.append(txn["data"])

        read_data = []
        while self.result_fifo.can_get():
            _, txn = self.result_fifo.try_get()
            read_data.append(txn["data"])

        match_len = min(len(write_data), len(read_data))
        for i in range(match_len):
            assert write_data[i] == read_data[i], (
                f"Data mismatch at index {i}: wrote 0x{write_data[i]:02x}, "
                f"read 0x{read_data[i]:02x}"
            )
        self.logger.info(
            f"Scoreboard PASSED: {match_len} items matched "
            f"({len(write_data)} writes, {len(read_data)} reads)"
        )


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------


class FifoEnv(uvm_env):
    """UVM environment with separate write and read paths."""

    def build_phase(self):
        self.write_sequencer = uvm_sequencer("write_sequencer", self)
        self.read_sequencer = uvm_sequencer("read_sequencer", self)
        self.write_driver = WriteDriver("write_driver", self)
        self.read_driver = ReadDriver("read_driver", self)
        self.write_mon = FifoWriteMonitor("write_mon", self)
        self.read_mon = FifoReadMonitor("read_mon", self)
        self.scoreboard = FifoScoreboard("scoreboard", self)

    def connect_phase(self):
        self.write_driver.seq_item_port.connect(self.write_sequencer.seq_item_export)
        self.read_driver.seq_item_port.connect(self.read_sequencer.seq_item_export)
        self.write_mon.ap.connect(self.scoreboard.cmd_export)
        self.read_mon.ap.connect(self.scoreboard.result_export)


# ---------------------------------------------------------------------------
# Base Test
# ---------------------------------------------------------------------------


class BaseTest(uvm_test):
    """Base test: sets up clocks, BFM, and environment."""

    def build_phase(self):
        self.env = FifoEnv("env", self)

    def start_of_simulation_phase(self):
        self.bfm = FifoBfm.get_bfm()

    async def start_clocks(self):
        """Start both clock domains with different frequencies."""
        cocotb.start_soon(Clock(self.bfm.dut.wclk, 10, unit="ns").start())
        cocotb.start_soon(Clock(self.bfm.dut.rclk, 14, unit="ns").start())
        await RisingEdge(self.bfm.dut.wclk)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pyuvm.test()
class ResetTest(BaseTest):
    """Verify that after reset, empty=1 and full=0."""

    async def run_phase(self):
        self.raise_objection()
        self.bfm.set_dut(cocotb.top)
        await self.start_clocks()
        await self.bfm.reset()

        assert self.bfm.dut.rempty.value == 1, "rempty should be 1 after reset"
        assert self.bfm.dut.wfull.value == 0, "wfull should be 0 after reset"

        self.logger.info("ResetTest PASSED")
        self.drop_objection()


@pyuvm.test()
class FillAndDrainTest(BaseTest):
    """Write 16 items (fill), then read all 16 back and verify ordering."""

    async def run_phase(self):
        self.raise_objection()
        self.bfm.set_dut(cocotb.top)
        await self.start_clocks()
        await self.bfm.reset()

        # Fill the FIFO (blocking — returns only after all 16 writes complete)
        write_seq = WriteNSeq("write_full", count=16)
        await write_seq.start(self.env.write_sequencer)

        # Drain the FIFO (blocking — waits for not-empty before each read)
        read_seq = ReadNSeq("read_all", count=16)
        await read_seq.start(self.env.read_sequencer)

        # Small settle time for monitor queues to propagate
        for _ in range(3):
            await RisingEdge(self.bfm.dut.rclk)

        self.logger.info("FillAndDrainTest completed")
        self.drop_objection()


@pyuvm.test()
class RandomTest(BaseTest):
    """Concurrent random-data writes and reads."""

    async def run_phase(self):
        self.raise_objection()
        self.bfm.set_dut(cocotb.top)
        await self.start_clocks()
        await self.bfm.reset()

        count = 32
        write_seq = RandomWriteSeq("rand_wr", count=count)
        read_seq = ReadNSeq("rand_rd", count=count)

        wr_task = cocotb.start_soon(write_seq.start(self.env.write_sequencer))
        rd_task = cocotb.start_soon(read_seq.start(self.env.read_sequencer))
        await Combine(wr_task, rd_task)

        for _ in range(3):
            await RisingEdge(self.bfm.dut.rclk)

        self.logger.info("RandomTest completed")
        self.drop_objection()


@pyuvm.test()
class SimultaneousTest(BaseTest):
    """Concurrent write and read streams across both clock domains."""

    async def run_phase(self):
        self.raise_objection()
        self.bfm.set_dut(cocotb.top)
        await self.start_clocks()
        await self.bfm.reset()

        count = 12
        write_seq = WriteNSeq("sim_wr", count=count)
        read_seq = ReadNSeq("sim_rd", count=count)

        wr_task = cocotb.start_soon(write_seq.start(self.env.write_sequencer))
        rd_task = cocotb.start_soon(read_seq.start(self.env.read_sequencer))
        await Combine(wr_task, rd_task)

        for _ in range(3):
            await RisingEdge(self.bfm.dut.rclk)

        self.logger.info("SimultaneousTest completed")
        self.drop_objection()
