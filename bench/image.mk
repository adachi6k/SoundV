# Build with normal firmware flags and retain the original symbols.
IMG := build/images
STD_ELF := build/standard/soundv.elf
.PHONY: standard-image
standard-image: $(STD_ELF)

# The standard score never writes diagnostic scene artifacts. Share only
# the read-only engine target within make's dependency graph.
build/standard/reference.bin: $(D2)/scene.elf demo-bank
	$(CROSS)objcopy -O binary $< build/standard/scene-code.bin
	python3 -B bench/multi.py build/standard/source.bank build/standard/scene-code.bin $@ build/standard/plan.json

$(STD_ELF): build/standard/reference.bin
$(STD_ELF): RAW := build/standard/reference.bin
$(STD_ELF): IMAGE_PROFILE := d2scene
$(STD_ELF): IMAGE_FLAGS := -DSOUNDV_STANDARD

.PHONY: images image-test game-images
images: game-images $(IMG)/d2.elf $(IMG)/d2multi.elf $(IMG)/d2scene.elf
game-images: $(IMG)/game16.elf $(IMG)/game32.elf
.PHONY: $(IMG)/game16.elf $(IMG)/game32.elf

$(IMG)/game16.elf: RAM_BYTES := 16384
$(IMG)/game32.elf $(IMG)/d2.elf $(IMG)/d2multi.elf $(IMG)/d2scene.elf $(STD_ELF): RAM_BYTES := 32768
$(IMG)/game16.elf $(IMG)/game32.elf: GEN := 1
$(IMG)/game16.elf $(IMG)/game32.elf: ENGINE = $(GAME_FLAGS) bench/start.S src/game_audio.c
$(IMG)/game16.elf $(IMG)/game32.elf: RAW := build/game/game.bin
$(IMG)/game16.elf $(IMG)/game32.elf: build/game/game.bin
$(IMG)/d2.elf: GEN := 2
$(IMG)/d2.elf: ENGINE = $(D2_STREAM_FLAGS) bench/start.S src/d2_control.c src/d2_stream.S
$(IMG)/d2.elf: RAW := build/d2/audio.bin
$(IMG)/d2.elf: d2
$(IMG)/d2multi.elf: GEN := 3
$(IMG)/d2multi.elf: ENGINE = $(D2_STREAM_FLAGS) -DD2_MULTI bench/start.S src/d2_control.c src/d2_stream.S
$(IMG)/d2multi.elf: RAW := build/d2/multi.bin
$(IMG)/d2multi.elf: d2-multi
$(IMG)/d2scene.elf $(STD_ELF): GEN := 4
$(IMG)/d2scene.elf $(STD_ELF): ENGINE = $(D2_STREAM_FLAGS) -DD2_MULTI -DD2_SCENES bench/start.S src/d2_control.c src/d2_stream.S
$(IMG)/d2scene.elf: RAW := build/d2/scene.bin
$(IMG)/d2scene.elf: d2-scene

$(IMG)/game16.elf $(IMG)/game32.elf $(IMG)/d2.elf $(IMG)/d2multi.elf $(IMG)/d2scene.elf $(STD_ELF): bench/image.S bench/image.mk bench/image.py | lm
	mkdir -p $(@D)
	$(CROSS)gcc $(ENGINE) $(IMAGE_FLAGS) -DGENERATION=$(GEN) -DRAM_BYTES=$(RAM_BYTES) \
	  -DRAM_CRC=$$(python3 -c 'import zlib; print(zlib.crc32(open("$(RAW)","rb").read().ljust($(RAM_BYTES), b"\0")))') \
	  bench/image.S -o $@.tmp
	python3 -B bench/image.py $(or $(IMAGE_PROFILE),$(@F:.elf=)) $@.tmp $(@:.elf=.bin) --cpu $(if $(filter 2 3 4,$(GEN)),small-dsp,small) --compare $(RAW)
	mv $@.tmp $@

image-test: images
	python3 -B tests/image_cases.py
