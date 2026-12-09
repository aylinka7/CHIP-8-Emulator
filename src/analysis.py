import argparse
import random
from cpu import Chip8


def classify(op):
    first = op >> 12
    nn = op & 0xFF
    if op == 0x00E0: return "alu"
    if first == 0x0: return "control"
    if first in (1, 2, 3, 4, 5, 9, 0xB, 0xE): return "control"
    if first in (6, 7, 8, 0xA, 0xC): return "alu"
    if first == 0xD: return "data"
    if first == 0xF:
        if nn == 0x0A: return "control"
        if nn == 0x1E: return "alu"
        return "data"
    return "control"


def cycles(op):
    first = op >> 12
    x = (op >> 8) & 0xF
    n = op & 0xF
    nn = op & 0xFF
    if first == 2 or op == 0x00EE: return 3
    if first in (1, 0xB, 3, 4, 5, 9, 0xE): return 2
    if first == 0xD: return 1 + n              # variant sheet: 1 cycle per row
    if first == 0xF and nn in (0x55, 0x65): return 1 + (x + 1)
    if first == 0xF and nn == 0x33: return 1 + 3
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--frames", type=int, default=7200)      # 120 s x 60
    ap.add_argument("--steps-per-frame", type=int, default=11)
    ap.add_argument("--random-keys", action="store_true")
    ap.add_argument("--keys", default="0123456789ABCDEF")    # CHIP-8 keys the game uses
    ap.add_argument("--trace-out")
    a = ap.parse_args()

    random.seed(1)                                   # makes CXNN reproducible too
    key_list = [int(c, 16) for c in a.keys]
    rng = random.Random(1)

    chip = Chip8()
    chip.load_rom(a.rom)
    for frame in range(a.frames):
        if a.random_keys and frame % 10 == 0:
            chip.keys = [False] * 16
            chip.keys[rng.choice(key_list)] = True
        for _ in range(a.steps_per_frame):
            chip.step()
        chip.tick_timers()

    groups = {"alu": 0, "data": 0, "control": 0}
    total_cycles = 0
    for op, count in chip.opcode_counts.items():
        groups[classify(op)] += count
        total_cycles += count * cycles(op)
    ic = chip.instruction_count
    cpi = total_cycles / ic
    pipe = ic + 4 + 2 * chip.taken_count + chip.stall_count
    print(f"IC = {ic}")
    print(f"groups = {groups}")
    print(f"cycles = {total_cycles}   CPI = {cpi:.3f}   CPU time = {total_cycles * 1e-6:.4f} s")
    print(f"taken = {chip.taken_count}   stalls = {chip.stall_count}")
    print(f"pipeline cycles = {pipe}   time = {pipe * 1e-6:.4f} s   speedup = {total_cycles / pipe:.2f}")
    top = sorted(chip.opcode_counts.items(), key=lambda kv: -kv[1])[:8]
    print("top opcodes: " + ", ".join(f"{op:04X}x{c}" for op, c in top))
    if a.trace_out:
        with open(a.trace_out, "w") as f:
            for addr in chip.mem_trace:
                f.write(f"{addr & 0xFFF:03X}\n")
        print(f"memory trace: {len(chip.mem_trace)} addresses -> {a.trace_out}")


main()