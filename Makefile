.DEFAULT_GOAL := demo
CROSS ?= riscv64-unknown-elf-
CFLAGS = -std=c11 -O2 -Wall -Wextra -Werror -Isrc
RV = -march=rv32im -mabi=ilp32 -mno-relax -msmall-data-limit=0 -ffreestanding -fstack-usage
.PHONY: all test sim bench synth
all: $(foreach n,4 8 16 32,build/$(n).elf build/$(n).hex build/$(n).host)
build:
	mkdir -p build
build/%.elf build/%.hex build/%.host &: Makefile bench/fixture.h src/mixer.c bench/main.c src/mixer.h bench/link.ld bench/start.S | build
	$(CROSS)gcc $(CFLAGS) $(RV) -DCHANNELS=$* -nostdlib -T bench/link.ld bench/start.S bench/main.c src/mixer.c -o build/$*.elf
	$(CROSS)objcopy -O verilog --verilog-data-width=4 build/$*.elf build/$*.hex
	sed -i 's/^@20000000/@00000000/' build/$*.hex
	$(CC) $(CFLAGS) -DCHANNELS=$* bench/main.c src/mixer.c -o build/$*.host
test: build/screen/tables.h d2-scene-host-test | build
	python3 -B tests/test_d2_audit.py
	python3 -B tests/test_gowin_report.py
	$(CC) $(CFLAGS) tests/test_host.c -o build/test-host
	build/test-host
	$(CC) $(CFLAGS) -DSV_RAM_KIB=16 tests/test_host.c -o build/test-host-16
	build/test-host-16
	$(CC) $(CFLAGS) tests/test_standard.c -o build/test-standard
	build/test-standard
	$(CC) $(CFLAGS) tests/test_d2.c src/d2.c -o build/test-d2
	build/test-d2
	$(CC) $(CFLAGS) tests/test_d2_host.c -o build/test-d2-host
	build/test-d2-host
	$(CC) $(CFLAGS) tests/test_mixer.c src/mixer.c -o build/test
	build/test
	$(CC) $(CFLAGS) -Ibuild/screen tests/test_synth.c src/mixer.c src/synth.c -o build/test-synth
	build/test-synth
sim:
	bash bench/rtl.sh sim
bench: all sim build/vectors
	python3 bench/profile.py $(CROSS)
synth:
	bash bench/rtl.sh synth

.PHONY: area compare
VARIANTS = raw direct zmmul hier
.PHONY: $(VARIANTS)
$(VARIANTS):
	bash bench/rtl.sh synth $@
area: synth $(VARIANTS)
	python3 bench/area.py
build/trap.hex: tests/zmmul.S bench/link.ld | build
	$(CROSS)gcc -march=rv32im_zicsr -mabi=ilp32 -mno-relax -nostdlib -T bench/link.ld $< -o build/trap.elf
	$(CROSS)objcopy -O verilog --verilog-data-width=4 build/trap.elf $@
	sed -i 's/^@20000000/@00000000/' $@
compare: bench build/trap.hex
	set -e; for v in direct zmmul; do \
		bash bench/rtl.sh sim $$v; \
		python3 bench/profile.py $(CROSS) build/$$v/obj/Vtb; \
	done
	build/zmmul/obj/Vtb +hex=build/trap.hex >build/zmmul/trap.log
	grep -qx 'result 00000001' build/zmmul/trap.log

.PHONY: pcm
build/vectors: bench/pcm/vectors.c bench/fixture.h src/mixer.c src/mixer.h | build
	$(CC) $(CFLAGS) bench/pcm/vectors.c src/mixer.c -o $@
pcm: build/vectors
	bash bench/pcm/run.sh
	python3 bench/area.py pcm

COMPACT = zmmul wb fetch fetch4 minimalcsr small dual4 small4
.PHONY: compact-area compact-test $(COMPACT) $(addprefix test-,$(COMPACT))
$(filter-out zmmul,$(COMPACT)):
	bash bench/rtl.sh synth $@
compact-area: $(COMPACT)
	python3 bench/area.py compact

build/minimal.hex: CPPFLAGS += -DMINIMAL
build/compact.hex build/minimal.hex: tests/compact.S bench/link.ld | build
	$(CROSS)gcc $(CPPFLAGS) -march=rv32im_zicsr -mabi=ilp32 -mno-relax -nostdlib -T bench/link.ld $< -o $(@:.hex=.elf)
	$(CROSS)objcopy -O verilog --verilog-data-width=4 $(@:.hex=.elf) $@
	sed -i 's/^@20000000/@00000000/' $@
