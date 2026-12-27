include fpga/console138k/board.mk
.PHONY: quest-test
quest-test: $(STAMP)
	verilator --binary --timing -j 6 -Wno-fatal -Wno-WIDTH -Wno-CASEINCOMPLETE -DSYNTHESIS --top tb \
	    -I$(abspath $(LM))/src -y $(abspath $(LM))/src +libext+.sv+.v --Mdir run-out/test-obj \
	    $(PROBE_SRC) $(PROBE_VIDEO) $(HERE)/screenv_probe.sv $(HERE)/sound.v ../../bench/quest/tb.sv
	cd run-out && test-obj/Vtb
