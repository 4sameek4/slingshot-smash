"""The physical world: table, ground, stacked pieces and flying balls."""
import random

import pymunk

from . import settings as S
from .glyphs import GLYPHS, cells


class Fixed:
    """The table or the ground."""
    def __init__(self, name):
        self.name = name


class Piece:
    def __init__(self, kind, color, scale=1.0):
        self.kind, self.color, self.scale = kind, color, scale
        self.info = S.OBJECTS[kind]
        self.w, self.h = self.info["w"] * scale, self.info["h"] * scale
        self.dropped = False      # True once it has left the table
        self.fade = 1.0           # 1 = visible, 0 = gone
        mass = self.info["mass"] * scale * scale
        self.body = pymunk.Body(mass, pymunk.moment_for_box(mass, (self.w, self.h)))
        self.shape = pymunk.Poly.create_box(self.body, (self.w - 1, self.h - 1), radius=0.5)
        self.shape.friction = self.info["friction"]
        self.shape.elasticity = self.info["bounce"]
        self.shape.collision_type = 1
        self.shape.owner = self


class Ball:
    def __init__(self, ammo):
        self.ammo, self.info = ammo, S.AMMO[ammo]
        self.radius = self.info["radius"]
        self.age = self.rest = 0.0
        self.fade = 1.0
        mass = self.info["mass"]
        self.body = pymunk.Body(mass, pymunk.moment_for_circle(mass, 0, self.radius))
        self.shape = pymunk.Circle(self.body, self.radius)
        self.shape.friction = 0.6
        self.shape.elasticity = self.info["bounce"]
        self.shape.collision_type = 1
        self.shape.owner = self


