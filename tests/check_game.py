"""Physics checks: python tests/check_game.py

1. Every letter and digit must stand still by itself in all six materials.
2. A simple robot player must be able to clear the table with every ammo type.
The work is shared between processes, so it takes well under a minute or so.
"""
import math
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import settings as S            # noqa: E402
from game.glyphs import CHARS             # noqa: E402
from game.physics import World            # noqa: E402

DT = 1 / 60


def stands(job):
    ch, kind = job
    world = World()
    world.add_letter(ch, kind)
    start = [tuple(p.body.position) for p in world.pieces]
    welds = len(world.welds)
    for _ in range(int(4 / DT)):
        world.update(DT)
    if len(world.pieces) != len(start):
        return job, 999
    moved = max(math.dist(p.body.position, s) for p, s in zip(world.pieces, start))
    return job, moved if len(world.welds) == welds else 999


def aim(target):
    """Low-arc launch velocity from the slingshot to a point, at full power."""
    dx, dy = target[0] - S.SLING[0], S.SLING[1] - target[1]
    v2, g = S.MAX_SPEED ** 2, S.GRAVITY
    root = v2 * v2 - g * (g * dx * dx + 2 * dy * v2)
    angle = math.atan((v2 - math.sqrt(root)) / (g * dx))
    return S.MAX_SPEED * math.cos(angle), -S.MAX_SPEED * math.sin(angle)


def clear(job):
    ammo, kind, ch = job
    random.seed(str(job))
    world = World()
    world.add_letter(ch, kind)
    for shot in range(1, 61):
        on_table = [p for p in world.pieces if not p.dropped]
        target = random.choice(on_table).body.position
        world.add_ball(ammo, S.SLING, aim((target.x, target.y + random.uniform(-8, 8))))
        for _ in range(int(2.5 / DT)):
            world.update(DT)
        if world.left() == 0:
            return job, shot
    return job, None


if __name__ == "__main__":
    stand_jobs = [(c, k) for c in CHARS for k in S.OBJECTS]
    clear_jobs = [(a, k, c) for a in S.AMMO for k in S.OBJECTS for c in "AI8"]
    workers = max(1, min(6, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        standing = pool.map(stands, stand_jobs, chunksize=6)
        cleared = pool.map(clear, clear_jobs)
        fallen = [(job, round(m, 1)) for job, m in standing if m > 3]
        shots = dict(cleared)
    print(f"standing: {len(stand_jobs) - len(fallen)}/{len(stand_jobs)}", fallen or "")
    print("robot shots needed for A / I / 8:")
    print(" " * 10 + "".join(f"{k:>13}" for k in S.OBJECTS))
    for a in S.AMMO:
        print(f"{a:>10}" + "".join(
            f"{'/'.join(str(shots[a, k, c]) for c in 'AI8'):>13}" for k in S.OBJECTS))
    stuck = [job for job, n in shots.items() if n is None]
    print("could not clear:", stuck or "none")
    sys.exit(bool(fallen or stuck))
