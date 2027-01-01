# Inputs shared by the PC demo and the 32 KiB firmware.
STD_DEMO := build/standard
.PHONY: demo-bank demo
demo-bank: $(STD_DEMO)/source.bank $(STD_DEMO)/packed.bank $(STD_DEMO)/plan.json $(STD_DEMO)/events.txt
$(STD_DEMO)/source.bank $(STD_DEMO)/packed.bank $(STD_DEMO)/plan.json $(STD_DEMO)/events.txt &: build/game/bank.bin bench/standard/arrange.py bench/multi.py bench/d2/bank.py
	python3 -B bench/standard/arrange.py $< $(STD_DEMO)

demo: demo-bank $(D2)/render-standard
	python3 -B bench/standard/arrange.py --render $(STD_DEMO) $(D2)/render-standard

.PHONY: demo-media
demo-media: demo
	$(CC) $(CFLAGS) -DD2_MULTI -DD2_SCENES -DSOUNDV_STANDARD bench/standard/monitor.c -o $(STD_DEMO)/monitor
	$(STD_DEMO)/monitor 1008000 $(STD_DEMO)/events.txt <$(STD_DEMO)/packed.bank >$(STD_DEMO)/monitor.raw 2>$(STD_DEMO)/trace.txt
	cmp $(STD_DEMO)/mix.raw $(STD_DEMO)/monitor.raw
	python3 -B bench/standard/monitor.py $(STD_DEMO) "$(FFMPEG)"
	"$(FFMPEG)" -nostdin -loglevel error -y -i $(STD_DEMO)/mix.wav -c:a libmp3lame -b:a 192k -metadata title="SoundV scene demo" $(STD_DEMO)/demo.mp3
