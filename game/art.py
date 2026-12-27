"""Every picture in the game is drawn by code here - there are no image files.

Shapes are drawn 4x too big and then shrunk, which gives smooth cartoon edges.
"""
import math
import random
from functools import lru_cache

import pygame

from . import settings as S
from .settings import COLORS, INK, WHITE

Q = 4                     # super-sampling factor
PAD = 3                   # empty border around sprites


def lighten(c, amount=0.4):
    return tuple(int(v + (255 - v) * amount) for v in c[:3])


def darken(c, amount=0.3):
    return tuple(int(v * (1 - amount)) for v in c[:3])


def sprite(w, h, paint, bg=(0, 0, 0)):
    """Create a w*h sprite. paint(surface, k) draws it at k times the size."""
    big = pygame.Surface((int(w * Q), int(h * Q)), pygame.SRCALPHA)
    big.fill((*bg, 0))
    paint(big, Q)
    return pygame.transform.smoothscale(big, (int(w), int(h)))


def blit_center(surf, img, pos, angle=0.0, alpha=1.0, scale=1.0):
    """angle is in radians, clockwise on screen (same as the physics engine)."""
    degrees = math.degrees(angle) % 360
    if min(degrees, 360 - degrees) > 0.4 or scale != 1.0:
        img = pygame.transform.rotozoom(img, -degrees, scale)
    if alpha < 1:
        img = img.copy()
        img.set_alpha(max(0, int(alpha * 255)))
    surf.blit(img, img.get_rect(center=(round(pos[0]), round(pos[1]))))


def blit_pivot(surf, img, pivot, anchor, angle):
    """Rotate img (degrees) around `anchor` (a point in it) placed at `pivot`."""
    offset = pygame.Vector2(img.get_rect().center) - anchor
    turned = pygame.transform.rotozoom(img, -angle, 1)
    surf.blit(turned, turned.get_rect(center=pygame.Vector2(pivot) + offset.rotate(angle)))


