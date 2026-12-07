import argparse
from cpu import Chip8


def print_display(chip):
    for y in range(32):
        row = chip.display[y * 64:(y + 1) * 64]
        print("".join("#" if p else "." for p in row))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rom")
    parser.add_argument("--steps", type=int, default=500)
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()

    chip = Chip8()
    chip.load_rom(args.rom)
    chip.trace = args.trace
    for _ in range(args.steps):
        chip.step()
    print_display(chip)


if __name__ == "__main__":
    main()
