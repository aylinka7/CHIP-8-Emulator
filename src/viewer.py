import sys
import pygame
from cpu import Chip8

SCALE = 10
FG = (0, 255, 255)   # cyan
BG = (0, 0, 0)


def main():
    chip = Chip8()
    chip.load_rom(sys.argv[1])
    pygame.init()
    screen = pygame.display.set_mode((64 * SCALE, 32 * SCALE))
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        for _ in range(11):                   # about 11 instructions per frame
            chip.step()
        chip.tick_timers()
        screen.fill(BG)
        for i, p in enumerate(chip.display):
            if p:
                x, y = i % 64, i // 64
                pygame.draw.rect(screen, FG, (x * SCALE, y * SCALE, SCALE, SCALE))
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


main()