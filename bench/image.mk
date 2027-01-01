# Build with normal firmware flags and retain the original symbols.
IMG := build/images
.PHONY: images image-test game-images
images: game-images $(IMG)/d2.elf
game-images: $(IMG)/game16.elf $(IMG)/game32.elf
.PHONY: $(IMG)/game16.elf $(IMG)/game32.elf

$(IMG)/game16.elf: RAM_BYTES := 16384
$(IMG)/game32.elf $(IMG)/d2.elf: RAM_BYTES := 32768
$(IMG)/game16.elf $(IMG)/game32.elf: GEN := 1
$(IMG)/game16.elf $(IMG)/game32.elf: ENGINE = $(GAME_FLAGS) bench/start.S src/game_audio.c
$(IMG)/game16.elf $(IMG)/game32.elf: RAW := build/game/game.bin
$(IMG)/game16.elf $(IMG)/game32.elf: build/game/game.bin
$(IMG)/d2.elf: GEN := 2
$(IMG)/d2.elf: ENGINE = $(D2_STREAM_FLAGS) bench/start.S src/d2_control.c src/d2_stream.S
$(IMG)/d2.elf: RAW := build/d2/audio.bin
$(IMG)/d2.elf: d2

$(IMG)/game16.elf $(IMG)/game32.elf $(IMG)/d2.elf: bench/image.S bench/image.mk bench/image.py
	mkdir -p $(IMG)
	$(CROSS)gcc $(ENGINE) -DGENERATION=$(GEN) -DRAM_BYTES=$(RAM_BYTES) \
	  -DRAM_CRC=$$(python3 -c 'import zlib; print(zlib.crc32(open("$(RAW)","rb").read().ljust($(RAM_BYTES), b"\0")))') \
	  bench/image.S -o $@.tmp
	python3 bench/image.py $(@F:.elf=) $@.tmp $(@:.elf=.bin) --cpu $(if $(filter 2,$(GEN)),small-dsp,small) --compare $(RAW)
	mv $@.tmp $@

image-test: images
	python3 -B tests/image_cases.py
