"""Plays through every screen without a window: python tests/check_screens.py [picture folder]"""
import math
import os
import sys
import tempfile
import time

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame                                              # noqa: E402
from game import art, menus, settings as S                 # noqa: E402
from game.app import App                                   # noqa: E402
from game.shooter import Shooter                           # noqa: E402
from game.storage import Store                             # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else None
save = os.path.join(tempfile.mkdtemp(), "save.json")
app = App(save, flags=0)
mouse = [0, 0]
pygame.mouse.get_pos = lambda: tuple(mouse)


def run(seconds):
    for _ in range(int(seconds * 60)):
        app.frame(1 / 60)


def shot(name):
    app.frame(1 / 60)
    if OUT:
        pygame.image.save(app.screen, os.path.join(OUT, name + ".png"))


def send(kind, **data):
    app.handle(pygame.event.Event(kind, **data))


def down(x, y, button=1):
    mouse[:] = x, y
    send(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=button)


def up(x, y):
    mouse[:] = x, y
    send(pygame.MOUSEBUTTONUP, pos=(x, y), button=1)


def click(x, y):
    down(x, y)
    up(x, y)
    app.frame(1 / 60)


def press(caption, buttons=None):
    b = next(b for b in (buttons or app.scene.buttons) if b.caption == caption)
    assert b.enabled(), caption
    click(*b.rect.center)


def key(k, char="", mod=0):
    send(pygame.KEYDOWN, key=k, unicode=char, mod=mod)


run(.5)
shot("1_menu")
press("How to play")
shot("2_help")
press("Back")

# ---- creator
press("CREATE")
shot("3_pick")
press("Wooden Block")
maker = app.scene
for x in (820, 853, 886, 919):
    click(x, 300)
    run(.3)
maker.set_size("L"), maker.choose("brick")
click(850, 200)
run(.3)
maker.set_size("S")
for i, kind in enumerate(S.OBJECTS):
    maker.choose(kind)
    click(740 + i * 48 if i < 2 else 900 + i * 28, 250)
    run(.3)
maker.choose("glass"), maker.set_color("purple")
mouse[:] = 850, 200
run(1)
shot("4_creator")
count = maker.world.left()
assert count == 11, count
top = max(maker.world.pieces, key=lambda p: p.body.position.x).body.position     # drag it
down(*top), up(720, 200)
run(.8)
assert maker.world.left() == 11
down(*maker.world.pieces[-1].body.position), up(300, 300)    # bad spot: goes back
run(.3)

down(*maker.world.pieces[-1].body.position), up(500, 300)   # refused, restored
run(.3)
assert maker.world.left() == 11, maker.world.left()
down(*maker.world.pieces[-1].body.position, button=3)       # delete, then undo
assert maker.world.left() == 10
key(pygame.K_z, mod=pygame.KMOD_CTRL)
run(1)
assert maker.world.left() == 11
press("Save")
for ch in "My tomb":                                        # 'm' must type, not mute
    key(ord(ch.lower()), ch)
shot("5_save")
assert not app.store.muted
press("Save", maker.dialog_buttons)
assert len(Store(save).builds["My tomb"]) == 11
press("My Saves")
press("Delete", maker.dialog_buttons)
assert "My tomb" in app.store.builds                        # first click only asks
shot("6_load")
press("Close", maker.dialog_buttons)
press("Clear"), press("Clear", maker.dialog_buttons)
assert maker.world.left() == 0
press("Undo")
run(.5)
press("Play It!")
assert isinstance(app.scene, Shooter) and app.scene.world.left() == 11
run(1)
press("Back")
assert app.scene is maker and maker.world.left() == 11
press("Back")

# ---- shooter
press("SHOOT")
shot("7_setup_builds")
press("PLAY!")
assert "pieces" in app.scene.target
press("Back"), press("Pick a letter"), press("R"), press("Glass Jar"), press("Metal Ball")
shot("8_setup_letter")
press("PLAY!")
game = app.scene
assert game.target["char"] == "R" and game.target["obj"] == "glass"
shot("9_ready")


def pull(px, py):
    while game.reload > 0:
        app.frame(1 / 60)
    x, y = S.SLING
    down(x, y)
    mouse[:] = px, py
    send(pygame.MOUSEMOTION, pos=(px, py), rel=(0, 0), buttons=(1, 0, 0))


down(*S.SLING), up(S.SLING[0] + 3, S.SLING[1])              # tiny pull = no attempt
assert game.attempts == 0


def aim_at(tx, ty):
    """Where to pull the pouch so a full-power shot passes through (tx, ty)."""
    px, py = S.SLING
    for _ in range(8):
        dx, dy, v2, g = tx - px, py - ty, S.MAX_SPEED ** 2, S.GRAVITY
        angle = math.atan((v2 - math.sqrt(v2 * v2 - g * (g * dx * dx + 2 * dy * v2))) / (g * dx))
        px, py = S.SLING[0] - math.cos(angle) * S.MAX_PULL, S.SLING[1] + math.sin(angle) * S.MAX_PULL
    return px, py


for n in range(25):
    goal = min((p for p in game.world.pieces if not p.dropped), key=lambda p: p.body.position.x)
    spot = aim_at(*goal.body.position)
    pull(*spot)
    if n == 0:
        shot("10_aim")
    up(*spot)
    assert game.attempts == n + 1
    run(.62)
    if n == 0:
        shot("11_impact")
    run(2)
    if game.won:
        break
assert game.won, "robot could not win"
run(.6)
shot("12_win")
assert Store(save).best["char:R:glass"] == game.attempts
press("Next!")
assert app.scene is not game and app.scene.attempts == 0
seen = set()
app.bag = []
for _ in range(36):
    seen.add(app.next_char())
assert len(seen) == 36

# ---- a damaged save file must not stop the game
with open(save, "w") as f:
    f.write("{broken")
assert Store(save).builds == {} and os.path.exists(save + ".damaged")

# ---- contact sheets of all objects and letters
if OUT:
    sheet = app.screen
    sheet.fill((225, 238, 250))
    for r, kind in enumerate(S.OBJECTS):
        for c, color in enumerate(S.COLORS):
            art.blit_center(sheet, art.piece(kind, color, 1.8), (60 + c * 84, 60 + r * 84))
    for i, a in enumerate(S.AMMO):
        art.blit_center(sheet, art.ball(a, 2.4), (100 + i * 120, 620))
    pygame.image.save(sheet, os.path.join(OUT, "13_objects.png"))
    sheet.fill((225, 238, 250))
    from game.glyphs import CHARS, cells
    for i, ch in enumerate(CHARS):
        kind = list(S.OBJECTS)[i % 6]
        info = S.OBJECTS[kind]
        for c, r in cells(ch):
            img = pygame.transform.smoothscale_by(art.piece(kind, info["color"]), .5)
            sheet.blit(img, (20 + i % 12 * 105 + c * info["w"] / 2, 30 + i // 12 * 170 + r * info["h"] / 2))
    pygame.image.save(sheet, os.path.join(OUT, "14_letters.png"))

# ---- speed
app.go(Shooter(app, dict(name="8", key=None, char="8", obj="metal", colors=["red"]), menus.Setup(app)))
app.scene.world.add_ball("metal", S.SLING, (1450, -190))
start = time.perf_counter()
run(3)
print(f"average frame: {(time.perf_counter() - start) / 180 * 1000:.1f} ms (must stay below 16)")
print("all screens OK")
