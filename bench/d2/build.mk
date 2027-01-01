D2 := build/d2
D2_BANK ?= $(D2)/fixture.bank
D2_FLAGS := -std=c11 -Wall -Wextra -Werror -Os -fwhole-program \
            -march=rv32i_zmmul_zba -mabi=ilp32 -ffreestanding -mno-relax -msmall-data-limit=0 \
            -fstack-usage -nostdlib -DSV_CLEAR_BSS -DSV_STACK_TOP=0x80008000 -T bench/d2/engine.ld
D2_SRC := src/d2.c src/d2.h src/d2_commands.h src/d2_mix.h src/d2_effects.h

$(D2):
	mkdir -p $@

$(D2)/render: $(D2_SRC) bench/d2/render.c | $(D2)
	$(CC) $(CFLAGS) src/d2.c bench/d2/render.c -o $@

$(D2)/fixture.bank: bench/d2/bank.py | $(D2)
	python3 $< $@

D2_STREAM_FLAGS := $(filter-out -fwhole-program,$(D2_FLAGS))
D2_VARIANTS := plain scheduled serial engine trap
$(D2)/plain.elf: D2_OPTS := -DD2_SERIAL -DD2_NO_INDEX
$(D2)/scheduled.elf: D2_OPTS := -DD2_NO_INDEX
$(D2)/serial.elf: D2_OPTS := -DD2_SERIAL
$(D2)/trap.elf: D2_OPTS := -DD2_TRAP_TEST
$(D2)/trap.elf: tests/d2_context.inc

D2_ELFS := $(addprefix $(D2)/,$(addsuffix .elf,$(D2_VARIANTS)))
$(D2)/plain.elf $(D2)/scheduled.elf: D2_MODE := plain
$(D2)/trap.elf: D2_MODE := trap
D2_MODE := indexed
$(D2)/multi.elf: D2_OPTS := -DD2_MULTI
$(D2)/scene.elf: D2_OPTS := -DD2_MULTI -DD2_SCENES
$(D2)/standard.elf: D2_OPTS := -DD2_MULTI -DD2_SCENES -DSOUNDV_STANDARD
$(D2)/standard.elf: src/d2_scene.h src/d2_room.h
$(D2)/scene.elf: src/d2_scene.h
$(D2_ELFS) $(D2)/multi.elf $(D2)/scene.elf $(D2)/standard.elf: src/d2_sequence.h src/d2_control.c src/d2_stream.S src/d2.h src/d2_commands.h src/d2_effects.h \
            bench/start.S bench/d2/engine.ld bench/d2/build.mk bench/d2/disasm.py | $(D2)
	$(CROSS)gcc $(D2_STREAM_FLAGS) $(D2_OPTS) bench/start.S src/d2_control.c src/d2_stream.S -o $@.tmp
	$(CROSS)size $@.tmp
	$(CROSS)objdump -d -M numeric,no-aliases $@.tmp >$@.dump
	python3 bench/d2/disasm.py $(D2_MODE) <$@.dump >$(@:.elf=.dis)
	mv $@.tmp $@

$(D2)/compiler.elf: $(D2_SRC) bench/start.S bench/d2/engine.ld bench/d2/build.mk | $(D2)
	$(CROSS)gcc $(D2_FLAGS) bench/start.S src/d2.c -o $@
	$(CROSS)size $@
	$(CROSS)objdump -d $@ >$(D2)/compiler.dis

.PHONY: d2 d2-test
d2: $(D2)/engine.elf $(D2_BANK)
	$(CROSS)objcopy -O binary $< $(D2)/engine.bin
	python3 bench/d2/bank.py $(D2_BANK) $(D2)/engine.bin $(D2)/audio.bin

d2-probe: rtl | $(D2)
	verilator --cc --exe --build -j 4 --Mdir $(D2)/obj --top probe -f build/rtl/soundv.f bench/d2/probe.sv $(CURDIR)/bench/d2/check.cpp

.PHONY: d2-probe d2-compare
d2-test: d2 $(D2)/render $(D2)/fixture.bank d2-probe
	python3 tests/d2_disasm.py
	bash bench/d2/check.sh "$(D2_BANK)"

