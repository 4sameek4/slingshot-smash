"""Sound effects, made from maths when the game starts (no audio files needed)."""
import math
import random
from array import array

import pygame

RATE = 22050


def _make(notes, length, fade, noise=0.0, volume=0.5, slide=0.0):
    """notes = [(frequency, loudness, start time)]; slide bends the pitch."""
    rng = random.Random(1)
    out, last = array("h"), 0.0
    total = sum(loud for _, loud, start in notes if start == 0) + noise or 1
    for i in range(int(RATE * length)):
        t, v = i / RATE, 0.0
        for freq, loud, start in notes:
            if t >= start:
                u = t - start
                v += loud * math.sin(math.tau * freq * (u + slide * u * u)) * math.exp(-u * fade)
        if noise:
            last += (rng.uniform(-1, 1) - last) * 0.5
            v += noise * last * math.exp(-t * fade * 1.4)
        ease = min(1, i / 40, (length - t) * 60)      # avoids clicks
        out.append(int(max(-1, min(1, v / total)) * ease * volume * 32000))
    return pygame.mixer.Sound(buffer=out.tobytes())


class Sounds:
    def __init__(self, muted=False):
        self.muted, self.bank = muted, {}
        try:
            pygame.mixer.quit()
            pygame.mixer.init(RATE, -16, 1, 512)
            pygame.mixer.set_num_channels(20)
        except pygame.error:
            return                                    # no sound card: play silently
        self.bank = {
            "wood": _make([(210, 1, 0), (420, .5, 0)], .16, 34, .6),
            "stone": _make([(120, 1, 0), (95, .6, 0)], .18, 30, 1.2),
            "glass": _make([(2100, .7, 0), (3170, .5, 0)], .28, 18, 0, .28),
            "plastic": _make([(330, 1, 0), (520, .4, 0)], .13, 38, .2),
            "tin": _make([(780, .8, 0), (1240, .6, 0), (1930, .3, 0)], .3, 17, .2, .35),
            "metal": _make([(430, .8, 0), (1130, .5, 0), (1790, .4, 0)], .5, 9, .1, .38),
            "paper": _make([(150, .3, 0)], .12, 34, 1, .45),
            "shatter": _make([(2600, .4, 0), (3400, .4, .05), (4100, .4, .1), (2900, .3, .16)], .5, 13, 1, .5),
            "shoot": _make([(170, 1, 0), (340, .3, 0)], .3, 12, .15, .5, 1.4),
            "click": _make([(620, 1, 0)], .07, 45, 0, .35),
            "place": _make([(300, 1, 0), (600, .4, 0)], .1, 38, .2, .45),
            "nope": _make([(160, 1, 0), (150, .7, 0)], .2, 12, 0, .4),
            "pop": _make([(500, 1, 0)], .1, 28, 0, .3, 5),
            "win": _make([(523, 1, 0), (659, 1, .12), (784, 1, .24), (1047, 1.2, .38)], 1.2, 4, 0, .33),
        }

    def play(self, name, volume=1.0):
        if not self.muted and name in self.bank:
            channel = self.bank[name].play()
            if channel:
                channel.set_volume(max(0.05, min(1, volume)))