# ==================================================================== objects
@lru_cache(maxsize=None)
def piece(kind, color, scale=1.0):
    info, base = S.OBJECTS[kind], COLORS[color]
    w, h = info["w"] * scale, info["h"] * scale
    light, dark = lighten(base), darken(base, 0.28)

    def paint(s, k):
        k_line = int(2.4 * k)
        x0, y0, ww, hh = PAD * k, PAD * k, w * k, h * k

        def box(fx, fy, fw, fh):
            return pygame.Rect(x0 + fx * ww, y0 + fy * hh, fw * ww, fh * hh)

        def slab(rect, color_, r, line=INK):
            pygame.draw.rect(s, color_, rect, border_radius=int(r * k))
            if line:
                pygame.draw.rect(s, line, rect, k_line, border_radius=int(r * k))

        full = box(0, 0, 1, 1)
        if kind == "wood":
            slab(full, base, 4, None)
            pygame.draw.rect(s, dark, box(0, .82, 1, .18), border_radius=3 * k)
            for i, fy in enumerate((.24, .46, .68)):       # wavy grain
                pts = [(x0 + ww * (.1 + .8 * t / 12),
                        y0 + hh * fy + math.sin(t * .8 + i * 2) * hh * .035) for t in range(13)]
                pygame.draw.lines(s, dark, False, pts, int(1.5 * k))
            knot = box(.55, .33, .24, .2)
            pygame.draw.ellipse(s, base, knot)
            pygame.draw.ellipse(s, dark, knot, int(1.5 * k))
            pygame.draw.rect(s, light, box(.1, .08, .8, .08), border_radius=k)
            pygame.draw.rect(s, INK, full, k_line, border_radius=4 * k)
        elif kind == "brick":
            slab(full, base, 3, None)
            pygame.draw.rect(s, light, box(.05, .1, .9, .13), border_radius=k)
            pygame.draw.rect(s, dark, box(.03, .78, .94, .18), border_radius=k)
            for fx in (.25, .5, .75):                       # three holes
                hole = pygame.Rect(0, 0, .15 * ww, .3 * hh)
                hole.center = x0 + fx * ww, y0 + .5 * hh
                pygame.draw.ellipse(s, darken(base, .5), hole)
            pygame.draw.rect(s, INK, full, k_line, border_radius=3 * k)
        elif kind == "glass":
            body = box(0, .2, 1, .8)
            pygame.draw.rect(s, (*lighten(base, .45), 175), body, border_radius=8 * k)
            pygame.draw.rect(s, (*base, 215), box(.09, .5, .82, .44), border_radius=6 * k)
            for fx, fy, r in ((.35, .72, .06), (.62, .62, .05), (.55, .83, .04)):
                pygame.draw.circle(s, lighten(base, .7), (x0 + fx * ww, y0 + fy * hh), r * ww)
            pygame.draw.rect(s, WHITE, box(.14, .32, .11, .44), border_radius=3 * k)
            pygame.draw.rect(s, WHITE, box(.31, .32, .07, .18), border_radius=2 * k)
            pygame.draw.rect(s, INK, body, k_line, border_radius=8 * k)
            slab(box(.08, 0, .84, .24), COLORS["golden"], 3)
        elif kind == "plastic":
            body = box(0, .22, 1, .78)
            slab(body, base, 6, None)
            pygame.draw.rect(s, dark, box(.78, .3, .16, .64), border_radius=3 * k)
            label = box(.04, .46, .92, .32)
            pygame.draw.rect(s, WHITE, label)
            cx, cy = label.center                           # smiley on the label
            for side in (-1, 1):
                pygame.draw.circle(s, INK, (cx + side * .13 * ww, cy - .05 * hh), .05 * ww)
            pygame.draw.arc(s, INK, (cx - .15 * ww, cy - .1 * hh, .3 * ww, .2 * hh),
                            math.pi, math.tau, int(1.6 * k))
            pygame.draw.rect(s, light, box(.12, .28, .3, .08), border_radius=k)
            pygame.draw.rect(s, INK, body, k_line, border_radius=6 * k)
            slab(box(.1, 0, .8, .26), WHITE if color != "white" else COLORS["red"], 4)
        elif kind == "tin":
            silver, shade = (214, 222, 234), (160, 170, 188)
            slab(full, silver, 4, None)
            pygame.draw.rect(s, shade, box(.76, .05, .2, .9), border_radius=2 * k)
            pygame.draw.rect(s, base, box(0, .24, 1, .54))
            pygame.draw.rect(s, dark, box(.76, .24, .24, .54))
            pygame.draw.rect(s, light, box(.1, .24, .12, .54))
            star(s, (x0 + .48 * ww, y0 + .51 * hh), .2 * ww,
                 COLORS["yellow"] if color not in ("yellow", "golden", "white") else COLORS["red"])
            for fy in (.12, .24, .78, .88):
                pygame.draw.line(s, INK, (x0, y0 + fy * hh), (x0 + ww, y0 + fy * hh), int(1.3 * k))
            pygame.draw.rect(s, INK, full, k_line, border_radius=4 * k)
        elif kind == "metal":
            slab(full, base, 3, None)
            pygame.draw.polygon(s, lighten(base, .55), [
                (x0 + .2 * ww, y0 + .95 * hh), (x0 + .42 * ww, y0 + .95 * hh),
                (x0 + .9 * ww, y0 + .05 * hh), (x0 + .68 * ww, y0 + .05 * hh)])
            pygame.draw.rect(s, dark, full, int(6 * k), border_radius=3 * k)
            for fx in (.17, .83):                           # rivets
                for fy in (.17, .83):
                    at = (x0 + fx * ww, y0 + fy * hh)
                    pygame.draw.circle(s, INK, at, 2.9 * k)
                    pygame.draw.circle(s, (225, 232, 242), at, 1.8 * k)
            pygame.draw.rect(s, INK, full, k_line, border_radius=3 * k)

    return sprite(math.ceil(w + 2 * PAD), math.ceil(h + 2 * PAD), paint)


