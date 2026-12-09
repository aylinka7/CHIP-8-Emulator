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
| Cycles | 169,778 | 124,494 | 122,481 |
| CPI | 2.144 | 1.572 | 1.546 |
| CPU time | 0.1698 s | 0.1245 s | 0.1225 s |
| Taken | 24,239 | 23,880 | 11,561 |
| Stalls | 0 | 2,139 | 2,597 |
| Pipeline cycles | 127,682 | 129,103 | 104,923 |
| Pipeline CPI | 1.612 | 1.630 | 1.325 |
| Speedup | 1.33 | 0.96 | 1.17 |
| Trace addresses | 208,935 | 166,557 | 188,210 |

Top opcodes (counts):
- superpong: 00EE 4221, EEA1 3950, 7D08 3441, DDE1 3424, 3D40 3424, 141D 2996, 8FD5 2397, 3F00 2388
- spacejam: 3000 8141, 9620 7760, F007 7715, 1726 7583, A396 2242, F065 2130, 3300 2082, 5120 2060
- mini-lights-out: 8AAE 7782, DAB1 6301, A3E1 2872, A3B8 2597, F30A 2594, 1366 2594, 8030 2594, F01E 2594

## Points to explain
- Superpong has the highest CPI: many skips, calls and returns (2 and 3 cycles).
- Spacejam is control-heavy (46%); a timer wait loop (F007, 3000, 1726) appears to take
  about 7,700 iterations. Speedup 0.96: a taken branch costs 2 cycles non-pipelined but
  3 in the pipeline (1 + 2 lost), and 30% of instructions are taken.
- Mini-lights-out is 60.8% arithmetic/logic with few taken branches (14.6%): best
  pipeline CPI (1.325).
- Fairness caveat: the pipeline formula counts 1 cycle per instruction and ignores the
  extra DXYN row cycles, which favours the pipeline for sprite-heavy games.
- CPU time is tiny because only about 660 instructions run per second, far below 1 MHz.
- Input caveat: one key is always held, so EX9E/EXA1 results and FX0A waits differ from
  real play. With all 16 keys random, Super Pong spent about a third of its run in a
  serve-wait loop (FE0A, 3E06, 13DD), so the key set changes the mix.
- Display wait not implemented (quirks test); this keeps instruction counts clean.
- FX55/FX65 increment I (quirks test MEMORY: ON passes).
- Loops confirmed by disassembly (src/inspect_top.py): Super Pong draw-line loop at
  0x41B-0x423 (13,268 instr, 16.8%); Spacejam delay-timer wait at 0x724-0x72A
  (22,871 instr, 28.9%; 7,644 of 23,880 taken branches); Mini Lights Out handler runs
  per key event (2,594 events, about 30 instructions each) because a key is always held.