GAME := build/game
$(GAME):
	mkdir -p $@
$(GAME)/song.h: bench/ridge/score.py | $(GAME)
	python3 $< $(GAME)
$(GAME)/bank.bin: bench/game/bank.c $(GAME)/song.h src/game_audio.h
	$(CC) $(CFLAGS) -I$(GAME) $< -o $(GAME)/bank
	$(GAME)/bank >$@
$(GAME)/engine.bin: src/game_audio.c src/game_audio.h bench/start.S bench/game/engine.ld bench/game/game.mk | $(GAME)
	$(CROSS)gcc $(CFLAGS) $(filter-out -march=%,$(RV)) -march=rv32i_zmmul -DSV_CLEAR_BSS -nostdlib -T bench/game/engine.ld bench/start.S $< -o $(GAME)/engine.elf
	$(CROSS)size $(GAME)/engine.elf
	$(CROSS)objcopy -O binary $(GAME)/engine.elf $@
$(GAME)/game.bin: $(GAME)/engine.bin $(GAME)/bank.bin bench/game/pack.py
	python3 bench/game/pack.py $(filter %.bin,$^) $@
.PHONY: game game-test game-long-test game-model
game: $(GAME)/game.bin
game-model: game game-host
	$(CC) $(CFLAGS) -DHOST -c src/game_audio.c -o $(GAME)/reference.o
	bash bench/rtl.sh game small4
game-test: game-model
	$(GAME)/obj/Vsound
game-long-test: game-model
	$(GAME)/obj/Vsound --long

.PHONY: game-host game-demo
game-host: $(GAME)/bank.bin
	$(CC) $(CFLAGS) -DHOST -fsanitize=undefined,bounds -fno-sanitize-recover=all src/game_audio.c tests/test_game.c -o $(GAME)/check
	$(GAME)/check
game-demo: $(GAME)/bank.bin
	$(CC) $(CFLAGS) -DHOST src/game_audio.c bench/game/demo.c -o $(GAME)/demo
	$(GAME)/demo <$(GAME)/bank.bin >$(GAME)/demo.raw
	python3 -c 'import wave,pathlib; w=wave.open("build/game/demo.wav","wb"); w.setparams((2,2,48000,0,"NONE","")); w.writeframes(pathlib.Path("build/game/demo.raw").read_bytes()); w.close()'

.PHONY: boot-test
boot-test: game game-demo rtl
	verilator --cc --exe --build -j 4 --top soundv -GCLOCK_KHZ=27000 --Mdir build/rtl/boot -f build/rtl/soundv.f $(CURDIR)/tests/boot.cpp
	build/rtl/boot/Vsoundv

.PHONY: audio-preview
FFMPEG ?= ffmpeg
audio-preview: game-demo
	"$(FFMPEG)" -nostdin -loglevel error -y -i $(GAME)/demo.wav -c:a libmp3lame -b:a 192k -metadata title="SoundV stereo demo" $(GAME)/demo.mp3

.PHONY: video-preview
video-preview: game-demo
	$(CC) $(CFLAGS) -DHOST bench/game/monitor.c -o $(GAME)/monitor
	$(GAME)/monitor <$(GAME)/bank.bin >$(GAME)/monitor.raw 2>$(GAME)/notes.txt
	cmp $(GAME)/demo.raw $(GAME)/monitor.raw
	python3 bench/game/monitor.py $(GAME) "$(FFMPEG)"
