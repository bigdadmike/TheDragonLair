# Ninth Lamp - browser build (pygbag). Same game as view/play.py; the loop yields to the browser each frame.
import asyncio, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
import pygame
import play
from ninthlamp import looks, world


async def main():
    pygame.init()
    pygame.display.set_caption('The Ninth Lamp')
    screen = pygame.display.set_mode((play.W, play.H))
    v = play.View(screen, world.World())
    v.setup = looks.new_setup()
    clock = pygame.time.Clock()
    run = True
    while run:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                run = False
            else:
                run = play.handle(v, v.w, ev) and run
        v.walk_tick()
        v.draw()
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())
