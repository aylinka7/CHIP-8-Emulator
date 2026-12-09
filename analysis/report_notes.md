# Notes for the performance report (Team C)

## Method
- Games: superpong (ball/paddle), spacejam (sprite-heavy), mini-lights-out (logic puzzle).
  snake was replaced because it needs Super-CHIP opcode FX85.
- Each game: 7200 frames (2 emulated minutes at 60 FPS) x 11 instructions per frame
  = 79,200 instructions. Run with `src/analysis.py`.
- Reproducible: random.seed(1) (CXNN) and random.Random(1) for key presses.
- Key input: one random key from the game's own keys, changed every 10 frames
  (superpong 6,7,9; spacejam 5,7,8,9; mini-lights-out all 16). Approximates play.
- Clock 1 MHz. Costs: ALU 1; jumps and skips 2; call and return 3;
  FX55/FX65 = 1 + (X+1); FX33 = 1 + 3; DXYN = 1 + N (variant: 1 cycle per row).
- CPU Time = IC x CPI x 1 us.
- Pipeline: IC + 4 + 2 x taken + 1 x stalls.
- Cache: miss penalty 40 cycles, hit time 1 cycle, AMAT = 1 + miss rate x 40.

## Classification (assumptions to defend)
- Arithmetic/logic: 00E0, 6XNN, 7XNN, 8XY*, 8XYA, ANNN, CXNN, FX1E.
- Data transfer: DXYN, FX07, FX15, FX18, FX29, FX33, FX55, FX65.
- Control: 1NNN, 2NNN, 00EE, BNNN, 3XNN, 4XNN, 5XY0, 9XY0, EX9E, EXA1, FX0A.
- Calls, returns and jumps always count as taken; skips count only when taken.
- FX0A wait-repeat is not counted as taken (simplification).
- Only FX65 (load from memory) causes load-use stalls (simplification).
- Trace includes instruction fetches (2 bytes each), sprite reads, FX33, FX55, FX65.

## Results (final, seeded)
| | superpong | spacejam | mini-lights-out |
|---|---|---|---|
| ALU / data / control | 29935 / 17569 / 31696 | 28422 / 14309 / 36469 | 48171 / 16090 / 14939 |
| Cycles | 169,778 | 124,494 |