import argparse
import array
import math

import pygame

from cpu import Chip8

SCALE = 10
FG = (0, 255, 255)   # cyan
BG = (0, 0, 0)
BEEP_FREQUENCY = 440
SAMPLE_RATE = 44100

# keyboard -> CHIP-8 keypad (see README controls table)
# Mapped by scancode (physical key position), not keycode: keycodes shift with
# the OS keyboard layout (e.g. K_q is a different key entirely under a
# Cyrillic layout), while scancodes always mean "the key where QWERTY's Q is".
KEY_MAP = {
    pygame.KSCAN_1: 0x1, pygame.KSCAN_2: 0x2, pygame.KSCAN_3: 0x3, pygame.KSCAN_4: 0xC,
    pygame.KSCAN_Q: 0x4, pygame.KSCAN_W: 0x5, pygame.KSCAN_E: 0x6, pygame.KSCAN_R: 0xD,
    pygame.KSCAN_A: 0x7, pygame.KSCAN_S: 0x8, pygame.KSCAN_D: 0x9, pygame.KSCAN_F: 0xE,
    pygame.KSCAN_Z: 0xA, pygame.KSCAN_X: 0x0, pygame.KSCAN_C: 0xB, pygame.KSCAN_V: 0xF,
}


def make_beep():
    # one period of a square wave, looped by pygame.mixer.Sound.play(-1)
    period = int(SAMPLE_RATE / BEEP_FREQUENCY)
    amplitude = 16000
    buf = array.array("h", [
        amplitude if (i / period - math.floor(i / period)) < 0.5 else -amplitude
        for i in range(period)
    ])
    return pygame.mixer.Sound(buffer=buf)


def draw(screen, chip):
    screen.fill(BG)
    for i, pixel in enumerate(chip.display):
        if pixel:
            x, y = i % 64, i // 64
            pygame.draw.rect(screen, FG, (x * SCALE, y * SCALE, SCALE, SCALE))
    pygame.display.flip()
    chip.draw_flag = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rom")
    parser.add_argument("--steps-per-frame", type=int, default=11)
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()

    chip = Chip8()
    chip.load_rom(args.rom)
    chip.trace = args.trace

    pygame.init()
    screen = pygame.display.set_mode((64 * SCALE, 32 * SCALE))
    pygame.display.set_caption(args.rom)
    clock = pygame.time.Clock()

    try:
        pygame.mixer.init()
        beep = make_beep()
    except pygame.error:
        beep = None   # no audio device available; run silently
    beeping = False
    paused = False

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.scancode in KEY_MAP:
                chip.keys[KEY_MAP[event.scancode]] = True
            elif event.type == pygame.KEYUP and event.scancode in KEY_MAP:
                chip.keys[KEY_MAP[event.scancode]] = False
            elif event.type == pygame.KEYDOWN and event.scancode == pygame.KSCAN_SPACE:
                paused = not paused
            elif event.type == pygame.KEYDOWN and event.scancode == pygame.KSCAN_N:
                if paused:
                    chip.step()
                    draw(screen, chip)   # show the effect even if draw_flag wasn't set
            elif event.type == pygame.KEYDOWN and event.scancode == pygame.KSCAN_BACKSPACE:
                chip = Chip8()
                chip.load_rom(args.rom)
                chip.trace = args.trace
                paused = False

        if not paused:
            for _ in range(args.steps_per_frame):
                chip.step()
            chip.tick_timers()

        if chip.draw_flag:
            draw(screen, chip)

        if beep is not None:
            should_beep = chip.sound_timer > 0 and not paused
            if should_beep and not beeping:
                beep.play(loops=-1)
            elif not should_beep and beeping:
                beep.stop()
            beeping = should_beep

        clock.tick(60)
    pygame.quit()


if __name__ == "__main__":
    main()