compact-test: $(addprefix test-,$(COMPACT))
$(addprefix test-,$(COMPACT)): test-%: all build/vectors build/trap.hex build/compact.hex build/minimal.hex
	bash bench/rtl.sh sim $*
	python3 bench/profile.py $(CROSS) build/$*/obj/Vtb >build/$*/profile.txt
	grep -E '^[0-9]+ [0-9]+\.' build/$*/profile.txt
	python3 tests/wb_stress.py $(CROSS) build/$*/obj/Vtb
	set -e; for t in trap $(if $(filter minimalcsr small dual4 small4,$*),minimal,compact); do \
		build/$*/obj/Vtb +hex=build/$$t.hex >build/$*/$$t.log; \
		grep -qx 'result 00000001' build/$*/$$t.log; \
	done

.PHONY: embedded-area embedded-test small4e
small4e:
	bash bench/rtl.sh synth small4e
embedded-area: small4 small4e
	python3 bench/area.py embedded

ERFLAGS = -march=rv32e_zmmul -mabi=ilp32e $(filter-out -march=% -mabi=%,$(RV))
build/rv32e/%.elf build/rv32e/%.hex &: Makefile bench/fixture.h src/mixer.c bench/main.c src/mixer.h bench/link.ld bench/start.S | build
	mkdir -p build/rv32e
	$(CROSS)gcc $(CFLAGS) $(ERFLAGS) -DCHANNELS=$* -nostdlib -T bench/link.ld bench/start.S bench/main.c src/mixer.c -o build/rv32e/$*.elf
	$(CROSS)objcopy -O verilog --verilog-data-width=4 build/rv32e/$*.elf build/rv32e/$*.hex
	sed -i 's/^@20000000/@00000000/' build/rv32e/$*.hex

build/rv32e-trap.hex: tests/rv32e.S bench/link.ld | build
	$(CROSS)gcc -march=rv32im_zicsr -mabi=ilp32 -mno-relax -nostdlib -T bench/link.ld $< -o build/rv32e-trap.elf
	$(CROSS)objcopy -O verilog --verilog-data-width=4 build/rv32e-trap.elf $@
	sed -i 's/^@20000000/@00000000/' $@
embedded-test: test-small4 build/rv32e-trap.hex $(foreach n,4 8 16 32,build/rv32e/$(n).hex)
	bash bench/rtl.sh sim small4e
	python3 bench/profile.py $(CROSS) build/small4e/obj/Vtb build/rv32e >build/small4e/profile.txt
	grep -E '^[0-9]+ [0-9]+\.' build/small4e/profile.txt
	python3 tests/wb_stress.py $(CROSS) build/small4e/obj/Vtb rv32e
	build/small4e/obj/Vtb +hex=build/rv32e-trap.hex >build/small4e/trap.log
	grep -qx 'result 00000001' build/small4e/trap.log

include bench/screenv/build.mk

.PHONY: hdmi hdmi-test
hdmi hdmi-test: build/screen/combo.bin build/screen/combo.ref
	SCREENV=$(SCREENV) bash bench/hdmi/build.sh $(if $(filter hdmi-test,$@),test,board)

.PHONY: console138k
console138k: build/screen/combo.bin
	SCREENV=$(SCREENV) bash bench/hdmi/build.sh console138k

.PHONY: console138k-test
console138k-test: build/screen/combo.bin build/screen/combo.ref
	SCREENV=$(SCREENV) bash bench/hdmi/build.sh console138k-test

.PHONY: console138k-sram
console138k-sram:
	python3 bench/hdmi/console138k/program.py

# Music player and HDMI board demo. Keep the original oscillator tests separate.
.PHONY: recital recital-inputs recital-test recital-138k
recital:
	CROSS=$(CROSS) bash bench/music/build.sh
recital-inputs: recital console138k-test
	bash bench/hdmi/console138k/diagnostic/build.sh "$(CONSOLE_BOARD)" show --generate-only
	python3 bench/music/board.py
recital-test: recital-inputs
	CROSS=$(CROSS) bash bench/music/sim.sh
recital-138k: recital-inputs
	bash bench/music/route.sh

.PHONY: loader-test loader-inputs loader-138k
loader-test:
	mkdir -p build/loader
	iverilog -g2012 -s tb -o build/loader/test bench/loader/loader.sv bench/loader/test.sv
	vvp build/loader/test
	python3 -m unittest discover -s bench/loader
loader-inputs: recital-inputs
	python3 bench/loader/board.py
loader-138k: loader-test loader-inputs
	bash bench/music/route.sh loader

