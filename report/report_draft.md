# Performance analysis of our CHIP-8 emulator (Team C)

## 1. Method
We ran three games for 2 emulated minutes each: Super Pong (ball and paddle),
Spacejam (sprite-heavy) and Mini Lights Out (logic puzzle). Two minutes is 7,200
frames at 60 FPS with 11 instructions per frame, so IC = 79,200 per game. The runs
are reproducible: the random generator is seeded, and one random key from each
game's own keys (Super Pong 6, 7, 9; Spacejam 5, 7, 8, 9; Mini Lights Out all 16)
is pressed and changed every 10 frames. This approximates play but is not real play
(section 6).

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

Disassembling the most frequent opcodes explains the differences. Spacejam spends
22,871 instructions (28.9%) in a three-instruction delay-timer wait
(`LD V0,DT; SE V0,00; JP 726`). Super Pong spends 13,268 (16.8%) in an 8-byte loop
that draws a one-row sprite, adds 8 to the x position and repeats until x = 0x40,
which draws a full-width line. In Mini Lights Out a handler of about 30 instructions
(three `SHL` to multiply the cell index by 8, then a draw) runs once per key event,
2,594 times in total.

## 3. CPI and CPU time
Costs: arithmetic/logic 1 cycle; jumps and skips 2; call and return 3;
FX55/FX65 1 + (X+1); FX33 1 + 3; DXYN 1 + N (our variant: 1 cycle per row).
CPU Time = IC x CPI x cycle time, with a 1 MHz clock.

| | Super Pong | Spacejam | Mini Lights Out |
|---|---|---|---|
| Total cycles | 169,778 | 124,494 | 122,481 |
| CPI | 2.144 | 1.572 | 1.546 |
| CPU time | 0.1698 s | 0.1245 s | 0.1225 s |

Example: 169,778 / 79,200 = 2.144 and 79,200 x 2.144 x 1 us = 0.170 s. Super Pong has
the highest CPI because of its many 2-cycle skips and 3-cycle returns (00EE alone
runs 4,221 times). CPU times are small because the emulator executes only about 660
instructions per second (11 x 60), far below the 1 MHz capacity.

## 4. Five-stage pipeline with forwarding
cycles = IC + 4 + 2 x (taken jumps and skips) + 1 x (load-use stalls). A load-use
stall is counted when an instruction reads a register loaded by FX65 in the
instruction just before it.

| | Super Pong | Spacejam | Mini Lights Out |
|---|---|---|---|
| Taken jumps/skips | 24,239 (30.6%) | 23,880 (30.2%) | 11,561 (14.6%) |
| Load-use stalls | 0 | 2,139 | 2,597 |
| Pipeline cycles | 127,682 | 129,103 | 104,923 |
| Pipeline CPI | 1.612 | 1.630 | 1.325 |
| Speedup | 1.33 | 0.96 | 1.17 |

![CPI](../analysis/cpi_pipeline.png)

Mini Lights Out gains most because few of its instructions are taken branches.
Spacejam is the only game where the pipeline is slower (speedup 0.96): a taken
branch costs 2 cycles non-pipelined but 3 in the pipeline (1 + 2 lost), and 30% of
its instructions are taken. The `JP 726` of its wait loop alone supplies 7,583 of
them (32%). Without branch prediction, branch-heavy code gains little.

## 5. Cache simulation
We simulated an LRU cache (`block = addr // block_size`, `set = block % sets`,
`tag = block // sets`) on the memory traces of the same three runs: 208,935 (Super
Pong), 166,557 (Spacejam) and 188,210 (Mini Lights Out) one-byte accesses. The traces
hold instruction fetches (2 bytes each), sprite reads, FX33 and FX55/FX65 accesses,
so the cache is unified. We swept sizes of 16 to 512 bytes, block sizes of 2 to 16
bytes and 1, 2 and 4 ways (204 valid configurations; AMAT = 1 + miss rate x 40, with
a 1-cycle hit and the 40-cycle miss penalty of our variant).

Miss rate / AMAT in cycles, 8-byte blocks, direct-mapped:

| Cache size | Super Pong | Spacejam | Mini Lights Out |
|---|---|---|---|
| 16 B | 26.2% / 11.47 | 17.7% / 8.08 | 23.3% / 10.32 |
| 32 B | 22.6% / 10.05 | 12.0% / 5.79 | 19.5% / 8.78 |
| 64 B | 20.4% / 9.15 | 6.7% / 3.67 | 13.8% / 6.53 |
| 128 B | 15.3% / 7.14 | 4.3% / 2.71 | 10.1% / 5.04 |
| 256 B | 11.3% / 5.53 | 3.7% / 2.46 | 1.4% / 1.57 |
| 512 B | 4.5% / 2.81 | 1.5% / 1.59 | 0.04% / 1.02 |

![Cache miss rate (Super Pong)](../analysis/cache_miss_rate_superpong.png)

**Spatial locality.** In the smallest cache (16 B, direct-mapped), widening the
block from 2 B to 16 B roughly halves the miss rate: 50.6% to 26.9% (Super Pong),
33.4% to 15.3% (Spacejam) and 48.6% to 22.6% (Mini Lights Out). Each instruction
fetch reads two adjacent bytes, DXYN reads consecutive sprite rows, and
FX55/FX65 touch consecutive addresses, so a wider block brings in bytes needed
next. Returns diminish beyond 8 B: in Super Pong the 16 B cache is slightly worse
with 16 B blocks (26.9%) than with 8 B blocks (26.2%).

**Temporal locality.** The hot loops of section 2 execute the same few addresses
thousands of times (Super Pong's 8-byte draw loop, Spacejam's 6-byte wait loop,
Mini Lights Out's 30-instruction handler). They stay resident even in a small
cache, which is why a 16 B cache already hits about half of all accesses at 8 B
blocks, and why the miss rate keeps falling as the cache grows to hold each
game's working set. At 512 B the miss rate is 4.5%, 1.5% and 0.04%, so the AMAT is
only 1.0 to 2.8 cycles against the 41 cycles of a cache-less memory.

**Associativity.** At 256 B with 8 B blocks, 2 ways cut Super Pong's miss rate from
11.3% to 3.8% (AMAT 5.53 to 2.50) and Mini Lights Out's from 1.4% to 0.7%, but
changed Spacejam's only from 3.7% to 3.3%. The large gain for Super Pong suggests
that code and data addresses collide in a direct-mapped cache. Going to 4 ways adds
little (3.1%). In the smallest caches associativity does not help (16 B, 2 B blocks:
50.6% direct, 50.8% 2-way, 51.3% 4-way). The best configuration for every game is
the largest cache with 16 B blocks (AMAT 1.01, 1.43 and 1.01).

## 6. Limitations
- Input is random with one key always held, so EX9E/EXA1 results and key waits differ
  from human play. In Mini Lights Out the key wait (FX0A) always succeeds
  immediately, so its handler runs about every 30 instructions instead of waiting.
  With all 16 keys pressed at random, Super Pong spent about a third of its run in
  a serve-wait loop, so the key set changes the instruction mix and the traces.
- The FX0A wait-repeat is not counted as a taken branch, and only FX65 causes
  load-use stalls.
- The pipeline formula charges 1 cycle per instruction and ignores DXYN's extra row
  cycles, which favours the pipeline for sprite-heavy games.
- Display wait is not implemented, so a draw never stalls and instruction counts are
  unaffected.
- The caches are tiny (16 to 512 B) next to the 4 KB memory, and the AMAT ignores
  the cost of writes.