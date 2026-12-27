"""All the numbers you are likely to want to tweak live in this file."""

TITLE = "Slingshot Smash"
W, H = 1280, 720          # logical screen size (the window scales it up or down)
FPS = 60

# ---------------------------------------------------------------- colours
COLORS = {
    "red": (235, 50, 60),
    "orange": (255, 140, 30),
    "golden": (222, 165, 20),
    "yellow": (255, 226, 50),
    "green": (55, 190, 80),
    "cyan": (40, 208, 232),
    "blue": (45, 110, 235),
    "purple": (140, 70, 215),
    "magenta": (232, 40, 170),
    "pink": (255, 135, 185),
    "white": (246, 247, 252),
    "black": (58, 58, 74),
}
INK = (38, 30, 62)        # dark outline used on every cartoon shape
WHITE = (255, 255, 255)
CREAM = (255, 250, 232)

# ---------------------------------------------------------------- world
GRAVITY = 900
SUBSTEPS = 240            # physics steps per second
GROUND_Y = 640
TABLE_X, TABLE_Y = 870, 470   # centre and top surface of the metal table
TABLE_W, TABLE_H = 400, 18

SLING = (190, 490)        # where the ball rests before you pull it
MAX_PULL = 130            # how far the band stretches (pixels)
MAX_SPEED = 1500          # launch speed at full stretch
RELOAD_TIME = 0.9         # seconds before the next ball is loaded
MAX_PIECES = 70           # limit in creator mode

# ---------------------------------------------------------------- objects
# w/h      size in pixels            mass      heavier = harder to push
# breaks   hit strength that shatters it (None = unbreakable)
# color    default colour            sound     which sound it makes
OBJECTS = {
    "wood": dict(name="Wooden Block", w=32, h=32, mass=1.0, friction=0.65,
                 bounce=0.10, breaks=None, color="orange", sound="wood"),
    "brick": dict(name="Brick", w=42, h=25, mass=1.4, friction=0.60,
                  bounce=0.05, breaks=None, color="red", sound="stone"),
    "glass": dict(name="Glass Jar", w=30, h=34, mass=0.7, friction=0.45,
                  bounce=0.10, breaks=420, color="cyan", sound="glass"),
    "plastic": dict(name="Plastic Jar", w=30, h=34, mass=0.4, friction=0.50,
                    bounce=0.30, breaks=None, color="pink", sound="plastic"),
    "tin": dict(name="Tin Can", w=28, h=34, mass=0.55, friction=0.45,
                bounce=0.20, breaks=None, color="green", sound="tin"),
    "metal": dict(name="Metal Block", w=32, h=32, mass=2.0, friction=0.42,
                  bounce=0.08, breaks=None, color="blue", sound="metal"),
}
SIZES = {"S": 1.0, "M": 1.4, "L": 1.8}

# ---------------------------------------------------------------- ammo
AMMO = {
    "wood": dict(name="Wooden Ball", radius=16, mass=2.0, bounce=0.35,
                 breaks=None, sound="wood", tip="Good all-rounder"),
    "metal": dict(name="Metal Ball", radius=15, mass=5.0, bounce=0.15,
                  breaks=None, sound="metal", tip="Heavy smasher"),
    "paper": dict(name="Paper Ball", radius=18, mass=1.3, bounce=0.20,
                  breaks=None, sound="paper", tip="Light - for experts!"),
    "glass": dict(name="Glass Ball", radius=16, mass=2.8, bounce=0.25,
                  breaks=900, sound="glass", tip="Hits hard, then shatters"),
}

# How strongly letter pieces stick to each other. 0 = not at all.
GLUE = 150
