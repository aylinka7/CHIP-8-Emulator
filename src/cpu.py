from font import FONT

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


if __name__ == "__main__":
    chip = Chip8()
    chip.load_rom("roms/2-ibm-logo.ch8")
    print("First ROM bytes:", hex(chip.memory[0x200]), hex(chip.memory[0x201]))
    print("Font digit 0:", [hex(b) for b in chip.memory[0x050:0x055]])
    