@lru_cache(maxsize=None)
def ball(ammo, scale=1.0):
    r = S.AMMO[ammo]["radius"] * scale
    size = math.ceil(2 * (r + PAD))

    def paint(s, k):
        c, rr = size * k / 2, r * k
        line = int(2.4 * k)

        def ring():
            pygame.draw.circle(s, INK, (c, c), rr, line)

        def shine(col, dx=-.38, dy=-.42, sz=.2):
            pygame.draw.circle(s, col, (c + dx * rr, c + dy * rr), sz * rr)

        if ammo == "wood":
            base = (214, 138, 66)
            pygame.draw.circle(s, base, (c, c), rr)
            for f in (.75, .5, .25):
                pygame.draw.circle(s, darken(base, .25), (c + 1.5 * k, c + 1.5 * k), rr * f, int(1.4 * k))
            shine(lighten(base, .6))
        elif ammo == "metal":
            pygame.draw.circle(s, (92, 104, 132), (c, c), rr)
            pygame.draw.circle(s, (142, 156, 186), (c - .12 * rr, c - .12 * rr), rr * .75)
            pygame.draw.circle(s, (184, 197, 222), (c - .22 * rr, c - .24 * rr), rr * .45)
            shine(WHITE)
        elif ammo == "paper":
            rng = random.Random(4)
            pts = [(c + math.cos(a * math.tau / 13) * rr * (1 if a % 2 else .86),
                    c + math.sin(a * math.tau / 13) * rr * (1 if a % 2 else .86)) for a in range(13)]
            pygame.draw.polygon(s, (250, 248, 238), pts)
            for _ in range(7):
                a, b = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
                pygame.draw.line(s, (178, 178, 192),
                                 (c + math.cos(a) * rr * .75, c + math.sin(a) * rr * .75),
                                 (c + math.cos(b) * rr * .3, c + math.sin(b) * rr * .3), int(1.5 * k))
            pygame.draw.polygon(s, INK, pts, line)
            return
        elif ammo == "glass":
            pygame.draw.circle(s, (120, 225, 245, 190), (c, c), rr)
            swirl = pygame.Rect(c - .5 * rr, c - .62 * rr, rr, 1.24 * rr)
            pygame.draw.arc(s, COLORS["magenta"], swirl, 1.6, 4.7, int(3.2 * k))
            pygame.draw.arc(s, COLORS["yellow"], swirl.move(int(.3 * rr), 0), 1.6, 4.7, int(3.2 * k))
            shine(WHITE)
            shine(WHITE, .45, .4, .1)
        ring()

    return sprite(size, size, paint)


def star(surf, center, r, color, line=0):
    pts = [(center[0] + math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else .45),
            center[1] - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else .45)) for i in range(10)]
    pygame.draw.polygon(surf, color, pts)
    if line:
        pygame.draw.polygon(surf, INK, pts, line)


@lru_cache(maxsize=None)
def big_star(size, on):
    def paint(s, k):
        star(s, (size * k / 2, size * k / 2 + 2 * k), size * k * .46,
             COLORS["yellow"] if on else (190, 192, 208), int(3 * k))
    return sprite(size, size, paint)


# ==================================================================== slingshot & table
@lru_cache(maxsize=None)
def sling_fork():
    def paint(s, k):
        for color, width in ((INK, 25), ((176, 100, 48), 19), ((216, 140, 76), 6)):
            for a, b in (((50, 168), (50, 88)), ((50, 88), (22, 26)), ((50, 88), (78, 26))):
                pygame.draw.line(s, color, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), width * k)
                for p in (a, b):
                    pygame.draw.circle(s, color, (p[0] * k, p[1] * k), width * k / 2)
        for x in (22, 78):                                  # red grips
            pygame.draw.rect(s, INK, ((x - 14) * k, 24 * k, 28 * k, 17 * k), border_radius=5 * k)
            pygame.draw.rect(s, COLORS["red"], ((x - 11) * k, 27 * k, 22 * k, 11 * k), border_radius=3 * k)
    return sprite(100, 182, paint, (120, 70, 40))


def fork_tips():
    x, y = S.SLING
    return (x - 28, y - 6), (x + 28, y - 6)


def draw_sling_back(surf):
    x, y = S.SLING
    surf.blit(sling_fork(), (x - 50, y - 38))