.PHONY: ridge ridge-test
ridge:
	CROSS=$(CROSS) bash bench/ridge/build.sh
ridge-test: ridge audio-model
	CROSS=$(CROSS) python3 bench/ridge/profile.py
include bench/game/game.mk

CONSOLE_BOARD ?= $(CONSOLE_ROOT)/fpga/console138k

.PHONY: check
check: test game-host
	python3 -m unittest discover -s tests

.PHONY: package package-test
package: lm
	bash rtl/package.sh

package-test: package game-images game-demo
	verilator --binary -j 4 --Mdir build/release/obj --top tb_soundv build/release/soundv.sv tests/tb_soundv.sv
	build/release/obj/Vtb_soundv
	CROSS=$(CROSS) bash tests/boot.sh build/release build/release/soundv.sv
	@bash -ec 'source rtl/files.sh; soundv_sources; verilator --lint-only --top soundv -DSYNTHESIS -I"$$lm/src" "$${files[@]}" build/release/soundv.sv'

.PHONY: rtl rtl-test
rtl:
	bash rtl/files.sh build/rtl

rtl-test: rtl
	verilator --binary -j 4 -Wno-fatal --Mdir build/rtl/obj --top tb_soundv -f build/rtl/soundv.f tests/tb_soundv.sv
	build/rtl/obj/Vtb_soundv

.PHONY: pr-test release-test
pr-test release-test: | build
	bash -o pipefail -c 'bash tests/regression.sh $(@:-test=) 2>&1 | tee build/$@.log'

.PHONY: example-test
example-test: game rtl
	$(CC) $(CFLAGS) -c examples/minimal/player.c -o build/rtl/player.o
	verilator --cc --exe --build -j 4 --top top -GRAM_KIB=16 -GCLOCK_KHZ=27000 --Mdir build/rtl/minimal -f build/rtl/soundv.f examples/minimal/top.sv -CFLAGS "-I$(CURDIR)/src -I$(CURDIR)/examples/minimal" $(CURDIR)/tests/minimal.cpp $(CURDIR)/build/rtl/player.o
	build/rtl/minimal/Vtop

.PHONY: lm
lm:
	bash rtl/setup.sh

GOWIN_SIM ?= /opt/gowin_edu/IDE/simlib/gw1n/prim_sim.v
.PHONY: ram-test
RAM_KIB ?= 32
RAM_SUFFIX = $(if $(filter 0,$(SMALL_DSP)),-small)$(if $(filter 32,$(RAM_KIB)),-32)
RAM_DIR = build/ram$(RAM_SUFFIX)
RAM_AREA = build/screen$(RAM_SUFFIX)
ram-test: audio-area
	python3 tests/mapped_ram.py $(or $(SMALL_DSP),1) $(RAM_KIB) $(RAM_AREA)
	mkdir -p $(RAM_DIR)
	$(CROSS)gcc -DRAM_KIB=$(RAM_KIB) -march=rv32i -mabi=ilp32 -nostdlib -Wl,-Ttext=0x80000000,--build-id=none tests/ram.S -o $(RAM_DIR)/ram.elf
	$(CROSS)objcopy -O verilog --verilog-data-width=4 --change-addresses=-0x80000000 --pad-to=$$((1024 * $(RAM_KIB))) $(RAM_DIR)/ram.elf $(RAM_DIR)/image.hex
	yosys -q -p 'read_json $(RAM_AREA)/sound.json; write_verilog -noattr $(RAM_DIR)/net.v'
	iverilog -g2012 -s ram_tb -Pram_tb.WORDS=$$((256 * $(RAM_KIB))) -Pram_tb.CLOCK_KHZ=$(or $(CLOCK_KHZ),50000) -o $(RAM_DIR)/sim tests/ram_tb.sv $(RAM_DIR)/net.v "$(GOWIN_SIM)"
	vvp $(RAM_DIR)/sim +image=$(RAM_DIR)/image.hex

include bench/d2/build.mk
include bench/d2/audit.mk

include bench/image.mk

include bench/d2/preview.mk

include bench/standard/demo.mk

.PHONY: standard-image
standard-image: demo-bank
	$(MAKE) build/images/d2scene.elf D2_BANK=build/standard/source.bank D2_PLAN=build/standard/plan.json
	cp build/images/d2scene.elf build/standard/soundv.elf
	cp build/images/d2scene.bin build/standard/soundv.bin

.PHONY: standard-audit standard-long-test
standard-audit standard-long-test: demo standard-image d2-probe
	python3 -B tests/standard_audit.py $(if $(filter standard-long-test,$@),--full)
include bench/standard/example.mk
