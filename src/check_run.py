import sys
import random
from cpu import Chip8

for rom in sys.argv[1:]:
    chip = Chip8()
    chip.load_rom(rom)
    rng = random.Random(1)
    frame = 0
    try:
        for frame in range(7200):               # 120 s x 60 frames
            if frame % 10 == 0:
                chip.keys = [False] * 16
                chip.keys[rng.randrange(16)] = True
            for _ in range(11):                 # 11 instructions per frame
                chip.step()
            chip.tick_timers()
        print(f"{rom}: OK, {chip.instruction_count} instructions")
    except Exception as e:
        print(f"{rom}: FAILED at frame {frame}: {type(e).__name__}: {e}")