# Build with normal firmware flags and retain the original symbols.
IMG := build/images
STD_ELF := build/standard/soundv.elf
CUSTOM_ELF := build/custom/soundv.elf
STANDARD_IMAGES := $(STD_ELF) $(CUSTOM_ELF)
.PHONY: standard-image standard-custom-image custom-bank
standard-custom-image: $(CUSTOM_ELF)

# Always repack, even if the caller switches to an older input file.
custom-bank: $(D2)/standard.elf $(D2_BANK) $(D2_PLAN)
	mkdir -p build/custom
	$(CROSS)objcopy -O binary $< build/custom/scene-code.bin
	python3 -B bench/multi.py "$(D2_BANK)" build/custom/scene-code.bin build/custom/reference.bin $(if $(D2_PLAN),"$(D2_PLAN)")

$(CUSTOM_ELF): custom-bank
$(CUSTOM_ELF): RAW := build/custom/reference.bin
$(CUSTOM_ELF): IMAGE_FLAGS := -DSOUNDV_STANDARD -DSOUNDV_CUSTOM_BANK
standard-image: $(STD_ELF)

# Keep the standard and diagnostic scene objects separate.
build/standard/reference.bin: $(D2)/standard.elf demo-bank
	$(CROSS)objcopy -O binary $< build/standard/scene-code.bin
	python3 -B bench/multi.py build/standard/source.bank build/standard/scene-code.bin $@ build/standard/plan.json

$(STD_ELF): build/standard/reference.bin
$(STD_ELF): RAW := build/standard/reference.bin
$(STANDARD_IMAGES): IMAGE_PROFILE := d2scene
$(STD_ELF): IMAGE_FLAGS := -DSOUNDV_STANDARD

.PHONY: images image-test game-images
images: game-images $(IMG)/d2.elf $(IMG)/d2multi.elf $(IMG)/d2scene.elf
game-images: $(IMG)/game16.elf $(IMG)/game32.elf
.PHONY: $(IMG)/game16.elf $(IMG)/game32.elf

$(IMG)/game16.elf: RAM_BYTES := 16384
$(IMG)/game32.elf $(IMG)/d2.elf $(IMG)/d2multi.elf $(IMG)/d2scene.elf $(STANDARD_IMAGES): RAM_BYTES := 32768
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
$(IMG)/d2scene.elf $(STANDARD_IMAGES): GEN := 4
$(IMG)/d2scene.elf $(STANDARD_IMAGES): ENGINE = $(D2_STREAM_FLAGS) -DD2_MULTI -DD2_SCENES bench/start.S src/d2_control.c src/d2_stream.S
$(IMG)/d2scene.elf: RAW := build/d2/scene.bin
$(IMG)/d2scene.elf: d2-scene

$(IMG)/game16.elf $(IMG)/game32.elf $(IMG)/d2.elf $(IMG)/d2multi.elf $(IMG)/d2scene.elf $(STANDARD_IMAGES): bench/image.S bench/image.mk bench/image.py | lm
	mkdir -p $(@D)
	$(CROSS)gcc $(ENGINE) $(IMAGE_FLAGS) -DGENERATION=$(GEN) -DRAM_BYTES=$(RAM_BYTES) \
	  -DRAM_CRC=$$(python3 -c 'import zlib; print(zlib.crc32(open("$(RAW)","rb").read().ljust($(RAM_BYTES), b"\0")))') \
	  bench/image.S -o $@.tmp
	python3 -B bench/image.py $(or $(IMAGE_PROFILE),$(@F:.elf=)) $@.tmp $(@:.elf=.bin) --cpu $(if $(filter 2 3 4,$(GEN)),small-dsp,small) --compare $(RAW)
	mv $@.tmp $@

image-test: images
	python3 -B tests/image_cases.py
