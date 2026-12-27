"""Saved structures and best scores, kept in %APPDATA%\\SlingshotSmash\\save.json"""
import json
import math
import os

from . import settings as S


def _default_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "SlingshotSmash", "save.json")


def _good_piece(p):
    numbers = [p["x"], p["y"], p["angle"], p["scale"]]
    return (p["kind"] in S.OBJECTS and p["color"] in S.COLORS
            and all(math.isfinite(n) for n in numbers) and 0.5 <= p["scale"] <= 3)


class Store:
    def __init__(self, path=None):
        self.path = path or _default_path()
        self.builds = {}          # name -> list of pieces (positions relative to the table)
        self.best = {}            # target -> fewest attempts
        self.muted = False
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            builds = {str(name): [p for p in pieces if _good_piece(p)]
                      for name, pieces in data["builds"].items()}
            self.best = {str(k): int(v) for k, v in data["best"].items()}
            self.builds = {name: pieces for name, pieces in builds.items() if pieces}
            self.muted = bool(data["muted"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            try:                  # damaged file: keep a copy, start fresh
                os.replace(self.path, self.path + ".damaged")
            except OSError:
                pass

    def save(self):
        """Returns False if the disk refused."""
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".tmp", "w", encoding="utf-8") as f:
                json.dump({"builds": self.builds, "best": self.best, "muted": self.muted}, f, indent=1)
            os.replace(self.path + ".tmp", self.path)
            return True
        except OSError:
            return False

    def add_build(self, name, pieces):
        self.builds[name] = pieces
        self.best.pop("build:" + name, None)      # a changed structure needs a new record
        return self.save()

    def delete_build(self, name):
        self.builds.pop(name, None)
        self.best.pop("build:" + name, None)
        return self.save()

    def record(self, target, attempts):
        """Remember the score. Returns True if it is a new best."""
        if attempts < self.best.get(target, 10 ** 9):
            self.best[target] = attempts
            self.save()
            return True
        return False
