# Cache and locality notes (Team C, Aylin's part)

## Setup
- `src/cache_sim.py`: LRU cache, `block = addr // block_size`,
  `set = block % num_sets`, `tag = block // num_sets`. Self-tested on 4
  hand-made traces before use (repeat pattern, conflict miss, 2-way fixing
  that conflict, LRU eviction order).
- `src/run_cache_experiments.py`: sweeps size (16-512B) x block size (2-16B)
  x ways (1/2/4) over the three games' address traces from
  `analysis/traces/` (same traces used for the CPU analysis), 204 valid
  configurations, results in `analysis/cache_results.csv`.
- AMAT = 1 + miss_rate x 40 (miss penalty from the variant sheet), added as
  a column directly from miss_rate.
- `src/make_cache_charts.py`: miss rate vs size, one line per block size,
  direct-mapped (ways=1) so the block-size effect isn't mixed with
  associativity. See `analysis/cache_miss_rate_*.png`.

## Spatial locality (confirmed by the data)
At the smallest cache (16 bytes, direct-mapped), widening the block from 2B
to 16B nearly halves the miss rate for every game:

| Game | 2B blocks | 16B blocks |
|---|---|---|
| superpong | 50.6% | 26.9% |
| spacejam | 33.4% | 15.3% |
| mini-lights-out | 48.6% | 22.6% |

This is spatial locality: a wider block pulls in bytes the CPU is about to
need anyway. Three concrete sources of it in this CPU:
- Every instruction fetch reads two adjacent bytes (`pc`, `pc+1`).
- `DXYN` reads sprite rows from consecutive addresses (`I`, `I+1`, `I+2`, ...).
- `FX55`/`FX65` read or write `V0..VX` to consecutive memory addresses.

A block that is too narrow (2B) splits even a single instruction fetch
across two blocks half the time, wasting fetches on bytes that get evicted
before the sprite/register loop comes back around.

## Temporal locality (confirmed by the disassembly in report_notes.md)
The CPU analysis already found tight hot loops that get re-executed far
more than their size would suggest:
- Super Pong's draw-line loop at `0x41B-0x423` accounts for 13,268 of 79,200
  instructions (16.8%) - the same ~9 bytes of code fetched thousands of times.
- Spacejam's delay-timer wait loop at `0x724-0x72A` accounts for 22,871
  instructions (28.9%) - same handful of addresses, same reused timer
  register.
- Mini Lights Out's key handler reruns the same ~30 instructions on every
  one of 2,594 key events.

This is why even a 16-byte cache already gets roughly half its accesses as
hits: a handful of addresses (loop body, loop counter, timer register)
account for a large share of all accesses, so they stay resident in even a
tiny cache. Once the cache is large enough to hold a loop's whole working
set at once (by 256B/8B/2-way, miss rate is already down to 0.7-3.8% across
all three games), remaining misses are mostly compulsory (first touch of a
new sprite or subroutine) rather than capacity or conflict misses.
