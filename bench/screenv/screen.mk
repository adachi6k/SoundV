# Invoked from the read-only ScreenV root. All outputs go to SoundV.
include Makefile
SOUNDOUT := $(BUILD)/audio-obj
AUDIO_SIM := $(subst sim/screenv_sim.sv,$(BUILD)/screenv_sim.sv,$(SIM))
.PHONY: overlay
overlay: $(SOUNDOUT)/Vscreenv_sim.mk
	$(MAKE) -C $(SOUNDOUT) -f Vscreenv_sim.mk -j4 Vscreenv_sim \
		--eval='Vscreenv_sim: $(BUILD)/sound-obj/Vsound__ALL.a'

$(SOUNDOUT)/Vscreenv_sim.mk: $(AUDIO_SIM) $(BUILD)/video.cpp $(SOUNDV)/bench/screenv/screen.mk
	verilator --cc --exe $(FLAGS) --Mdir $(SOUNDOUT) $(abspath $(AUDIO_SIM)) $(BUILD)/video.cpp \
		-CFLAGS "-I$(SOUNDV)/bench/screenv -I$(BUILD)/sound-obj" \
		-LDFLAGS "$(BUILD)/sound-obj/Vsound__ALL.a -lpng"
