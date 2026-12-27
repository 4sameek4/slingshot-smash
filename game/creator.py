"""Creator mode: stack objects on the metal table."""
import math

import pygame

from . import art, settings as S, ui
from .menus import Scene, draw_pieces, thumbnail
from .physics import World
from .settings import COLORS, INK, WHITE
from .ui import Button

CARD = (255, 246, 214)


class Creator(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.world = World(fragile=False)
        self.fx = art.Effects()
        self.kind, self.color, self.size, self.turned = "wood", "orange", "S", False
        self.held = None                 # piece being dragged: (kind, color, scale, angle)
        self.ghost = None                # where the next piece would land
        self.history = []                # for undo
        self.name = ""
        self.message, self.message_time = "", 0.0
        self.dialog = None               # None, "save", "load" or "clear"
        self.dialog_buttons = []
        self.page = 0
        self.doomed = None               # saved structure waiting for a second Delete click

        add = self.buttons.append
        add(self.back_button())
        for i, (kind, info) in enumerate(S.OBJECTS.items()):
            add(Button((26 + (i % 2) * 108, 104 + (i // 2) * 86, 98, 76), info["name"],
                       lambda k=kind: self.choose(k), CARD, 12, art.piece(kind, info["color"], 1.15),
                       selected=lambda k=kind: self.kind == k))
        for i, color in enumerate(COLORS):
            add(Button((27 + (i % 6) * 35, 394 + (i // 6) * 38, 28, 28), "",
                       lambda c=color: self.set_color(c), color, selected=lambda c=color: self.color == c))
        for i, size in enumerate(S.SIZES):
            add(Button((26 + i * 71, 502, 62, 40), size, lambda s=size: self.set_size(s), "cyan", 20,
                       selected=lambda s=size: self.size == s))
        add(Button((26, 560, 204, 42), "Turn (R)", self.turn, "purple", 19,
                   selected=lambda: self.turned))
        some = lambda: self.world.left() > 0
        for i, (caption, action, color, need) in enumerate((
                ("Undo", self.undo, "yellow", lambda: bool(self.history)),
                ("Clear", lambda: self.open("clear"), "red", some),
                ("My Saves", lambda: self.open("load"), "blue", lambda: bool(app.store.builds)),
                ("Save", self.ask_save, "green", some),
                ("Play It!", self.play, "orange", some))):
            add(Button((560 + i * 142, 14, 130, 44), caption, action, color, 19, enabled=need))

    # ------------------------------------------------------------ toolbox
    def enter(self):
        if self.held:                    # left the screen in the middle of a drag
            self.load(self.history.pop())
        self.dialog = self.held = None

    def choose(self, kind):
        self.kind, self.color = kind, S.OBJECTS[kind]["color"]

    def set_color(self, color):
        self.color = color

    def set_size(self, size):
        self.size = size

    def turn(self):
        if self.held:
            kind, color, scale, angle = self.held
            self.held = (kind, color, scale, 0.0 if angle else math.pi / 2)
        else:
            self.turned = not self.turned

    def say(self, message):
        self.message, self.message_time = message, 3.0

    def tool(self):
        return self.held or (self.kind, self.color, S.SIZES[self.size], math.pi / 2 if self.turned else 0.0)

    # ------------------------------------------------------------ building
    def snapped(self, x, kind, scale, angle):
        """Line up with the edges and centres of nearby pieces (hold Shift to switch off)."""
        if pygame.key.get_mods() & pygame.KMOD_SHIFT:
            return x
        info = S.OBJECTS[kind]
        width = (info["h"] if angle else info["w"]) * scale
        spots = [S.TABLE_X]
        for p in self.world.pieces:
            if not p.dropped:
                bb = p.shape.bb
                mid, reach = (bb.left + bb.right) / 2, (bb.right - bb.left + width) / 2 + .5
                spots += [mid, mid - reach, mid + reach]
        best = min(spots, key=lambda s: abs(s - x))
        return best if abs(best - x) < 9 else x

    def find_ghost(self, pos):
        kind, _, scale, angle = self.tool()
        x = self.snapped(pos[0], kind, scale, angle)
        return self.world.landing_spot(kind, scale, angle, x, pos[1])

    def snapshot(self):
        return [dict(kind=p.kind, color=p.color, scale=p.scale, angle=round(p.body.angle, 4),
                     x=round(p.body.position.x - S.TABLE_X, 2), y=round(p.body.position.y - S.TABLE_Y, 2))
                for p in self.world.pieces if not p.dropped]

    def load(self, pieces):
        self.world = World(fragile=False)
        for p in pieces:
            self.world.add_piece(p["kind"], p["color"], p["x"] + S.TABLE_X, p["y"] + S.TABLE_Y,
                                 p["angle"], p["scale"])

    def remember(self):
        self.history = self.history[-40:] + [self.snapshot()]

    def undo(self):
        if self.history and not self.held:
            self.load(self.history.pop())

    def place(self, pos):
        spot = self.find_ghost(pos)
        if not spot:
            self.app.sounds.play("nope")
            self.say("Place it above the metal table")
            return False
        if self.world.left() >= S.MAX_PIECES:
            self.app.sounds.play("nope")
            self.say(f"The table is full ({S.MAX_PIECES} pieces)")
            return False
        kind, color, scale, angle = self.tool()
        self.world.add_piece(kind, color, *spot, angle, scale)
        self.app.sounds.play(S.OBJECTS[kind]["sound"], .6)
        self.fx.burst((spot[0], spot[1] + S.OBJECTS[kind]["h"] * scale / 2), WHITE, 6, 90, "puff", .35)
        return True

    # ------------------------------------------------------------ dialogs
    def open(self, dialog):
        self.dialog = dialog
        self.dialog_buttons = []
        add = self.dialog_buttons.append
        if dialog == "save":
            add(Button((470, 420, 160, 52), "Save", self.finish_save, "green",
                       enabled=lambda: bool(self.name.strip())))
            add(Button((650, 420, 160, 52), "Cancel", self.close, "red"))
        elif dialog == "clear":
            add(Button((470, 420, 160, 52), "Clear", self.clear, "red"))
            add(Button((650, 420, 160, 52), "Keep", self.close, "green"))
        elif dialog == "load":
            names = sorted(self.app.store.builds, key=str.lower)
            last = max(0, (len(names) - 1) // 6)
            self.page = max(0, min(self.page, last))
            for i, name in enumerate(names[self.page * 6:][:6]):
                x, y = 300 + (i % 3) * 235, 190 + (i // 3) * 178
                add(Button((x, y, 210, 120), name, lambda n=name: self.open_build(n), CARD, 17,
                           thumbnail(self.app.store.builds[name], 170, 76)))
                add(Button((x + 50, y + 130, 110, 30), "Sure?" if name == self.doomed else "Delete",
                           lambda n=name: self.delete(n), "orange" if name == self.doomed else "red", 15))
            add(Button((560, 562, 160, 46), "Close", self.close, "orange"))
            if last:
                add(Button((300, 562, 60, 46), "<", lambda: self.turn_page(-1), "cyan", enabled=lambda: self.page > 0))
                add(Button((920, 562, 60, 46), ">", lambda: self.turn_page(1), "cyan", enabled=lambda: self.page < last))

    def turn_page(self, step):
        self.page += step
        self.open("load")

    def close(self):
        self.dialog = self.doomed = None

    def clear(self):
        self.remember()
        self.load([])
        self.name = ""
        self.close()

    def open_build(self, name):
        self.remember()
        self.load(self.app.store.builds[name])
        self.name = name
        self.close()

    def delete(self, name):
        if self.doomed != name:
            self.doomed = name           # ask first: this cannot be undone
            self.open("load")
            return
        self.doomed = None
        self.app.store.delete_build(name)
        if self.app.store.builds:
            self.open("load")
        else:
            self.close()

    def steady(self):
        if self.world.is_calm():
            return True
        self.app.sounds.play("nope")
        self.say("Wait until everything stops moving")
        return False

    def ask_save(self):
        if self.steady():
            self.open("save")

    def finish_save(self):
        name = self.name.strip()
        if not name:
            return
        self.name = name
        saved = self.app.store.add_build(name, self.snapshot())
        self.app.shooter_choice.update(mode="build", build=name)
        self.say(f'Saved "{name}"' if saved else "Windows would not let me write the save file!")
        self.close()

    def play(self):
        if self.steady():
            from .shooter import Shooter
            target = dict(name="My structure", key=None, pieces=self.snapshot())
            self.app.go(Shooter(self.app, target, self))

    # ------------------------------------------------------------ input
    def handle(self, event):
        if self.dialog:
            self.handle_dialog(event)
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.turn()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
            self.undo()
        elif event.type == pygame.MOUSEWHEEL:
            self.turn()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and not self.held:
            piece = self.world.piece_at(event.pos)
            if piece:
                self.remember()
                self.world.remove(piece)
                self.fx.burst(event.pos, COLORS[piece.color], 10, 200)
                self.app.sounds.play("pop")
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.held:
            if not self.place(event.pos):
                self.load(self.history.pop())        # bad spot: put it back
            self.held = None
        elif not super().handle(event) and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.pos[0] < 256 or event.pos[1] < 66 or self.held:
                return
            piece = self.world.piece_at(event.pos)
            self.remember()
            if piece:                                # pick it up
                turned = round(piece.body.angle / (math.pi / 2)) % 2
                self.held = (piece.kind, piece.color, piece.scale, math.pi / 2 if turned else 0.0)
                self.world.remove(piece)
            elif not self.place(event.pos):
                self.history.pop()

    def handle_dialog(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click_buttons(event.pos, self.dialog_buttons)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.close()
            elif self.dialog == "save":
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.finish_save()
                elif event.key == pygame.K_BACKSPACE:
                    self.name = self.name[:-1]
                elif event.unicode.isprintable() and len(self.name) < 16:
                    self.name += event.unicode

    # ------------------------------------------------------------ every frame
    def update(self, dt):
        self.world.update(dt)
        self.fx.update(dt)
        self.message_time -= dt
        for what, pos, _, thing in self.world.events:
            if what == "gone":
                self.fx.burst(pos, COLORS[thing.color], 8, 160)
                self.app.sounds.play("pop", .6)
        self.world.events.clear()
        mouse = pygame.mouse.get_pos()
        free = mouse[0] >= 256 and mouse[1] >= 66 and not self.dialog
        hovering = None if self.held else self.world.piece_at(mouse)
        self.hovering = hovering if free else None
        self.ghost = self.find_ghost(mouse) if free and not hovering else None

    def draw(self, surf):
        art.draw_table(surf)
        draw_pieces(surf, self.world)
        kind, color, scale, angle = self.tool()
        if self.ghost:
            pulse = .5 + .15 * math.sin(self.app.background.t * 6)
            art.blit_center(surf, art.piece(kind, color, scale), self.ghost, angle, pulse)
        if self.held:
            art.blit_center(surf, art.piece(kind, color, scale), pygame.mouse.get_pos(), angle, .9)
        elif self.hovering:
            pts = [self.hovering.body.local_to_world(v) for v in self.hovering.shape.get_vertices()]
            pygame.draw.polygon(surf, COLORS["yellow"], [tuple(p) for p in pts], 4)
        self.fx.draw(surf)

        ui.panel(surf, (12, 68, 236, 548), alpha=240)
        ui.text(surf, "Object", 17, topleft=(28, 74))
        ui.text(surf, f"Colour: {self.color}", 17, topleft=(28, 362))
        ui.text(surf, "Size", 17, topleft=(28, 472))
        super().draw(surf)
        ui.text(surf, f"Pieces: {self.world.left()}", 24, WHITE, INK, 3, topleft=(272, 16))
        hint = "Click: place    Drag: move    Right-click: delete    R / wheel: turn    Shift: no snapping"
        ui.text(surf, hint, 17, WHITE, INK, 2, center=(740, 694))
        if self.message_time > 0:
            ui.text(surf, self.message, 26, COLORS["yellow"], INK, 3, center=(S.TABLE_X, 96))
        if self.dialog:
            self.draw_dialog(surf)

    def draw_dialog(self, surf):
        shade = pygame.Surface((S.W, S.H), pygame.SRCALPHA)
        shade.fill((*INK, 130))
        surf.blit(shade, (0, 0))
        if self.dialog == "load":
            ui.panel(surf, (270, 110, 740, 520))
            ui.text(surf, "My saved structures", 30, COLORS["blue"], center=(640, 150))
        else:
            ui.panel(surf, (420, 230, 440, 270))
            if self.dialog == "clear":
                ui.text(surf, "Clear the whole table?", 28, COLORS["red"], center=(640, 310))
                ui.text(surf, "(Undo can bring it back)", 18, center=(640, 360))
            else:
                ui.text(surf, "Name your structure", 28, COLORS["blue"], center=(640, 272))
                pygame.draw.rect(surf, WHITE, (460, 304, 360, 54), border_radius=10)
                pygame.draw.rect(surf, INK, (460, 304, 360, 54), 3, border_radius=10)
                caret = "|" if self.app.background.t % 1 < .5 else " "
                ui.text(surf, self.name + caret, 24, midleft=(474, 331))
                if self.name.strip() in self.app.store.builds:
                    ui.text(surf, "This replaces the saved one", 17, COLORS["red"], center=(640, 384))
        for b in self.dialog_buttons:
            b.draw(surf)
