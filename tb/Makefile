SIM ?= icarus
TOPLEVEL_LANG = verilog

VERILOG_SOURCES = $(shell pwd)/../rtl/async_fifo.sv \
                  $(shell pwd)/../rtl/fifo_mem.sv \
                  $(shell pwd)/../rtl/wptr_full.sv \
                  $(shell pwd)/../rtl/rptr_empty.sv \
                  $(shell pwd)/../rtl/sync_r2w.sv \
                  $(shell pwd)/../rtl/sync_w2r.sv

TOPLEVEL = async_fifo
COCOTB_TEST_MODULES = testbench

COCOTB_HDL_TIMEUNIT = 1ns
COCOTB_HDL_TIMEPRECISION = 1ps

# Waveform dumping (opt-in)
WAVE      ?= 0
WAVE_FMT  ?= fst
WAVE_DEPTH ?= 1

ifneq ($(WAVE),0)
  VERILOG_SOURCES += $(shell pwd)/dump.sv
  COMPILE_ARGS += -s dump
  COCOTB_PLUSARGS += +DUMP_FILE=$(SIM_BUILD)/async_fifo.$(WAVE_FMT) +DUMP_DEPTH=$(WAVE_DEPTH)
  ifeq ($(WAVE_FMT),fst)
    FST = -fst
  endif
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
