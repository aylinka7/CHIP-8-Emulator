# Performance analysis (Team C)

## 1. Method
We ran three CHIP-8 games on our emulator for 2 emulated minutes each: Super Pong
(ball and paddle), Spacejam (sprite-heavy) and Mini Lights Out (logic puzzle).
Two minutes is 7,200 frames at 60 FPS with 11 instructions per frame, so
IC = 79,200 for every game. The run is reproducible: the random generator is
seeded, and one random key from the game's own keys is pressed and changed every
10 frames (Super Pong 6, 7, 9; Spacejam 5, 7, 8, 9; Mini Lights Out all 16).
This approximates play but is not real play (see Limitations).

## 2. Instruction mix
Instructions are grouped as arithmetic/logic (6XNN, 7XNN, 8XY*, 8XYA, ANNN, CXNN,
FX1E, 00E0), data transfer (DXYN, FX07, FX15, FX18, FX29, FX33, FX55, FX65) and
control (jumps, calls, returns, skips, FX0A).

| | Super Pong | Spacejam | Mini Lights Out |
|---|---|---|---|
| Arithmetic/logic | 29,935 (37.8%) | 28,422 (35.9%) | 48,171 (60.8%) |
| Data transfer | 17,569 (22.2%) | 14,309 (18.1%) | 16,090 (20.3%) |
| Control | 31,696 (40.0%) | 36,469 (46.0%) | 14,939 (18.9%) |

![Instruction mix](../analysis/instruction_mix.png)

Mini Lights Out is dominated by arithmetic/logic, whereas Spacejam and Super Pong
spend 40 to 46% of their instructions on control. Inspecting the most frequent
opcodes explains this. Spacejam spends 22,871 instructions (28.9% of the run) in a
three-instruction delay-timer wait (LD V0,DT; SE V0,00; JP 726), which also supplies
about a third of its taken branches. Super Pong spends 13,268 instructions (16.8%) in
a loop that draws a one-row sprite eight times across the screen (a full-width line)
and ends with a skip on VD = 0x40. In Mini Lights Out, a handler that multiplies the
cell index by 8 with three SHL instructions and draws the light runs once per key
event.

## 3. CPI and CPU time
Cycle costs: arithmetic/logic 1; jumps and skips 2; call and return 3;
FX55/FX65 1 + (X+1); FX33 1 + 3; DXYN 1 + N (our variant: 1 cycle per row).
CPU Time = IC x CPI x cycle time, with a 1 MHz clock (1 us).

| | Super Pong | Spacejam | Mini Lights Out |
|---|---|---|---|
| Total cycles | 169,778 | 124,494 | 122,481 |
| CPI | 2.144 | 1.572 | 1.546 |
| CPU time | 0.1698 s | 0.1245 s | 0.1225 s |

Example (Super Pong): 169,778 / 79,200 = 2.144, and
79,200 x 2.144 x 1 us = 0.170 s. Super Pong has the highest CPI because it
contains many 2-cycle skips and 3-cycle returns (00EE alone runs 4,221 times).
The CPU time is small because the emulator runs only about 660 instructions per
second (11 x 60), far below the 1 MHz capacity.

## 4. Five-stage pipeline with forwarding
Estimate: cycles = IC + 4 + 2 x (taken jumps and skips) + 1 x (load-use stalls).
A load-use stall is counted when an instruction reads a register loaded by FX65
in the instruction just before it.

| | Super Pong | Spacejam | Mini Lights Out |
|---|---|---|---|
| Taken jumps/skips | 24,239 (30.6%) | 23,880 (30.2%) | 11,561 (14.6%) |
| Load-use stalls | 0 | 2,139 | 2,597 |
| Pipeline cycles | 127,682 | 129,103 | 104,923 |
| Pipeline CPI | 1.612 | 1.630 | 1.325 |
| Speedup | 1.33 | 0.96 | 1.17 |

![CPI](../analysis/cpi_pipeline.png)

Mini Lights Out gains most, since few instructions are taken branches. Spacejam is
the only game where the pipeline is slower (speedup 0.96): a taken branch costs
2 cycles on the non-pipelined machine but 3 in the pipeline (1 + 2 lost), and 30%
of Spacejam's instructions are taken. Without branch prediction, branch-heavy code
gains little from pipelining.

## 5. Limitations
-- Input is random, with one key always held. EX9E/EXA1 results and key waits
  therefore differ from human play. In Mini Lights Out the key-wait (FX0A) always
  succeeds immediately, so the handler runs about every 30 instructions
  (2,594 times in 2 minutes) instead of waiting; real play would spend most of the
  time waiting, raising its control share. With all 16 keys pressed at random, Super
  Pong spent about a third of its run in a serve-wait loop, so the input set changes
  the mix.
- The FX0A wait-repeat is not counted as a taken branch, and only FX65 causes
  load-use stalls.
- The pipeline formula charges 1 cycle per instruction and ignores DXYN's extra row
  cycles, which favours the pipeline for sprite-heavy games.
- Display wait is not implemented, so a draw never stalls and instruction counts
  stay unaffected.