def draw_band(surf, pouch, front):
    """Elastic band. The back half goes behind the ball, the front half over it."""
    tip = fork_tips()[0 if front else 1]
    for color, width in ((INK, 11), (COLORS["magenta"], 6)):
        pygame.draw.line(surf, color, tip, pouch, width)
        pygame.draw.circle(surf, color, pouch, width // 2)


@lru_cache(maxsize=None)
def table():
    w, h = S.TABLE_W + 20, S.GROUND_Y - S.TABLE_Y + 14

    def paint(s, k):
        steel, light, dark = (150, 164, 190), (222, 230, 244), (100, 112, 142)
        for x in (46, w - 46):                              # legs
            rect = pygame.Rect((x - 11) * k, 14 * k, 22 * k, (h - 26) * k)
            pygame.draw.rect(s, steel, rect)
            pygame.draw.rect(s, light, (rect.x + 5 * k, rect.y, 4 * k, rect.h))
            pygame.draw.rect(s, INK, rect, 3 * k)
            foot = pygame.Rect((x - 21) * k, (h - 16) * k, 42 * k, 13 * k)
            pygame.draw.rect(s, dark, foot, border_radius=5 * k)
            pygame.draw.rect(s, INK, foot, 3 * k, border_radius=5 * k)
        bar = pygame.Rect(56 * k, (h - 70) * k, (w - 112) * k, 13 * k)
        pygame.draw.rect(s, dark, bar)
        pygame.draw.rect(s, INK, bar, 3 * k)
        top = pygame.Rect(10 * k, 0, S.TABLE_W * k, (S.TABLE_H + 2) * k)
        pygame.draw.rect(s, steel, top, border_radius=4 * k)
        pygame.draw.rect(s, light, (14 * k, 4 * k, (S.TABLE_W - 8) * k, 4 * k), border_radius=2 * k)
        for x in range(34, S.TABLE_W, 42):
            pygame.draw.circle(s, dark, (x * k, 13 * k), 2.4 * k)
        pygame.draw.rect(s, INK, top, 3 * k, border_radius=4 * k)
    return sprite(w, h, paint)


def draw_table(surf):
    surf.blit(table(), (S.TABLE_X - S.TABLE_W / 2 - 10, S.TABLE_Y))


# ==================================================================== playground
def _kid(s, k, x, y, shirt, hair, skin=(255, 208, 170)):
    """A little cartoon child, sitting. (x, y) is the seat."""
    def c(color, dx, dy, r):
        pygame.draw.circle(s, INK, ((x + dx) * k, (y + dy) * k), (r + 1.6) * k)
        pygame.draw.circle(s, color, ((x + dx) * k, (y + dy) * k), r * k)

    for dx in (4, 9):
        pygame.draw.line(s, INK, ((x + dx) * k, (y - 3) * k), ((x + dx + 6) * k, (y + 12) * k), 6 * k)
        pygame.draw.line(s, COLORS["blue"], ((x + dx) * k, (y - 3) * k), ((x + dx + 6) * k, (y + 11) * k), 3 * k)
    body = pygame.Rect((x - 7) * k, (y - 22) * k, 15 * k, 22 * k)
    pygame.draw.rect(s, shirt, body, border_radius=5 * k)
    pygame.draw.rect(s, INK, body, int(1.8 * k), border_radius=5 * k)
    c(hair, -1, -33, 10.5)
    c(skin, 1, -31, 8.5)
    for dx in (0, 6):
        pygame.draw.circle(s, INK, ((x + dx) * k, (y - 32) * k), 1.3 * k)
    pygame.draw.arc(s, INK, ((x - 1) * k, (y - 32) * k, 8 * k, 6 * k), math.pi, math.tau, int(1.3 * k))


class Playground:
    """The animated background, shared by every screen."""

    def __init__(self):
        self.t = 0.0
        rng = random.Random(7)
        self.back = self._scenery()
        self.sun = sprite(190, 190, self._paint_sun, COLORS["yellow"])
        self.cloud_img = [sprite(150, 74, self._paint_cloud, WHITE),
                          pygame.transform.smoothscale(sprite(150, 74, self._paint_cloud, WHITE), (105, 52))]
        self.clouds = [[rng.uniform(0, S.W), y, sp, i % 2] for i, (y, sp) in enumerate(
            ((58, 9), (130, 14), (30, 17), (185, 8), (96, 12)))]
        self.swings = [self._swing_sprite(COLORS["red"], (92, 50, 30)),
                       self._swing_sprite(COLORS["purple"], (250, 200, 60))]
        self.saw = sprite(190, 80, self._paint_seesaw)
        self.balloons = [(sprite(40, 90, lambda s, k, c=COLORS[c]: self._paint_balloon(s, k, c)), x, off)
                         for c, x, off in (("red", 440, 0), ("magenta", 1215, 300), ("golden", 40, 520))]
        self.wings = {c: sprite(22, 18, lambda s, k, c=c: self._paint_butterfly(s, k, COLORS[c]))
                      for c in ("magenta", "orange", "cyan")}
        self.kite = sprite(56, 70, self._paint_kite)
        self.wheel = sprite(96, 96, self._paint_pinwheel)

    # ---- pictures that never change
    def _scenery(self):
        k = 2
        s = pygame.Surface((S.W * k, S.H * k))
        top, low = (92, 196, 250), (214, 244, 255)
        for y in range(S.GROUND_Y * k):
            f = y / (S.GROUND_Y * k)
            pygame.draw.line(s, [a + (b - a) * f for a, b in zip(top, low)], (0, y), (S.W * k, y))
        # rainbow
        for i, c in enumerate(("red", "orange", "yellow", "green", "cyan", "blue", "purple")):
            soft = lighten(COLORS[c], .66)
            pygame.draw.circle(s, soft, (640 * k, 660 * k), (560 - i * 13) * k, 13 * k + 2)
        # hills
        for color, pts in (((156, 224, 150), (0, 500, 210, 80, .009)), ((120, 208, 118), (3, 550, 240, 50, .013))):
            phase, base, _, amp, freq = pts
            line = [(x * k, (base + math.sin(x * freq + phase) * amp * .6) * k) for x in range(0, S.W + 8, 8)]
            pygame.draw.polygon(s, color, [(0, S.H * k), *line, (S.W * k, S.H * k)])
        # trees
        for x, y, r in ((60, 560, 44), (560, 566, 34), (1236, 548, 48)):
            pygame.draw.rect(s, (150, 96, 56), ((x - 7) * k, y * k, 14 * k, 80 * k))
            for dx, dy, f in ((-.6, .1, .7), (.6, .1, .7), (0, -.45, .85), (0, .1, .8)):
                pygame.draw.circle(s, (52, 164, 84), ((x + dx * r) * k, (y + dy * r) * k), r * f * k)
            for dx, dy in ((-.5, -.2), (.3, -.6), (.5, .2), (-.1, .2)):
                pygame.draw.circle(s, COLORS["red"], ((x + dx * r) * k, (y + dy * r) * k), 4 * k)
        # picket fence
        for x in range(-6, S.W, 26):
            pts = [(x, 640), (x, 602), (x + 8, 592), (x + 16, 602), (x + 16, 640)]
            pygame.draw.polygon(s, (250, 246, 236), [(a * k, b * k) for a, b in pts])
            pygame.draw.polygon(s, (206, 200, 206), [(a * k, b * k) for a, b in pts], k)
        for y in (608, 624):
            pygame.draw.rect(s, (238, 232, 226), (0, y * k, S.W * k, 5 * k))
        # grass and sand
        pygame.draw.rect(s, (92, 200, 80), (0, S.GROUND_Y * k, S.W * k, 90 * k))
        pygame.draw.rect(s, (68, 172, 66), (0, S.GROUND_Y * k, S.W * k, 7 * k))
        pygame.draw.ellipse(s, (250, 222, 150), (620 * k, 652 * k, 500 * k, 46 * k))
        rng = random.Random(3)
        for _ in range(70):
            x, y = rng.randrange(S.W) * k, rng.randrange(S.GROUND_Y + 16, S.H) * k
            pygame.draw.lines(s, (62, 164, 62), False, [(x - 5 * k, y - 6 * k), (x, y), (x + 5 * k, y - 7 * k)], k)
        for _ in range(26):
            x, y = rng.randrange(S.W) * k, rng.randrange(S.GROUND_Y + 18, S.H - 6) * k
            c = COLORS[rng.choice(("red", "white", "pink", "yellow", "purple"))]
            for a in range(5):
                pygame.draw.circle(s, c, (x + math.cos(a * 1.257) * 4 * k, y + math.sin(a * 1.257) * 4 * k), 3 * k)
            pygame.draw.circle(s, COLORS["orange"], (x, y), 2 * k)
        # swing frame
        for a, b in (((272, 642), (296, 462)), ((320, 642), (296, 462)),
                     ((440, 642), (464, 462)), ((488, 642), (464, 462)), ((288, 462), (472, 462))):
            for color, width in ((INK, 11), (COLORS["blue"], 7)):
                pygame.draw.line(s, color, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), width * k)
                pygame.draw.circle(s, color, (b[0] * k, b[1] * k), width * k // 2)
        # slide
        ladder, chute = COLORS["purple"], COLORS["orange"]
        for x in (1188, 1216):
            pygame.draw.line(s, INK, (x * k, 642 * k), (x * k, 474 * k), 9 * k)
            pygame.draw.line(s, ladder, (x * k, 640 * k), (x * k, 476 * k), 5 * k)
        for y in range(520, 640, 22):
            pygame.draw.line(s, INK, (1188 * k, y * k), (1216 * k, y * k), 5 * k)
        path = [(1184 - 100 * t / 20, 510 + 116 * (t / 20) ** 1.0 + 10 * math.sin(t / 20 * math.pi)) for t in range(21)]
        path += [(1070, 630)]
        for color, width in ((INK, 20), (chute, 14), (lighten(chute), 4)):
            for p, q in zip(path, path[1:]):
                pygame.draw.line(s, color, (p[0] * k, p[1] * k), (q[0] * k, q[1] * k), width * k)
                pygame.draw.circle(s, color, (q[0] * k, q[1] * k), width * k // 2)
        pygame.draw.rect(s, INK, (1178 * k, 504 * k, 46 * k, 13 * k), border_radius=4 * k)
        pygame.draw.rect(s, COLORS["yellow"], (1181 * k, 507 * k, 40 * k, 7 * k), border_radius=2 * k)
        return pygame.transform.smoothscale(s, (S.W, S.H)).convert()

    # ---- pictures that move
    @staticmethod
    def _paint_sun(s, k):
        c = 95 * k
        for i in range(12):
            a = i * math.tau / 12
            pts = [(c + math.cos(a + d) * r * k, c + math.sin(a + d) * r * k)
                   for d, r in ((-.13, 56), (0, 90 if i % 2 else 76), (.13, 56))]
            pygame.draw.polygon(s, COLORS["orange"] if i % 2 else COLORS["yellow"], pts)

    @staticmethod
    def _paint_cloud(s, k):
        for x, y, r in ((34, 48, 22), (64, 34, 29), (98, 38, 25), (120, 50, 19)):
            pygame.draw.circle(s, WHITE, (x * k, y * k), r * k)
        pygame.draw.rect(s, WHITE, (30 * k, 46 * k, 92 * k, 24 * k), border_radius=12 * k)

    @staticmethod
    def _swing_sprite(shirt, hair):
        def paint(s, k):
            for x in (22, 50):
                pygame.draw.line(s, INK, (36 * k, 2 * k), (x * k, 122 * k), 2 * k)
            _kid(s, k, 34, 122, shirt, hair)
            pygame.draw.rect(s, INK, (17 * k, 120 * k, 38 * k, 8 * k), border_radius=3 * k)
            pygame.draw.rect(s, COLORS["yellow"], (19 * k, 122 * k, 34 * k, 4 * k), border_radius=2 * k)
        return sprite(72, 142, paint, INK)

    @staticmethod
    def _paint_seesaw(s, k):
        _kid(s, k, 22, 52, COLORS["green"], (60, 40, 40))
        _kid(s, k, 160, 52, COLORS["pink"], (210, 90, 40), (200, 140, 100))
        pygame.draw.rect(s, INK, (4 * k, 50 * k, 182 * k, 12 * k), border_radius=5 * k)
        pygame.draw.rect(s, COLORS["cyan"], (7 * k, 53 * k, 176 * k, 6 * k), border_radius=3 * k)

    @staticmethod
    def _paint_balloon(s, k, c):
        pygame.draw.lines(s, INK, False, [((20 + math.sin(y * .2) * 3) * k, y * k) for y in range(50, 90, 3)], k)
        pygame.draw.ellipse(s, c, (3 * k, 3 * k, 34 * k, 44 * k))
        pygame.draw.ellipse(s, INK, (3 * k, 3 * k, 34 * k, 44 * k), 2 * k)
        pygame.draw.polygon(s, c, [(15 * k, 52 * k), (25 * k, 52 * k), (20 * k, 45 * k)])
        pygame.draw.ellipse(s, lighten(c, .7), (10 * k, 10 * k, 7 * k, 12 * k))

    @staticmethod
    def _paint_butterfly(s, k, c):
        for x, y, r in ((6, 6, 5), (16, 6, 5), (7, 13, 4), (15, 13, 4)):
            pygame.draw.circle(s, INK, (x * k, y * k), (r + 1) * k)
            pygame.draw.circle(s, c, (x * k, y * k), r * k)
        pygame.draw.line(s, INK, (11 * k, 3 * k), (11 * k, 16 * k), 2 * k)

    @staticmethod
    def _paint_kite(s, k):
        pts = [(28, 3), (52, 28), (28, 66), (4, 28)]
        mid = (28, 28)
        for i, c in enumerate(("red", "yellow", "green", "magenta")):
            tri = [pts[i], pts[(i + 1) % 4], mid]
            pygame.draw.polygon(s, COLORS[c], [(x * k, y * k) for x, y in tri])
        pygame.draw.polygon(s, INK, [(x * k, y * k) for x, y in pts], 2 * k)

    @staticmethod
    def _paint_pinwheel(s, k):
        c = 48 * k
        for i, name in enumerate(("red", "yellow", "cyan", "magenta", "green", "orange")):
            a = i * math.tau / 6
            pts = [(c, c)] + [(c + math.cos(a + d) * r * k, c + math.sin(a + d) * r * k)
                              for d, r in ((0, 42), (.5, 40), (.85, 24))]
            pygame.draw.polygon(s, COLORS[name], pts)
            pygame.draw.polygon(s, INK, pts, int(1.6 * k))
        pygame.draw.circle(s, INK, (c, c), 7 * k)
        pygame.draw.circle(s, WHITE, (c, c), 4 * k)

    def update(self, dt):
        self.t += dt
        for c in self.clouds:
            c[0] += c[2] * dt
            if c[0] > S.W + 20:
                c[0] = -170

    def draw(self, surf):
        t = self.t
        surf.blit(self.back, (0, 0))
        # sun with a happy face
        sun = (1150, 118)
        blit_center(surf, self.sun, sun, t * .25)
        pygame.draw.circle(surf, COLORS["orange"], sun, 53)
        pygame.draw.circle(surf, COLORS["yellow"], sun, 49)
        blink = t % 4 > 3.85
        for dx in (-16, 16):
            if blink:
                pygame.draw.line(surf, INK, (sun[0] + dx - 5, 112), (sun[0] + dx + 5, 112), 3)
            else:
                pygame.draw.circle(surf, INK, (sun[0] + dx, 112), 5)
            pygame.draw.circle(surf, COLORS["pink"], (sun[0] + dx * 1.8, 126), 6)
        pygame.draw.arc(surf, INK, (sun[0] - 17, 108, 34, 28), math.pi, math.tau, 3)

        for x, y, _, small in self.clouds:
            surf.blit(self.cloud_img[small], (x, y))
        for img, x, off in self.balloons:
            y = S.H - (t * 22 + off) % 900
            blit_center(surf, img, (x + math.sin(t + off) * 14, y), math.sin(t * 1.3 + off) * .1)

        kx, ky = 610 + math.sin(t * .6) * 40, 150 + math.sin(t * .9) * 22
        tail = [(kx + 10 + math.sin(t * 3 + i * .6) * (3 + i), ky + 34 + i * 8) for i in range(9)]
        pygame.draw.lines(surf, INK, False, tail, 2)
        for i in (2, 5, 8):
            pygame.draw.circle(surf, COLORS[("red", "cyan", "yellow")[i % 3]], tail[i], 4)
        blit_center(surf, self.kite, (kx, ky), .3 + math.sin(t) * .15)

        for i, (img, x) in enumerate(zip(self.swings, (338, 420))):
            blit_pivot(surf, img, (x, 464), (36, 2), math.sin(t * 2.1 + i * 1.7) * 26)

        # seesaw
        pygame.draw.polygon(surf, INK, [(564, 644), (612, 644), (588, 602)])
        pygame.draw.polygon(surf, COLORS["red"], [(570, 641), (606, 641), (588, 609)])
        blit_pivot(surf, self.saw, (588, 606), (95, 56), math.sin(t * 1.6) * 11)

        # pinwheel in the grass
        pygame.draw.line(surf, INK, (98, 700), (98, 612), 6)
        blit_center(surf, self.wheel, (98, 606), t * 1.8, scale=.75)

        for i, (name, img) in enumerate(self.wings.items()):
            x = (t * (24 + i * 7) + i * 420) % (S.W + 60) - 30
            y = 560 - i * 40 + math.sin(t * 2 + i) * 26
            flap = .35 + .65 * abs(math.sin(t * 11 + i))
            wing = pygame.transform.smoothscale(img, (max(3, int(22 * flap)), 18))
            surf.blit(wing, wing.get_rect(center=(x, y)))


# ==================================================================== particles
class Effects:
    """Flying bits, comic words and confetti."""

    def __init__(self):
        self.bits, self.words = [], []

    def burst(self, pos, color, n=10, speed=260, shape="chip", life=.7):
        for _ in range(n):
            a, v = random.uniform(0, math.tau), random.uniform(.25, 1) * speed
            self.bits.append([pos[0], pos[1], math.cos(a) * v, math.sin(a) * v - speed * .3,
                              life * random.uniform(.6, 1), life, color, random.uniform(3, 7), shape])

    def confetti(self):
        for _ in range(140):
            self.bits.append([random.uniform(0, S.W), random.uniform(-260, -10), random.uniform(-40, 40),
                              random.uniform(60, 200), 4, 4, random.choice(list(COLORS.values())),
                              random.uniform(5, 9), "paper"])

    def word(self, img, pos):
        self.words.append([img, pos[0], pos[1], .8])

    def update(self, dt):
        for b in self.bits:
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            b[3] += (60 if b[8] == "paper" else 700) * dt
            b[4] -= dt
        self.bits = [b for b in self.bits if b[4] > 0 and b[1] < S.H + 20]
        for w in self.words:
            w[2] -= 50 * dt
            w[3] -= dt
        self.words = [w for w in self.words if w[3] > 0]

    def draw(self, surf):
        for x, y, _, _, life, full, color, size, shape in self.bits:
            r = size * min(1, life / full * 1.6)
            if shape == "puff":
                pygame.draw.circle(surf, color, (x, y), r * 1.5)
            elif shape == "shard":
                a = life * 9 + size
                pts = [(x + math.cos(a + d) * r * 1.4, y + math.sin(a + d) * r * 1.4) for d in (0, 2, 3.6)]
                pygame.draw.polygon(surf, color, pts)
                pygame.draw.polygon(surf, INK, pts, 1)
            else:
                w = r * (abs(math.sin(life * 6 + size)) + .25) if shape == "paper" else r
                pygame.draw.rect(surf, color, (x - w / 2, y - r / 2, max(1, w), r))
        for img, x, y, life in self.words:
            blit_center(surf, img, (x, y), alpha=min(1, life * 3), scale=1 + max(0, life - .6) * 1.5)
