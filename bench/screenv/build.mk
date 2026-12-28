SCREENV ?= ../ScreenV
SD := build/screen
SB := bench/screenv
SOURCES := src/mixer.c src/synth.c
HEADERS := src/mixer.h src/synth.h $(SD)/tables.h
$(SD):
	mkdir -p $@
$(SD)/tables.h: $(SB)/tables.py | $(SD)
	python3 $< >$@
$(SD)/pcm.bin $(SD)/pcm.ref: CFLAGS += -DPCM_ONLY
$(SD)/%.bin: $(SOURCES) $(HEADERS) $(SB)/firmware.c bench/link.ld bench/start.S $(SB)/build.mk
	$(CROSS)gcc $(CFLAGS) $(RV) -I$(SD) -nostdlib -T bench/link.ld bench/start.S $(SB)/firmware.c $(SOURCES) -o $(SD)/$*.elf
	$(CROSS)objcopy -O binary $(SD)/$*.elf $@
	$(CROSS)size $(SD)/$*.elf
$(SD)/%.ref: $(SOURCES) $(HEADERS) $(SB)/reference.c $(SB)/build.mk
	$(CC) $(CFLAGS) -I$(SD) $(SB)/reference.c $(SOURCES) -o $@
$(SD)/images.h: $(SD)/pcm.bin $(SD)/combo.bin $(SB)/images.py
	python3 $(SB)/images.py >$@
.PHONY: audio-fw screen-model audio-model
audio-fw: $(SD)/images.h $(SD)/combo.ref $(SD)/pcm.ref
audio-model: | $(SD)
	bash bench/rtl.sh sound small4
screen-model: audio-model audio-fw
	python3 $(SB)/overlay.py $(SCREENV)
	$(CROSS)gcc -march=rv32im -mabi=ilp32 -Os -ffreestanding -nostdlib -Wall -Wextra -Werror -Wl,--no-relax -Isrc -I$(SB) -I$(SD) -T $(SCREENV)/sim/ram.ld $(SCREENV)/sim/start.S $(SD)/demo.c -o $(SD)/demo.elf
	$(CROSS)objcopy -O verilog --verilog-data-width=4 --change-addresses=-0x20000000 $(SD)/demo.elf $(SD)/demo.hex
	$(MAKE) -C $(SCREENV) -f $(abspath $(SB)/screen.mk) SOUNDV=$(CURDIR) BUILD=$(abspath $(SD)) overlay

.PHONY: audio-test screen-test audio-area
audio-test: audio-model audio-fw
	python3 $(SB)/check.py profile >$(SD)/measure.txt
	cat $(SD)/measure.txt
audio-area:
	bash bench/rtl.sh sound-area small4
screen-test: screen-model
	mkdir -p $(SD)/frames
	$(SD)/audio-obj/Vscreenv_sim +hex=$(SD)/demo.hex $(SD)/frames 3 $(SCREENV)/sim/cube.fnv >$(SD)/run.log
	grep -E '^RGB |^PASS ' $(SD)/run.log
	python3 $(SB)/check.py integrated
