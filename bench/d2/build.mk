D2 := build/d2
D2_BANK ?= $(D2)/fixture.bank
D2_FLAGS := -std=c11 -Wall -Wextra -Werror -Os -fwhole-program \
            -march=rv32i_zmmul_zba -mabi=ilp32 -ffreestanding -mno-relax -msmall-data-limit=0 \
            -fstack-usage -nostdlib -DSV_CLEAR_BSS -DSV_STACK_TOP=0x80008000 -T bench/d2/engine.ld
D2_SRC := src/d2.c src/d2.h src/d2_mix.h src/d2_effects.h

$(D2):
	mkdir -p $@

$(D2)/render: $(D2_SRC) bench/d2/render.c | $(D2)
	$(CC) $(CFLAGS) src/d2.c bench/d2/render.c -o $@

$(D2)/fixture.bank: bench/d2/bank.py | $(D2)
	python3 $< $@

$(D2)/engine.elf: $(D2_SRC) bench/start.S bench/d2/engine.ld bench/d2/build.mk | $(D2)
	$(CROSS)gcc $(D2_FLAGS) bench/start.S src/d2.c -o $@
	$(CROSS)size $@
	$(CROSS)objdump -d $@ >$(D2)/engine.dis

.PHONY: d2 d2-test
d2: $(D2)/engine.elf $(D2_BANK)
	$(CROSS)objcopy -O binary $< $(D2)/engine.bin
	python3 bench/d2/bank.py $(D2_BANK) $(D2)/engine.bin $(D2)/audio.bin

d2-probe: rtl | $(D2)
	verilator --cc --exe --build -j 4 --Mdir $(D2)/obj --top probe -f build/rtl/soundv.f bench/d2/probe.sv $(CURDIR)/bench/d2/check.cpp

.PHONY: d2-probe d2-compare
d2-test: d2 $(D2)/render $(D2)/fixture.bank d2-probe
	bash bench/d2/check.sh "$(D2_BANK)"

# Change only the mixer. Both firmware builds retain Zilx and Zicond.
d2-compare: d2 $(D2)/render d2-probe
	$(CROSS)gcc $(D2_FLAGS) -DD2_SCALAR bench/start.S src/d2.c -o $(D2)/scalar.elf
	$(CROSS)objcopy -O binary $(D2)/scalar.elf $(D2)/scalar.bin
	python3 bench/d2/bank.py "$(D2_BANK)" $(D2)/scalar.bin $(D2)/scalar-image.bin
	$(D2)/render 12000 bench/d2/stress.txt <"$(D2_BANK)" >$(D2)/compare.raw
	$(D2)/obj/Vprobe $(D2)/scalar-image.bin $(D2)/compare.raw bench/d2/stress.txt 12000 1
	$(D2)/obj/Vprobe $(D2)/audio.bin $(D2)/compare.raw bench/d2/stress.txt 12000 1
