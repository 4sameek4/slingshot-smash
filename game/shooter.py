"""Shooter mode: knock everything off the table with the slingshot."""
import random

import pygame

from . import art, settings as S, ui
from .menus import Scene, draw_pieces
from .physics import World
from .settings import COLORS, INK, WHITE
from .ui import Button

STARS = (4, 9)            # up to 4 attempts = 3 stars, up to 9 = 2 stars, else 1


class Shooter(Scene):
    """target = dict(name, key, pieces) or dict(name, key, char, obj, colors)"""

    def __init__(self, app, target, came_from):
        super().__init__(app)
        self.target, self.came_from = target, came_from
        self.fx = art.Effects()
        self.hud = [self.back_button(), Button((132, 14, 118, 42), "Restart", self.restart, "yellow", 20)]
        for i, (ammo, info) in enumerate(S.AMMO.items()):
            self.hud.append(Button((330 + i * 62, 656, 52, 50), "", lambda a=ammo: self.set_ammo(a),
                                   (255, 246, 214), icon=art.ball(ammo, .95),
                                   selected=lambda a=ammo: self.ammo == a))
        again = target["key"] is None or "pieces" in target
        self.end_buttons = [
            Button((420, 470, 140, 54), "Again", self.restart, "yellow", 21),
            Button((570, 470, 140, 54), "Editor" if target["key"] is None else "Setup", self.back, "cyan", 21),
            Button((720, 470, 140, 54), "Menu" if again else "Next!",
                   super().back if again else self.next_round, "green", 21)]
        self.restart()

    @property
    def ammo(self):
        return self.app.shooter_choice["ammo"]

    def set_ammo(self, ammo):
        self.app.shooter_choice["ammo"] = ammo

    def restart(self):
        self.world = World()
        t = self.target
        if "pieces" in t:
            for p in t["pieces"]:
                self.world.add_piece(p["kind"], p["color"], p["x"] + S.TABLE_X, p["y"] + S.TABLE_Y,
                                     p["angle"], p["scale"])
            self.world.hold_still()
        else:
            self.world.add_letter(t["char"], t["obj"], t["colors"])
        self.attempts = 0
        self.reload = 0.0
        self.pouch = None             # position of the pulled-back ball while aiming
        self.clear_time = 0.0
        self.won = self.record = False
        self.word_wait = 0.0
        self.buttons = self.hud

    def next_round(self):
        self.app.shooter_choice["mode"] = "random"
        self.app.go(Shooter(self.app, self.app.make_target(), self.came_from))

    def back(self):
        self.app.go(self.came_from)

    # ------------------------------------------------------------ slingshot
    def pull_to(self, pos):
        rest = pygame.Vector2(S.SLING)
        pull = pygame.Vector2(pos) - rest
        if pull.length() > S.MAX_PULL:
            pull.scale_to_length(S.MAX_PULL)
        self.pouch = rest + pull
        self.pouch.y = min(self.pouch.y, S.GROUND_Y - S.AMMO[self.ammo]["radius"] - 2)

    def launch_velocity(self):
        return (pygame.Vector2(S.SLING) - self.pouch) / S.MAX_PULL * S.MAX_SPEED

    def shoot(self):
        velocity = self.launch_velocity()
        if velocity.length() > S.MAX_SPEED * .12:       # a tiny pull cancels the shot
            self.world.add_ball(self.ammo, tuple(self.pouch), tuple(velocity))
            self.attempts += 1
            self.reload = S.RELOAD_TIME
            self.app.sounds.play("shoot", .5 + velocity.length() / S.MAX_SPEED / 2)
        self.pouch = None

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.restart()
                return
            number = event.key - pygame.K_1
            if 0 <= number < len(S.AMMO):
                self.set_ammo(list(S.AMMO)[number])
                return
        if self.pouch is not None:
            if event.type == pygame.MOUSEMOTION:
                self.pull_to(event.pos)
                return
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.pull_to(event.pos)
                self.shoot()
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                self.pouch = None
                return
        if super().handle(event):
            return
        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not self.won
                and self.reload <= 0 and pygame.Vector2(event.pos).distance_to(S.SLING) < 60):
            self.pull_to(event.pos)

    # ------------------------------------------------------------ every frame
    def update(self, dt):
        self.world.update(dt)
        self.fx.update(dt)
        self.reload -= dt
        self.word_wait -= dt
        self.react()
        if not self.won and self.attempts and self.world.left() == 0:
            self.clear_time += dt
            if self.clear_time > .7:
                self.won, self.pouch = True, None
                if self.target["key"]:
                    self.record = self.app.store.record(self.target["key"], self.attempts)
                self.buttons = self.hud + self.end_buttons
                self.fx.confetti()
                self.app.sounds.play("win")

    def react(self):
        """Turn physics events into noise and sparkles."""
        heard = 0
        for what, pos, strength, thing in self.world.events:
            ball = hasattr(thing, "ammo")
            color = (COLORS["cyan"] if ball else COLORS[thing.color])
            if what == "hit":
                if heard < 4 and strength > 90:
                    self.app.sounds.play(thing.info["sound"], strength / 1600)
                    heard += 1
                if strength > 500:
                    self.fx.burst(pos, color, 5, 220)
                if strength > 1100 and self.word_wait <= 0:
                    word = random.choice(("POW!", "BAM!", "SMASH!", "BOOM!", "WHACK!"))
                    paint = COLORS[random.choice(("yellow", "orange", "pink", "cyan", "red"))]
                    self.fx.word(ui.label(word, 44, paint, INK, 4), (pos[0], pos[1] - 40))
                    self.word_wait = .5
            elif what == "shatter":
                self.app.sounds.play("shatter", .7)
                self.fx.burst(pos, art.lighten(color, .4), 14, 340, "shard", .8)
            elif what == "gone":
                self.app.sounds.play("pop", .5)
                self.fx.burst(pos, WHITE, 5, 90, "puff", .4)
        self.world.events.clear()

    def draw(self, surf):
        art.draw_table(surf)
        art.draw_sling_back(surf)
        if self.pouch is not None:
            self.draw_aim(surf)
        at = self.pouch if self.pouch is not None else pygame.Vector2(S.SLING)
        ready = self.reload <= 0 and not self.won
        art.draw_band(surf, at, front=False)
        if ready:
            pop = min(1, .3 - self.reload * 5) if self.reload > -.14 and self.attempts else 1
            art.blit_center(surf, art.ball(self.ammo), at, scale=max(.3, pop))
        art.draw_band(surf, at, front=True)
        draw_pieces(surf, self.world)
        for b in self.world.balls:
            art.blit_center(surf, art.ball(b.ammo), b.body.position, b.body.angle, b.fade)
        self.fx.draw(surf)
        self.draw_hud(surf)
        if self.won:
            self.draw_result(surf)
        for b in self.buttons:
            b.draw(surf)

    def draw_aim(self, surf):
        v = self.launch_velocity()
        for i in range(1, 15):                           # dotted flight path
            t = i * .04
            x, y = self.pouch.x + v.x * t, self.pouch.y + v.y * t + S.GRAVITY * t * t / 2
            if y < S.GROUND_Y:
                pygame.draw.circle(surf, INK, (x, y), 7 - i * .25)
                pygame.draw.circle(surf, WHITE, (x, y), 5 - i * .25)
        power = v.length() / S.MAX_SPEED
        bar = pygame.Rect(40, 660, 220, 22)
        pygame.draw.rect(surf, WHITE, bar, border_radius=9)
        color = COLORS["green" if power < .5 else "orange" if power < .85 else "red"]
        pygame.draw.rect(surf, color, (bar.x, bar.y, bar.w * power, bar.h), border_radius=9)
        pygame.draw.rect(surf, INK, bar, 3, border_radius=9)
        ui.text(surf, "POWER", 15, center=bar.center)

    def draw_hud(self, surf):
        ui.panel(surf, (390, 10, 500, 58), alpha=235)
        best = self.app.store.best.get(self.target["key"])
        for x, caption, value, color in ((478, "Attempts", self.attempts, "red"),
                                         (640, "Left", self.world.left(), "blue"),
                                         (802, "Best", best or "-", "green")):
            ui.text(surf, caption, 17, midright=(x + 14, 39))
            ui.text(surf, str(value), 28, COLORS[color], midleft=(x + 22, 37))
        ui.text(surf, "Target: " + self.target["name"], 22, WHITE, INK, 3, center=(640, 88))
        ui.text(surf, S.AMMO[self.ammo]["name"], 18, WHITE, INK, 2, midleft=(586, 682))
        if self.attempts == 0 and self.pouch is None:
            ui.text(surf, "Pull the ball back and let go!", 20, WHITE, INK, 2, center=(200, 424))

    def draw_result(self, surf):
        ui.panel(surf, (390, 170, 500, 380))
        ui.text(surf, "TABLE CLEARED!", 40, COLORS["magenta"], INK, 3, center=(640, 216))
        stars = 3 if self.attempts <= STARS[0] else 2 if self.attempts <= STARS[1] else 1
        for i in range(3):
            surf.blit(art.big_star(92, i < stars), (640 - 156 + i * 110, 252 + (12 if i != 1 else 0)))
        shots = "attempt" if self.attempts == 1 else "attempts"
        ui.text(surf, f"You used {self.attempts} {shots}", 28, center=(640, 392))
        if self.record:
            ui.text(surf, "New best score!", 22, COLORS["red"], center=(640, 434))
