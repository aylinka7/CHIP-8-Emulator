from font import FONT

import random

MEMORY_SIZE = 4096
FONT_START = 0x050
PROGRAM_START = 0x200
DISPLAY_WIDTH = 64
DISPLAY_HEIGHT = 32


class Chip8:
    def __init__(self):
        self.memory = [0] * MEMORY_SIZE        # 4 KB of RAM
        self.V = [0] * 16                      # registers V0..VF (8 bits each)
        self.I = 0                             # index register (16 bits)
        self.pc = PROGRAM_START                # program counter
        self.stack = []                        # return addresses (max 16)
        self.delay_timer = 0
        self.sound_timer = 0
        self.display = [0] * (DISPLAY_WIDTH * DISPLAY_HEIGHT)  # index = y*64 + x
        self.keys = [False] * 16               # keypad state
        self.draw_flag = False                 # tells the window to redraw
        self.trace = False                     # print each instruction if True
        self.instruction_count = 0             # total instructions executed
        self.opcode_counts = {}                # opcode -> times executed
        self.address_log = []                  # pc of each fetched instruction
        self.taken_count = 0                   # taken jumps, calls, returns, skips
        self.stall_count = 0                   # load-use stalls (pipeline estimate)
        self.prev_loaded = set()               # registers loaded by the previous instruction
        self.mem_trace = []                    # every memory address accessed (for the cache)
        self.load_font()

    def load_font(self):
        for i, byte in enumerate(FONT):
            self.memory[FONT_START + i] = byte

    def load_rom(self, path):
        with open(path, "rb") as f:
            data = f.read()
        if len(data) > MEMORY_SIZE - PROGRAM_START:
            raise ValueError(f"ROM too large: {len(data)} bytes")
        for i, byte in enumerate(data):
            self.memory[PROGRAM_START + i] = byte
    
    def step(self):
        # FETCH: join two bytes (high byte first) into one 16-bit opcode
        opcode = (self.memory[self.pc] << 8) | self.memory[(self.pc + 1) & 0xFFF]
        pc_before = self.pc
        self.pc = (self.pc + 2) & 0xFFF   # advance BEFORE executing

        # INSTRUMENTATION: for the Week 3 instruction mix and address traces
        self.instruction_count += 1
        self.opcode_counts[opcode] = self.opcode_counts.get(opcode, 0) + 1
        self.address_log.append(pc_before)
        # instruction fetch reads two bytes
        self.mem_trace.append(pc_before)
        self.mem_trace.append(pc_before + 1)
        # load-use stall: reads a register that the previous instruction loaded
        if self.prev_loaded & self._sources(opcode):
            self.stall_count += 1
        if (opcode & 0xF0FF) == 0xF065:        # FX65 loads V0..VX from memory
            self.prev_loaded = set(range(((opcode >> 8) & 0xF) + 1))
        else:
            self.prev_loaded = set()

        # DECODE: split the opcode into fields with shifts and masks
        x   = (opcode >> 8) & 0xF
        y   = (opcode >> 4) & 0xF
        n   = opcode & 0xF
        nn  = opcode & 0xFF
        nnn = opcode & 0xFFF

        if self.trace:
            regs = " ".join(f"{v:02X}" for v in self.V)
            print(f"PC={pc_before:04X} OP={opcode:04X} I={self.I:04X} V=[{regs}]")

        # EXECUTE: choose by the first nibble
        first = opcode >> 12
        if first == 0x0:
            if opcode == 0x00E0:                  # clear screen
                self.display = [0] * (DISPLAY_WIDTH * DISPLAY_HEIGHT)
                self.draw_flag = True
            elif opcode == 0x00EE:                # return from subroutine
                if not self.stack:
                    raise RuntimeError(f"Stack underflow at PC={pc_before:04X}")
                self.pc = self.stack.pop()
            # any other 0NNN is ignored (per the project sheet)
        elif first == 0x1:                        # jump
            self.pc = nnn
        elif first == 0x6:                        # VX = NN
            self.V[x] = nn
        elif first == 0x7:                        # VX += NN, no flag
            self.V[x] = (self.V[x] + nn) & 0xFF
        elif first == 0xA:                        # I = NNN
            self.I = nnn
        elif first == 0xD:                        # draw sprite
            self.op_draw(x, y, n)
        elif first == 0x2:                        # call subroutine
            if len(self.stack) >= 16:
                raise RuntimeError(f"Stack overflow at PC={pc_before:04X}")
            self.stack.append(self.pc)            # pc already points to the NEXT instruction
            self.pc = nnn
        elif first == 0x3:                        # skip if VX == NN
            if self.V[x] == nn:
                self.pc = (self.pc + 2) & 0xFFF
        elif first == 0x4:                        # skip if VX != NN
            if self.V[x] != nn:
                self.pc = (self.pc + 2) & 0xFFF
        elif first == 0x5:                        # skip if VX == VY
            if self.V[x] == self.V[y]:
                self.pc = (self.pc + 2) & 0xFFF
        elif first == 0x9:                        # skip if VX != VY
            if self.V[x] != self.V[y]:
                self.pc = (self.pc + 2) & 0xFFF
        elif first == 0xB:                        # jump to NNN + V0
            self.pc = (nnn + self.V[0]) & 0xFFF
        elif first == 0x8:                        # register arithmetic/logic
            self.op_8(x, y, n, opcode)
        elif first == 0xC:                        # VX = random AND NN
            self.V[x] = random.randint(0, 255) & nn
        elif first == 0xE:                        # key skips
            self.op_e(x, nn, opcode)
        elif first == 0xF:                        # timers, memory, font, BCD
            self.op_f(x, nn, opcode)
        else:
            raise NotImplementedError(f"Opcode {opcode:04X} at PC={pc_before:04X}")
        
        # taken jumps, calls, returns and skips (pipeline estimate)
        if first in (0x1, 0x2, 0xB) or opcode == 0x00EE:
            self.taken_count += 1
        elif first in (0x3, 0x4, 0x5, 0x9, 0xE) and self.pc != (pc_before + 2) & 0xFFF:
            self.taken_count += 1
        
        
    def op_draw(self, x, y, n):
        px = self.V[x] % DISPLAY_WIDTH            # start position wraps
        py = self.V[y] % DISPLAY_HEIGHT
        collision = 0
        for row in range(n):
            sy = py + row
            if sy >= DISPLAY_HEIGHT:              # clip at the bottom
                break
            sprite_byte = self.memory[(self.I + row) & 0xFFF]
            self.mem_trace.append((self.I + row) & 0xFFF)
            for col in range(8):
                sx = px + col
                if sx >= DISPLAY_WIDTH:           # clip at the right edge
                    break
                if sprite_byte & (0x80 >> col):   # is this sprite bit set?
                    idx = sy * DISPLAY_WIDTH + sx
                    if self.display[idx] == 1:
                        collision = 1             # a lit pixel gets erased
                    self.display[idx] ^= 1        # XOR onto the screen
        self.V[0xF] = collision                   # flag written last
        self.draw_flag = True
    
    def op_8(self, x, y, n, opcode):
        V = self.V
        if n == 0x0:                              # VX = VY
            V[x] = V[y]
        elif n == 0x1:                            # OR, then VF = 0
            V[x] = V[x] | V[y]
            V[0xF] = 0
        elif n == 0x2:                            # AND, then VF = 0
            V[x] = V[x] & V[y]
            V[0xF] = 0
        elif n == 0x3:                            # XOR, then VF = 0
            V[x] = V[x] ^ V[y]
            V[0xF] = 0
        elif n == 0x4:                            # add with carry
            total = V[x] + V[y]
            V[x] = total & 0xFF
            V[0xF] = 1 if total > 255 else 0
        elif n == 0x5:                            # VX = VX - VY
            flag = 1 if V[x] >= V[y] else 0       # 1 = no borrow
            V[x] = (V[x] - V[y]) & 0xFF
            V[0xF] = flag
        elif n == 0x6:                            # VX = VY >> 1
            vy = V[y]
            V[x] = vy >> 1
            V[0xF] = vy & 1
        elif n == 0x7:                            # VX = VY - VX
            flag = 1 if V[y] >= V[x] else 0
            V[x] = (V[y] - V[x]) & 0xFF
            V[0xF] = flag
        elif n == 0xE:                            # VX = VY << 1
            vy = V[y]
            V[x] = (vy << 1) & 0xFF
            V[0xF] = (vy >> 7) & 1
        elif n == 0xA:                            # TEAM C: rotate VX left by (VY & 7)
            r = V[y] & 7                          # read VY first (X may equal Y)
            V[x] = ((V[x] << r) | (V[x] >> (8 - r))) & 0xFF
            # VF is deliberately NOT modified
        else:
            raise NotImplementedError(f"Opcode {opcode:04X}")
    def op_e(self, x, nn, opcode):
        key = self.V[x] & 0xF
        if nn == 0x9E:                            # skip if key VX is pressed
            if self.keys[key]:
                self.pc = (self.pc + 2) & 0xFFF
        elif nn == 0xA1:                          # skip if key VX is not pressed
            if not self.keys[key]:
                self.pc = (self.pc + 2) & 0xFFF
        else:
            raise NotImplementedError(f"Opcode {opcode:04X}")

    def op_f(self, x, nn, opcode):
        V = self.V
        if nn == 0x07:                            # VX = delay timer
            V[x] = self.delay_timer
        elif nn == 0x0A:                          # wait for a key press
            for k in range(16):
                if self.keys[k]:
                    V[x] = k
                    return
            self.pc = (self.pc - 2) & 0xFFF       # no key: repeat this instruction
        elif nn == 0x15:                          # delay timer = VX
            self.delay_timer = V[x]
        elif nn == 0x18:                          # sound timer = VX
            self.sound_timer = V[x]
        elif nn == 0x1E:                          # I = I + VX
            self.I = (self.I + V[x]) & 0xFFF
        elif nn == 0x29:                          # I = font address of digit VX
            self.I = FONT_START + (V[x] & 0xF) * 5
        elif nn == 0x33:                          # decimal digits of VX at I, I+1, I+2
            v = V[x]
            self.mem_trace.extend([self.I & 0xFFF, (self.I + 1) & 0xFFF, (self.I + 2) & 0xFFF])
            self.memory[self.I & 0xFFF] = v // 100
            self.memory[(self.I + 1) & 0xFFF] = (v // 10) % 10
            self.memory[(self.I + 2) & 0xFFF] = v % 10
        elif nn == 0x55:
            self.mem_trace.extend((self.I + i) & 0xFFF for i in range(x + 1))# store V0..VX at I
            for i in range(x + 1):
                self.memory[(self.I + i) & 0xFFF] = V[i]
            self.I = (self.I + x + 1) & 0xFFF     # original CHIP-8 behaviour
        elif nn == 0x65:
            self.mem_trace.extend((self.I + i) & 0xFFF for i in range(x + 1))# load V0..VX from I
            for i in range(x + 1):
                V[i] = self.memory[(self.I + i) & 0xFFF]
            self.I = (self.I + x + 1) & 0xFFF
        else:
            raise NotImplementedError(f"Opcode {opcode:04X}")

    def tick_timers(self):
        if self.delay_timer > 0:
            self.delay_timer -= 1
        if self.sound_timer > 0:
            self.sound_timer -= 1
            
    def _sources(self, op):
        """Registers this instruction reads (for load-use stall detection)."""
        first = op >> 12
        x = (op >> 8) & 0xF
        y = (op >> 4) & 0xF
        n = op & 0xF
        nn = op & 0xFF
        if first in (3, 4, 7, 0xE):
            return {x}
        if first in (5, 9, 0xD):
            return {x, y}
        if first == 8:
            return {y} if n in (0, 6, 0xE) else {x, y}
        if first == 0xB:
            return {0}
        if first == 0xF and nn in (0x15, 0x18, 0x1E, 0x29, 0x33):
            return {x}
        if first == 0xF and nn == 0x55:
            return set(range(x + 1))
        return set()


if __name__ == "__main__":
    chip = Chip8()
    chip.load_rom("roms/2-ibm-logo.ch8")
    print("First ROM bytes:", hex(chip.memory[0x200]), hex(chip.memory[0x201]))
    print("Font digit 0:", [hex(b) for b in chip.memory[0x050:0x055]])
    