# Change only the mixer. Both firmware builds retain Zilx and Zicond.
d2-compare: $(D2)/compiler.elf $(D2_BANK) $(D2)/render d2-probe
	$(CROSS)objcopy -O binary $< $(D2)/compiler.bin
	python3 bench/d2/bank.py "$(D2_BANK)" $(D2)/compiler.bin $(D2)/compiler-image.bin
	$(CROSS)gcc $(D2_FLAGS) -DD2_SCALAR bench/start.S src/d2.c -o $(D2)/scalar.elf
	$(CROSS)objcopy -O binary $(D2)/scalar.elf $(D2)/scalar.bin
	python3 bench/d2/bank.py "$(D2_BANK)" $(D2)/scalar.bin $(D2)/scalar-image.bin
	$(D2)/render 12000 bench/d2/stress.txt <"$(D2_BANK)" >$(D2)/compare.raw
	$(D2)/obj/Vprobe $(D2)/scalar-image.bin $(D2)/compare.raw bench/d2/stress.txt 12000 1
	$(D2)/obj/Vprobe $(D2)/compiler-image.bin $(D2)/compare.raw bench/d2/stress.txt 12000 1

.PHONY: d2-matrix
d2-matrix: $(D2_ELFS) $(D2_BANK) $(D2)/render d2-probe
	$(D2)/render 12000 bench/d2/stress.txt <"$(D2_BANK)" >$(D2)/matrix.raw
	set -e; for v in $(D2_VARIANTS); do \
		echo "D2 $$v"; \
		base=$(D2)/$$v; \
		$(CROSS)objcopy -O binary $$base.elf $$base-code.bin; \
		python3 bench/d2/bank.py "$(D2_BANK)" $$base-code.bin $$base-image.bin; \
		$(D2)/obj/Vprobe $$base-image.bin $(D2)/matrix.raw bench/d2/stress.txt 12000 1 >$$base.log; \
		cat $$base.log; \
	done
	awk -F'deepest_write=' '/PASS FAST/ && $$2+0 >= 256 { hit=1 } END { exit !hit }' $(D2)/trap.log

$(D2)/render-multi: $(D2_SRC) src/d2_sequence.h bench/d2/render.c | $(D2)
	$(CC) $(CFLAGS) -DD2_MULTI src/d2.c bench/d2/render.c -o $@

.PHONY: d2-multi d2-multi-test
d2-multi: $(D2)/multi.elf $(D2_BANK)
	$(CROSS)objcopy -O binary $< $(D2)/multi-code.bin
	python3 -B bench/multi.py "$(D2_BANK)" $(D2)/multi-code.bin $(D2)/multi.bin $(if $(D2_PLAN),"$(D2_PLAN)")

d2-multi-test: $(D2)/fixture.bank d2 d2-multi $(D2)/render $(D2)/render-multi d2-probe
	python3 -B tests/d2_multi.py "$(D2_BANK)" "$(D2_PLAN)"

$(D2)/render-standard: $(D2_SRC) src/d2_sequence.h src/d2_scene.h src/d2_room.h bench/d2/render.c | $(D2)
	$(CC) $(CFLAGS) -DD2_MULTI -DD2_SCENES -DSOUNDV_STANDARD src/d2.c bench/d2/render.c -o $@

$(D2)/render-scene: $(D2_SRC) src/d2_sequence.h src/d2_scene.h bench/d2/render.c | $(D2)
	$(CC) $(CFLAGS) -DD2_MULTI -DD2_SCENES src/d2.c bench/d2/render.c -o $@

.PHONY: d2-scene d2-scene-test
d2-scene: $(D2)/scene.elf $(D2_BANK)
	$(CROSS)objcopy -O binary $< $(D2)/scene-code.bin
	python3 -B bench/multi.py "$(D2_BANK)" $(D2)/scene-code.bin $(D2)/scene.bin $(if $(D2_PLAN),"$(D2_PLAN)")

$(D2)/test-commands: $(D2_SRC) src/d2_sequence.h src/d2_scene.h tests/test_d2_commands.c | $(D2)
	$(CC) $(CFLAGS) -DD2_MULTI -DD2_SCENES src/d2.c tests/test_d2_commands.c -o $@

.PHONY: d2-scene-host-test
d2-scene-host-test: $(D2)/test-commands $(D2)/render-scene $(D2)/fixture.bank
	$(D2)/test-commands
	python3 -B tests/d2_scene.py --host-only

d2-scene-test: d2-scene-host-test d2-scene d2-probe
	python3 -B tests/d2_scene.py
