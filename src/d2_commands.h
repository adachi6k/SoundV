#pragma once

// Scene wire opcodes (high byte). The legacy game firmware uses a different protocol.
enum {
  D2_PLAY = 1,
  D2_PAUSE = 2,
  D2_EFFECT = 3,
  D2_VOLUME = 4,
  D2_RESUME = 5,
  D2_FADE = 6,
  D2_STOP = 7,
  D2_SONG = 16,
  D2_SCENE = 17,
  D2_JINGLE = 18,
  D2_LAYERS = 19,
  D2_ROOM = 20
};

enum { D2_WARNING = 20 };
