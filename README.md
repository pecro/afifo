# Asynchronous FIFO

Parameterized asynchronous FIFO in SystemVerilog using the classic Cummings SNUG 2002 architecture. Gray-coded pointers with 2-FF synchronizers provide safe clock domain crossing.

## Architecture

```
                 wclk domain                          rclk domain
            ┌─────────────────┐                 ┌─────────────────┐
  wdata ──►│   wptr_full      │                 │   rptr_empty     │──► rdata
  winc  ──►│  (write ptr +    │                 │  (read ptr +     │◄── rinc
  wrst_n──►│   full flag)     │                 │   empty flag)    │◄── rrst_n
            └───┬────┬────────┘                 └───┬────┬────────┘
                │    │  wptr_gray                   │    │  rptr_gray
                │    ▼                              │    ▼
                │  sync_r2w ◄── rptr_gray      sync_w2r ──► wptr_gray
                │  (2FF sync)                  (2FF sync)   │
                ▼                                           ▼
            ┌─────────────────────────────────────────────────────┐
            │              fifo_mem (dual-port RAM)                │
            └─────────────────────────────────────────────────────┘
```

**Parameters:** `DATA_WIDTH` (default 8), `ADDR_WIDTH` (default 4 → depth 16)

## RTL Modules

| File | Description |
|------|-------------|
| `rtl/async_fifo.sv` | Top-level wrapper |
| `rtl/fifo_mem.sv` | Dual-port RAM (sync write, async read) |
| `rtl/wptr_full.sv` | Write pointer + full flag generation |
| `rtl/rptr_empty.sv` | Read pointer + empty flag generation |
| `rtl/sync_r2w.sv` | 2-FF synchronizer: read ptr → write domain |
| `rtl/sync_w2r.sv` | 2-FF synchronizer: write ptr → read domain |

## Running Tests

### Prerequisites

- Python >= 3.10
- [Icarus Verilog](https://github.com/steveicarus/iverilog)
- [cocotb](https://www.cocotb.org/) and [pyuvm](https://github.com/pyuvm/pyuvm)

Install the Python dependencies:

```bash
pip install cocotb pyuvm
```

### Run all tests

```bash
cd tb
make
```

### Run a specific test

```bash
cd tb
TESTCASE=FillAndDrainTest make
```

### Available tests

| Test | Description |
|------|-------------|
| `ResetTest` | Verifies `empty=1`, `full=0` after reset |
| `FillAndDrainTest` | Writes 16 items, reads all back, checks ordering |
| `RandomTest` | Concurrent streams of random-data writes and reads |
| `SimultaneousTest` | Concurrent write/read across both clock domains |

### Use a different simulator

```bash
cd tb
SIM=verilator make
```

### Waveform generation

```bash
# Generate FST waveform (default, compact)
cd tb
make WAVE=1

# Generate VCD waveform
make WAVE=1 WAVE_FMT=vcd

# Dump full signal hierarchy (all submodules)
make WAVE=1 WAVE_DEPTH=0

# View with GTKWave
gtkwave sim_build/async_fifo.fst
```
