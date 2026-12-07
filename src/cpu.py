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
        else:
            raise NotImplementedError(f"Opcode {opcode:04X} at PC={pc_before:04X}")
        
        
    def op_draw(self, x, y, n):
        px = self.V[x] % DISPLAY_WIDTH            # start position wraps
        py = self.V[y] % DISPLAY_HEIGHT
        collision = 0
        for row in range(n):
            sy = py + row
            if sy >= DISPLAY_HEIGHT:              # clip at the bottom
                break
            sprite_byte = self.memory[(self.I + row) & 0xFFF]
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
        else:
            raise NotImplementedError(f"Opcode {opcode:04X}")


if __name__ == "__main__":
    chip = Chip8()
    chip.load_rom("roms/2-ibm-logo.ch8")
    print("First ROM bytes:", hex(chip.memory[0x200]), hex(chip.memory[0x201]))
    print("Font digit 0:", [hex(b) for b in chip.memory[0x050:0x055]])
    