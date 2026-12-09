# CHIP-8 Emulator (Team C)
COMP 3021 Computer Architecture, Fall 2026

## Team
- Adinai Temirbekova: CPU (fetch, decode, execute), instruction, CPI and pipeline analysis
- Aylin: console and I/O (window, keyboard, sound, pause/step/reset), cache analysis

## How to run
Requires Python 3 and pygame (`py -m pip install pygame`).

`py src\viewer.py roms\superpong.ch8`

Options:
- `--steps-per-frame N`: CPU instructions executed per frame (project sheet: about 10 to 12)
- `--trace`: print every executed instruction

The window is 640x320: each CHIP-8 pixel is a 10x10 square, drawn in cyan on black.
The program runs at 60 frames per second and both timers tick once per frame.

**Linux / Ubuntu:** every command in this README is written for Windows
PowerShell (`py`, backslashes). On Linux, use `python3` and forward slashes
instead, for example:

```bash
pip install pygame
python3 src/viewer.py roms/superpong.ch8
```

## Controls
Keyboard to CHIP-8 key:

| Keyboard | CHIP-8 key |
|---|---|
| 1 2 3 4 | 1 2 3 C |
| Q W E R | 4 5 6 D |
| A S D F | 7 8 9 E |
| Z X C V | A 0 B F |

Console keys:
- **Space**: pause and resume
- **N**: while paused, execute one instruction and redraw
- **Backspace**: reset (reload the program from the start)

Super Pong: **F** starts, **E** serves the ball, **A** and **D** move the paddle.
Each game uses different keys; see the CHIP-8 Archive description of the game.

## CPU design decisions
- **8XYA (Team C):** VX = VX rotated left by (VY AND 7) bits. VF is not modified,
  because the variant sheet defines only VX. VY is read before VX is written,
  so X = Y works.
- **8XY1, 8XY2, 8XY3:** VF is set to 0 after the operation (project sheet).
- **8XY6, 8XYE:** the shift reads VY, and VF receives the bit shifted out.
- **Flags:** the result and the flag are computed first, VX is written, and VF is
  written last, so instructions with X = F work correctly.
- **7XNN:** no carry flag; the result wraps with `& 0xFF`.
- **DXYN:** the starting position wraps (`% 64`, `% 32`); pixels past the screen
  edge are clipped. VF = 1 if a lit pixel is turned off.
- **FX0A:** if no key is pressed, PC is moved back by 2 so the instruction repeats.
- **FX55 / FX65:** I is increased by X + 1 afterwards (original behaviour),confirmed by the Timendus quirks test (MEMORY: ON, passes).
- **Timers:** decreased once per frame (60 Hz), not once per instruction.

## Trace mode
Tracing prints one line per executed instruction:

`PC=0204 OP=801A I=0000 V=[81 01 00 00 ...]`

PC is the address of the instruction, OP is the opcode, I is the index register
and V lists V0 to VF. The values are shown **before** the instruction runs, so
its effect appears on the next line. Turn it on with `--trace`:

`py src\viewer.py tests\variant_test.ch8 --trace`

A program that ends in a jump to itself repeats its last line forever. Close the
window to stop, or save the output with `> trace.txt`.

## Tests
| Test | Expected result |
|---|---|
| `roms/2-ibm-logo.ch8` | IBM logo appears |
| `roms/3-corax+.ch8` | Every row shows the pass mark |
| `roms/4-flags.ch8` | HAPPY, CARRY and OTHER sections all pass |
| `tests/variant_test.ch8` | Digit 3 (8XYA, VY = 1) |
| `tests/variant_test_mask.ch8` | Digit 3 (VY = 9, so 9 AND 7 = 1) |
| `tests/variant_test_zero.ch8` | Digit 1 (VY = 0, no rotation) |
| `tests/variant_test_vf.ch8` | Digit 5 (VF stays 0x55) |
## Quirks test result (original CHIP-8)
VF reset, memory, clipping, shifting and jumping all pass. Display wait is not
implemented: DXYN draws immediately. This only affects timing, and it keeps the
instruction counts for the performance analysis unaffected.

Details of the 8XYA tests are in `tests/variant_test.md`.
Run any test with `py src\viewer.py <path>`.

## Project layout
- `src/cpu.py`: the CHIP-8 CPU (state, fetch, decode, execute, counters)
- `src/font.py`: built-in font data
- `src/viewer.py`: window, keyboard, sound, pause/step/reset
- `src/text_runner.py`: text-mode runner (prints the screen as characters)
- `roms/`: test ROMs and games
- `tests/`: our 8XYA test programs and explanation

## Analysis games (Week 3)
- `roms/superpong.ch8`: ball and paddle, collision-heavy
- `roms/spacejam.ch8`: sprite-heavy action
- `roms/mini-lights-out.ch8`: logic and arithmetic (puzzle)

Each is run for 2 emulated minutes (7200 frames at 60 FPS) with the same
steps-per-frame setting.

## Cache analysis (Week 3)
- `src/cache_sim.py`: LRU cache simulator (`block = addr // block_size`,
  `set = block % num_sets`, `tag = block // num_sets`). Run with no
  arguments to execute its 4 hand-made self-tests, or
  `py src\cache_sim.py <trace_file> --size 256 --block-size 8 --ways 2`
  for a single configuration.
- `src/run_cache_experiments.py`: sweeps size (16-512B) x block size (2-16B)
  x ways (1/2/4) over `analysis/traces/*.txt`, writes
  `analysis/cache_results.csv` (hits, misses, miss_rate, AMAT).
- `src/make_cache_charts.py`: reads that CSV, saves
  `analysis/cache_miss_rate_<game>.png` (miss rate vs size, one line per
  block size, direct-mapped).
- AMAT = 1 + miss_rate x 40 (miss penalty from the variant sheet).
- Locality findings (spatial and temporal, with numbers) are in
  `analysis/cache_notes.md`.

## Credits
- Test ROMs: Timendus chip8-test-suite
- Games: John Earnest's CHIP-8 Archive