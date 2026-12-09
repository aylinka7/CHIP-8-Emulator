# Game compatibility notes

Tested with `py src\viewer.py roms\<game>.ch8` (default steps per frame).
Controls are taken from the CHIP-8 Archive description of each game.
CHIP-8 keys are translated to keyboard keys with our key map
(1234 / QWER / ASDF / ZXCV = 123C / 456D / 789E / A0BF).

| Game | Result | Controls (CHIP-8 key = keyboard key) |
|---|---|---|
| superpong | playable | 6 (E) serves; 7 (A) and 9 (D) move the paddle; F starts from the title |
| wonkypong | not supported | Uses XO-CHIP opcode F002; the emulator stops with NotImplementedError |
| br8kout | playable | 7 (A) and 9 (D) move the paddle |
| snake | not supported | Uses Super-CHIP opcode FX85; the emulator stops with NotImplementedError |
| spacejam | playable | Any key starts; 5 (W) up, 7 (A) left, 8 (S) down, 9 (D) right |
| flightrunner | playable | 7 (A) left, 9 (D) right |
| dodge | playable | The archive lists no keys; dodging asteroids (56-byte program) |
| mini-lights-out | playable | All 16 keys form the grid, laid out like the keypad; press a key to toggle that light |

## Notes
- All eight games run on our emulator without errors.
- Display wait is not implemented (see the quirks test result in the README);
  this does not affect these games.