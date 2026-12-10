import random
from collections import Counter
from cpu import Chip8

GAMES = [("superpong", "679"), ("spacejam", "5789"), ("mini-lights-out", "0123456789ABCDEF")]
ALU8 = {0: "LD", 1: "OR", 2: "AND", 3: "XOR", 4: "ADD", 5: "SUB", 6: "SHR", 7: "SUBN", 0xE: "SHL", 0xA: "ROL(8XYA)"}


def mnem(op):
    f = op >> 12
    x = (op >> 8) & 0xF
    y = (op >> 4) & 0xF
    n = op & 0xF
    nn = op & 0xFF
    nnn = op & 0xFFF
    if op == 0x00E0: return "CLS"
    if op == 0x00EE: return "RET"
    if f == 1: return f"JP {nnn:03X}"
    if f == 2: return f"CALL {nnn:03X}"
    if f == 3: return f"SE V{x:X},{nn:02X}"
    if f == 4: return f"SNE V{x:X},{nn:02X}"
    if f == 5: return f"SE V{x:X},V{y:X}"
    if f == 6: return f"LD V{x:X},{nn:02X}"
    if f == 7: return f"ADD V{x:X},{nn:02X}"
    if f == 8: return f"{ALU8.get(n, '8XY?')} V{x:X},V{y:X}"
    if f == 9: return f"SNE V{x:X},V{y:X}"
    if f == 0xA: return f"LD I,{nnn:03X}"
    if f == 0xB: return f"JP V0,{nnn:03X}"
    if f == 0xC: return f"RND V{x:X},{nn:02X}"
    if f == 0xD: return f"DRW V{x:X},V{y:X},{n}"
    if f == 0xE: return f"SKP V{x:X}" if nn == 0x9E else f"SKNP V{x:X}"
    if f == 0xF:
        names = {0x07: f"LD V{x:X},DT", 0x0A: f"LD V{x:X},KEY", 0x15: f"LD DT,V{x:X}",
                 0x18: f"LD ST,V{x:X}", 0x1E: f"ADD I,V{x:X}", 0x29: f"LD I,FONT(V{x:X})",
                 0x33: f"BCD V{x:X}", 0x55: f"STORE V0..V{x:X}", 0x65: f"LOAD V0..V{x:X}"}
        return names.get(nn, f"F{x:X}{nn:02X}?")
    return "?"


for game, keys in GAMES:
    random.seed(1)
    rng = random.Random(1)
    key_list = [int(c, 16) for c in keys]
    chip = Chip8()
    chip.load_rom(f"roms/{game}.ch8")
    where = Counter()
    for frame in range(7200):
        if frame % 10 == 0:
            chip.keys = [False] * 16
            chip.keys[rng.choice(key_list)] = True
        for _ in range(11):
            pc = chip.pc
            op = (chip.memory[pc] << 8) | chip.memory[(pc + 1) & 0xFFF]
            where[(op, pc)] += 1
            chip.step()
        chip.tick_timers()

    top = sorted(chip.opcode_counts.items(), key=lambda kv: -kv[1])[:8]
    print("=" * 60)
    print(game)
    print("top opcodes: " + ", ".join(f"{op:04X}x{c}" for op, c in top))
    for op, c in top:
        spots = sorted(((cnt, pc) for (o, pc), cnt in where.items() if o == op), reverse=True)[:3]
        print(f"  {op:04X} {mnem(op):<22} x{c:<6} at " + ", ".join(f"{pc:03X}(x{cnt})" for cnt, pc in spots))
    for op, c in top[:3]:
        pc = max(((cnt, p) for (o, p), cnt in where.items() if o == op))[1]
        print(f"\n  code around {pc:03X} (opcode {op:04X}):")
        for a in range(max(0x200, pc - 6), pc + 10, 2):
            o = (chip.memory[a] << 8) | chip.memory[a + 1]
            print(f"    {a:03X}: {o:04X}  {mnem(o)}" + ("   <--" if a == pc else ""))
            
    