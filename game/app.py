"""The window, the main loop and everything the screens share."""
import random

import pygame

from . import art, settings as S
from .glyphs import CHARS
from .menus import Menu
from .physics import letter_colors
from .sounds import Sounds
from .storage import Store


class App:
    def __init__(self, save_path=None, flags=pygame.SCALED | pygame.RESIZABLE):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption(S.TITLE)
        self.screen = pygame.display.set_mode((S.W, S.H), flags)
        pygame.display.set_icon(art.ball("wood", 2))
        self.clock = pygame.time.Clock()
        self.rng = random.Random()
        self.store = Store(save_path)
        self.sounds = Sounds(self.store.muted)
        self.background = art.Playground()
        self.bag = []                      # shuffled characters still to come
        self.creator = None
        self.shooter_choice = dict(ammo="wood", mode="random", char="A", obj=None, build=None)
        self.running = True
        self.scene = None
        self.go(Menu(self))

    def go(self, scene):
        self.scene = scene
        scene.enter()

    def quit(self):
        self.running = False

    def toggle_sound(self):
        self.store.muted = self.sounds.muted = not self.store.muted
        self.store.save()

    def next_char(self, peek=False):
        """Random, but every letter and digit appears once before any repeats."""
        if not self.bag:
            self.bag = random.sample(CHARS, len(CHARS))
        return random.choice(CHARS) if peek else self.bag.pop()

    def make_target(self):
        """Turn the choices on the setup screen into something to shoot at."""
        pick = self.shooter_choice
        if pick["mode"] == "build":
            name = pick["build"]
            return dict(name=name, key="build:" + name, pieces=self.store.builds[name])
        ch = pick["char"] if pick["mode"] == "char" else self.next_char()
        obj = pick["obj"] or random.choice(list(S.OBJECTS))
        return dict(name=f"{ch}  ({S.OBJECTS[obj]['name']}s)", key=f"char:{ch}:{obj}",
                    char=ch, obj=obj, colors=letter_colors())

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif (event.type == pygame.KEYDOWN and event.key == pygame.K_m
              and not getattr(self.scene, "dialog", None)):
            self.toggle_sound()
        else:
            self.scene.handle(event)

    def frame(self, dt):
        for event in pygame.event.get():
            self.handle(event)
        self.background.update(dt)
        self.scene.update(dt)
        self.background.draw(self.screen)
        self.scene.draw(self.screen)

    def run(self):
        while self.running:
            self.frame(min(self.clock.tick(S.FPS) / 1000, .05))
            pygame.display.flip()
        pygame.quit()
