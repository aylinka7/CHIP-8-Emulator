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
KEY_MAP = {
    pygame.K_1: 0x1, pygame.K_2: 0x2, pygame.K_3: 0x3, pygame.K_4: 0xC,
    pygame.K_q: 0x4, pygame.K_w: 0x5, pygame.K_e: 0x6, pygame.K_r: 0xD,
    pygame.K_a: 0x7, pygame.K_s: 0x8, pygame.K_d: 0x9, pygame.K_f: 0xE,
    pygame.K_z: 0xA, pygame.K_x: 0x0, pygame.K_c: 0xB, pygame.K_v: 0xF,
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
            elif event.type == pygame.KEYDOWN and event.key in KEY_MAP:
                chip.keys[KEY_MAP[event.key]] = True
            elif event.type == pygame.KEYUP and event.key in KEY_MAP:
                chip.keys[KEY_MAP[event.key]] = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                paused = not paused
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_n:
                if paused:
                    chip.step()
                    draw(screen, chip)   # show the effect even if draw_flag wasn't set
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE:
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