class World:
    def __init__(self, fragile=True):
        self.fragile = fragile           # may glass shatter?
        self.space = pymunk.Space()
        self.space.gravity = (0, S.GRAVITY)
        self.space.iterations = 25
        self.space.sleep_time_threshold = 0.4
        self.space.collision_slop = 0.2
        self.pieces, self.balls, self.welds = [], [], []
        self.events = []                 # (what, position, strength, thing) for the screen
        self._unglue, self._shatter = set(), set()
        self._time = 0.0

        ground = pymunk.Poly(self.space.static_body, [
            (-4000, S.GROUND_Y), (5000, S.GROUND_Y), (5000, S.GROUND_Y + 300), (-4000, S.GROUND_Y + 300)])
        x, y, w = S.TABLE_X, S.TABLE_Y, S.TABLE_W / 2
        table = pymunk.Poly(self.space.static_body, [
            (x - w, y), (x + w, y), (x + w, y + S.TABLE_H), (x - w, y + S.TABLE_H)])
        for shape, name in ((ground, "ground"), (table, "table")):
            shape.friction, shape.elasticity = 0.8, 0.3
            shape.collision_type = 1
            shape.owner = Fixed(name)
            self.space.add(shape)
        self.space.on_collision(1, 1, post_solve=self._hit)

    # ------------------------------------------------------------ adding things
    def add_piece(self, kind, color, x, y, angle=0.0, scale=1.0):
        piece = Piece(kind, color, scale)
        piece.body.position = x, y
        piece.body.angle = angle
        self.space.add(piece.body, piece.shape)
        self.pieces.append(piece)
        return piece

    def add_letter(self, ch, kind, colors=None):
        """Build a letter or digit on the table out of one kind of object."""
        info = S.OBJECTS[kind]
        w, h = info["w"], info["h"]
        rows, cols = len(GLYPHS[ch]), len(GLYPHS[ch][0])
        colors = colors or letter_colors()
        grid = {}
        for c, r in cells(ch):
            x = S.TABLE_X + (c - (cols - 1) / 2) * w
            y = S.TABLE_Y - (rows - r - 0.5) * h
            grid[c, r] = self.add_piece(kind, colors[r % len(colors)], x, y)
        for (c, r), a in grid.items():
            for dc, dr in ((1, 0), (0, 1), (1, 1), (-1, 1)):
                b = grid.get((c + dc, r + dr))
                if not b:
                    continue
                # A diagonal link is only needed where nothing else joins the two.
                if dc and dr and ((c + dc, r) in grid or (c, r + dr) in grid):
                    continue
                self._weld(a, b)
        self.hold_still()

    def hold_still(self):
        """Put everything to sleep, so nothing moves until something hits it."""
        for piece in self.pieces:
            if piece is self.pieces[0]:
                piece.body.sleep()
            else:
                piece.body.sleep_with_group(self.pieces[0].body)

    def _weld(self, a, b):
        middle = (a.body.position + b.body.position) / 2
        pivot = pymunk.PivotJoint(a.body, b.body, tuple(middle))
        gear = pymunk.GearJoint(a.body, b.body, 0, 1)
        pivot.collide_bodies = gear.collide_bodies = False
        self.space.add(pivot, gear)
        limit = S.GLUE * min(a.body.mass, b.body.mass)
        self.welds.append((a, b, pivot, gear, limit))

    def add_ball(self, ammo, pos, velocity):
        ball = Ball(ammo)
        ball.body.position = pos
        ball.body.velocity = velocity
        ball.body.angular_velocity = random.uniform(-6, 6)
        self.space.add(ball.body, ball.shape)
        self.balls.append(ball)
        return ball

    # ------------------------------------------------------------ removing things
    def remove(self, thing):
        if isinstance(thing, Piece):
            if thing not in self.pieces:
                return
            self._break_welds(lambda w: thing in w[:2])
            self.pieces.remove(thing)
        else:
            if thing not in self.balls:
                return
            self.balls.remove(thing)
        self.space.remove(thing.shape, thing.body)

    def _break_welds(self, test):
        keep = []
        for weld in self.welds:
            if test(weld):
                self.space.remove(weld[2], weld[3])
                weld[0].body.activate()
                weld[1].body.activate()
            else:
                keep.append(weld)
        self.welds = keep

    # ------------------------------------------------------------ simulation
    def _hit(self, arbiter, space, data):
        strength = arbiter.total_impulse.length
        if strength < 50:
            return
        a, b = (shape.owner for shape in arbiter.shapes)
        for thing, other in ((a, b), (b, a)):
            if isinstance(thing, Fixed):
                continue
            if isinstance(thing, Piece) and isinstance(other, Ball):
                self._unglue.add(thing)
            limit = thing.info["breaks"]
            if limit and self.fragile and strength > limit:
                self._shatter.add(thing)
        if arbiter.is_first_contact:
            points = arbiter.contact_point_set.points
            pos = tuple(points[0].point_a) if points else (0, 0)
            loud = a if not isinstance(a, Fixed) else b
            for thing in (a, b):      # a piece's own sound is nicer than the ball's
                if isinstance(thing, Piece):
                    loud = thing
            self.events.append(("hit", pos, strength, loud))

    def update(self, dt):
        self._time += min(dt, 1 / 20)
        step = 1 / S.SUBSTEPS
        while self._time >= step:
            self._time -= step
            self.space.step(step)
            if self._unglue:
                struck, self._unglue = self._unglue, set()
                self._break_welds(lambda w: w[0] in struck or w[1] in struck)
            if self.welds:
                self._break_welds(lambda w: w[2].impulse > w[4])
            if self._shatter:
                broken, self._shatter = self._shatter, set()
                for thing in broken:
                    self.events.append(("shatter", tuple(thing.body.position), 0, thing))
                    self.remove(thing)
        self._tidy(dt)

    def _tidy(self, dt):
        for p in self.pieces[:]:
            x, y = p.body.position
            gone = x < -80 or x > S.W + 80
            if not p.dropped and (gone or y > S.TABLE_Y + 25):
                p.dropped = True
                self._break_welds(lambda w: p in w[:2])
            if p.dropped:
                p.fade -= dt / 2.2
                if gone or p.fade <= 0:
                    self.events.append(("gone", (x, y), 0, p))
                    self.remove(p)
        for b in self.balls[:]:
            b.age += dt
            x, y = b.body.position
            b.rest = b.rest + dt if b.body.velocity.length < 40 else 0
            if b.age > 5 or b.rest > 0.5 or y > S.GROUND_Y - b.radius - 6 and b.age > 1.2:
                b.fade -= dt / 0.5
            if b.fade <= 0 or x < -80 or x > S.W + 80:
                self.remove(b)

    # ------------------------------------------------------------ questions
    def left(self):
        """How many pieces are still on the table?"""
        return sum(not p.dropped for p in self.pieces)

    def is_calm(self):
        return all(p.body.velocity.length < 6 for p in self.pieces if not p.dropped)

    def piece_at(self, pos):
        for p in self.pieces:
            if not p.dropped and p.shape.point_query(pos).distance <= 0:
                return p
        return None

    def landing_spot(self, kind, scale, angle, x, y):
        """Where would a new piece come to rest if released at (x, y)?

        Returns (x, y) or None when it would miss the table.
        """
        if abs(x - S.TABLE_X) > S.TABLE_W / 2 - 4:
            return None
        ghost = Piece(kind, "red", scale)
        ghost.body.angle = angle
        half = (ghost.w if round(angle / 1.5708) % 2 else ghost.h) / 2

        def blocked(at):
            if at + half > S.TABLE_Y:
                return True
            ghost.body.position = x, at
            return any(isinstance(hit.shape.owner, Piece) and not hit.shape.owner.dropped
                       and any(pt.distance < -0.4 for pt in hit.contact_point_set.points)
                       for hit in self.space.shape_query(ghost.shape))

        y = min(y, S.TABLE_Y - half)
        while blocked(y):                 # inside something: move up
            y -= 6
            if y < 60:
                return None
        for jump in (8, 1):               # then come down until we touch
            while not blocked(y + jump):
                y += jump
        return (x, y) if y - half > 90 else None


def letter_colors():
    """Pick a paint job: one colour, stripes, or a rainbow (one entry per row)."""
    style = random.choice(("solid", "stripes", "rainbow"))
    names = [c for c in S.COLORS if c != "white"]
    if style == "solid":
        return [random.choice(names)]
    if style == "stripes":
        return random.sample(names, 2)
    return ["red", "orange", "yellow", "green", "cyan", "blue", "purple"]
