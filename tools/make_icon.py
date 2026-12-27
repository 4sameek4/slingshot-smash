"""Draws icon.ico (used for the exe). Run from the project folder: python tools/make_icon.py"""
import io
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import pygame                                            # noqa: E402
from game import art                                     # noqa: E402
from game.settings import COLORS, INK                    # noqa: E402

images = []
for size in (256, 64, 48, 32, 16):
    def paint(s, k):
        u = size * k / 256
        pygame.draw.rect(s, INK, (0, 0, 256 * u, 256 * u), border_radius=int(56 * u))
        pygame.draw.rect(s, COLORS["cyan"], (12 * u, 12 * u, 232 * u, 232 * u), border_radius=int(46 * u))
        for color, w in ((INK, 50), ((190, 110, 54), 32)):
            for a, b in (((128, 216), (128, 146)), ((128, 146), (70, 66)), ((128, 146), (186, 66))):
                pygame.draw.line(s, color, (a[0] * u, a[1] * u), (b[0] * u, b[1] * u), int(w * u))
                for p in (a, b):
                    pygame.draw.circle(s, color, (p[0] * u, p[1] * u), w * u / 2)
        pygame.draw.line(s, COLORS["magenta"], (70 * u, 66 * u), (186 * u, 66 * u), int(14 * u))
        pygame.draw.circle(s, INK, (128 * u, 72 * u), 40 * u)
        pygame.draw.circle(s, COLORS["red"], (128 * u, 72 * u), 31 * u)
    data = io.BytesIO()
    pygame.image.save(art.sprite(size, size, paint), data, "icon.png")
    images.append((size, data.getvalue()))

offset = 6 + 16 * len(images)
with open(os.path.join(ROOT, "icon.ico"), "wb") as f:
    f.write(struct.pack("<HHH", 0, 1, len(images)))
    for size, png in images:
        f.write(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(png), offset))
        offset += len(png)
    for _, png in images:
        f.write(png)
