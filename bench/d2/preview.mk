# Host-only listening tools. Keep ffmpeg optional for ordinary host tests.
.PHONY: d2-preview d2-preview-test
d2-preview: $(D2)/render-multi
	python3 -B bench/d2_preview.py

d2-preview-test: $(D2)/render-multi $(D2)/render-scene
	python3 -B tests/d2_preview.py

.PHONY: d2-preview-scene
d2-preview-scene: $(D2)/render-scene
	python3 -B bench/d2_preview.py --profile scene --name scenes \
	  --plan tests/fixtures/d2-preview/plan.json --events tests/fixtures/d2-preview/events.txt \
	  --origin "SoundV generated diagnostic bank and scene events"
