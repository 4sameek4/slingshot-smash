"""Main menu, help, object chooser and the shooter setup screen."""
import math

import pygame

from . import art, settings as S, ui
from .glyphs import CHARS
from .physics import World
from .settings import COLORS, INK, WHITE
from .ui import Button


class Scene:
    """Base class: a screen with buttons on the playground background."""
    title = None

    def __init__(self, app):
        self.app = app
        self.buttons = []

    def enter(self):
        """Called every time the screen is shown."""

    def back(self):
        self.app.go(Menu(self.app))

    def back_button(self):
        return Button((16, 14, 104, 42), "Back", self.back, "red", 20)

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.sounds.play("click")
            self.back()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.click_buttons(event.pos)
        return False

    def click_buttons(self, pos, buttons=None):
        for b in list(buttons if buttons is not None else self.buttons):
            if b.click(pos):
                self.app.sounds.play("click")
                return True
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        if self.title:
            ui.text(surf, self.title, 40, COLORS["yellow"], INK, 4, center=(S.W // 2, 40))
        for b in self.buttons:
            b.draw(surf)


def draw_pieces(surf, world):
    for p in world.pieces:
        art.blit_center(surf, art.piece(p.kind, p.color, p.scale), p.body.position, p.body.angle, p.fade)


def thumbnail(pieces, w, h):
    """Small picture of a saved structure."""
    big = pygame.Surface((S.TABLE_W + 40, 400), pygame.SRCALPHA)
    for p in pieces:
        art.blit_center(big, art.piece(p["kind"], p["color"], p["scale"]),
                        (p["x"] + big.get_width() / 2, p["y"] + 396), p["angle"])
    box = big.get_bounding_rect()
    if not box.w or not box.h:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    f = min(w / box.w, h / box.h, 1)
    return pygame.transform.smoothscale(big.subsurface(box), (max(1, int(box.w * f)), max(1, int(box.h * f))))


class Menu(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.time = 0.0
        self.show_letter()
        x = 160
        self.buttons = [
            Button((x, 236, 330, 82), "CREATE", lambda: app.go(PickObject(app)), "green", 34),
            Button((x, 338, 330, 82), "SHOOT", lambda: app.go(Setup(app)), "orange", 34),
            Button((x, 440, 330, 58), "How to play", lambda: app.go(Help(app)), "cyan", 24),
            Button((x, 518, 158, 54), "", app.toggle_sound, "purple", 20),
            Button((x + 172, 518, 158, 54), "Quit", app.quit, "red", 20),
        ]

    def show_letter(self):
        self.world = World()
        self.world.add_letter(self.app.next_char(peek=True), self.app.rng.choice(list(S.OBJECTS)))

    def back(self):
        pass                      # Esc does nothing here, so you cannot quit by accident

    def update(self, dt):
        self.time += dt
        if self.time > 3.5:
            self.time = 0
            self.show_letter()

    def draw(self, surf):
        art.draw_table(surf)
        draw_pieces(surf, self.world)
        self.buttons[3].caption = "Sound: off" if self.app.store.muted else "Sound: on"
        names = ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "magenta", "pink")
        letters = [ui.label(ch, 78, COLORS[names[i % 9]], INK, 6) for i, ch in enumerate(S.TITLE.upper())]
        x = (S.W - sum(i.get_width() - 10 for i in letters)) / 2
        for i, img in enumerate(letters):
            surf.blit(img, (x, 58 + math.sin(self.app.background.t * 2.6 + i * .55) * 9))
            x += img.get_width() - 10
        super().draw(surf)


class Help(Scene):
    title = "HOW TO PLAY"
    LINES = (
        ("CREATE - build your own structure", "green"),
        "Choose an object, a colour and a size, then click above the metal table to stack it.",
        "Drag a piece to move it. Right-click a piece to delete it. R or mouse wheel turns it.",
        "Save your structure, or press Play It to attack it straight away.",
        ("SHOOT - knock everything off the table", "orange"),
        "Choose a ball and a target. The default is a surprise letter or digit.",
        "Hold the ball in the slingshot, pull back, aim with the dots and let go.",
        "Every shot counts as one attempt. Clear the whole table in as few as you can!",
        ("Handy keys", "cyan"),
        "1-4 change ball    R restart (shooter)    Ctrl+Z undo (creator)",
        "M sound on/off    F11 full screen    Esc go back",
    )

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [self.back_button()]

    def draw(self, surf):
        ui.panel(surf, (120, 84, 1040, 560))
        y = 104
        for line in self.LINES:
            if isinstance(line, tuple):
                y += 12
                ui.text(surf, line[0], 27, COLORS[line[1]], INK, 2, topleft=(160, y))
                y += 48
            else:
                ui.text(surf, line, 20, topleft=(180, y))
                y += 40
        super().draw(surf)


class PickObject(Scene):
    title = "CHOOSE AN OBJECT TO BUILD WITH"

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [self.back_button()]
        for i, (kind, info) in enumerate(S.OBJECTS.items()):
            rect = (205 + (i % 3) * 300, 130 + (i // 3) * 240, 270, 210)
            self.buttons.append(Button(rect, info["name"], lambda k=kind: self.pick(k),
                                       (255, 246, 214), 24, art.piece(kind, info["color"], 3.0)))

    def pick(self, kind):
        from .creator import Creator
        if self.app.creator is None:
            self.app.creator = Creator(self.app)     # kept, so unsaved work is not lost
        self.app.creator.choose(kind)
        self.app.go(self.app.creator)

    def draw(self, surf):
        super().draw(surf)
        ui.text(surf, "You can switch objects any time while building.", 22, WHITE, INK, 2,
                center=(S.W // 2, 640))


class Setup(Scene):
    title = "SHOOTER MODE"
    PER_PAGE = 5

    def __init__(self, app):
        super().__init__(app)
        self.pick = app.shooter_choice       # remembered between games
        self.page = 0

    def enter(self):
        self.rebuild()

    def set(self, **changes):
        self.pick.update(changes)
        self.rebuild()

    def turn_page(self, step):
        self.page += step
        self.rebuild()

    def rebuild(self):
        pick, store = self.pick, self.app.store
        names = sorted(store.builds, key=str.lower)
        if pick["build"] not in names:
            pick["build"] = names[0] if names else None
        card = (255, 246, 214)
        self.buttons = [self.back_button()]
        add = self.buttons.append
        for i, (ammo, info) in enumerate(S.AMMO.items()):
            add(Button((160 + i * 245, 116, 225, 118), info["name"], lambda a=ammo: self.set(ammo=a), card, 20,
                       art.ball(ammo, 1.5), info["tip"], selected=lambda a=ammo: pick["ammo"] == a))
        for i, (mode, caption, color) in enumerate((("random", "Surprise me! (A-Z, 0-9)", "magenta"),
                                                    ("char", "Pick a letter", "blue"),
                                                    ("build", "My structures", "green"))):
            add(Button((160 + i * 327, 286, 306, 44), caption, lambda m=mode: self.set(mode=m), color, 20,
                       selected=lambda m=mode: pick["mode"] == m))
        if pick["mode"] == "char":
            for i, ch in enumerate(CHARS):
                add(Button((160 + (i % 18) * 53.5, 348 + (i // 18) * 50, 47, 40), ch,
                           lambda c=ch: self.set(char=c), card, 22, selected=lambda c=ch: pick["char"] == c))
        elif pick["mode"] == "build":
            last = max(0, (len(names) - 1) // self.PER_PAGE)
            self.page = max(0, min(self.page, last))
            for i, name in enumerate(names[self.page * self.PER_PAGE:][:self.PER_PAGE]):
                add(Button((210 + i * 174, 346, 162, 96), name, lambda n=name: self.set(build=n), card, 15,
                           thumbnail(store.builds[name], 130, 58), selected=lambda n=name: pick["build"] == n))
            if last:
                add(Button((160, 366, 40, 54), "<", lambda: self.turn_page(-1), "orange",
                           enabled=lambda: self.page > 0))
                add(Button((1084, 366, 40, 54), ">", lambda: self.turn_page(1), "orange",
                           enabled=lambda: self.page < last))
        if pick["mode"] != "build":
            add(Button((160, 488, 124, 96), "Any", lambda: self.set(obj=None), card, 16,
                       ui.label("?", 44, COLORS["magenta"], INK), selected=lambda: pick["obj"] is None))
            for i, (kind, info) in enumerate(S.OBJECTS.items()):
                add(Button((299 + i * 139, 488, 126, 96), info["name"], lambda k=kind: self.set(obj=k), card, 15,
                           art.piece(kind, info["color"], 1.4), selected=lambda k=kind: pick["obj"] == k))
        add(Button((490, 612, 300, 66), "PLAY!", self.play, "green", 34,
                   enabled=lambda: pick["mode"] != "build" or pick["build"] is not None))

    def play(self):
        from .shooter import Shooter
        self.app.go(Shooter(self.app, self.app.make_target(), self))

    def draw(self, surf):
        ui.panel(surf, (124, 76, 1032, 622), alpha=235)
        ui.text(surf, "1. Choose your ball", 20, topleft=(160, 84))
        ui.text(surf, "2. Choose your target", 20, topleft=(160, 252))
        if self.pick["mode"] == "random":
            ui.text(surf, "A surprise letter or digit every round", 26, COLORS["purple"],
                    center=(S.W // 2, 392))
        if self.pick["mode"] == "build":
            if not self.app.store.builds:
                ui.text(surf, "Nothing saved yet. Build something in Create mode first!", 22,
                        COLORS["purple"], center=(S.W // 2, 392))
        else:
            ui.text(surf, "3. What is it made of?", 20, topleft=(160, 454))
        super().draw(surf)
