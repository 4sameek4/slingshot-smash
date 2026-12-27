"""Text, buttons and panels in one cartoon style."""
from functools import lru_cache

import pygame

from .art import darken, lighten
from .settings import COLORS, CREAM, INK, WHITE


@lru_cache(maxsize=None)
def font(size):
    path = pygame.font.match_font("comicsansms", bold=True)
    return pygame.font.Font(path, size) if path else pygame.font.Font(None, int(size * 1.35))


@lru_cache(maxsize=600)
def label(text, size, color=INK, outline=None, width=3):
    face = font(size)
    core = face.render(text, True, color)
    if not outline:
        return core
    edge = face.render(text, True, outline)
    out = pygame.Surface((core.get_width() + 2 * width, core.get_height() + 2 * width), pygame.SRCALPHA)
    for dx in range(-width, width + 1):
        for dy in range(-width, width + 1):
            if dx * dx + dy * dy <= width * width + 1:
                out.blit(edge, (dx + width, dy + width))
    out.blit(core, (width, width))
    return out


def text(surf, string, size, color=INK, outline=None, width=3, **where):
    """where = any pygame rect anchor, e.g. center=(x, y) or topleft=(x, y)."""
    img = label(string, size, color, outline, width)
    return surf.blit(img, img.get_rect(**where))


def panel(surf, rect, color=CREAM, radius=18, alpha=255, border=4):
    rect = pygame.Rect(rect)
    box = pygame.Surface((rect.w, rect.h + 6), pygame.SRCALPHA)
    pygame.draw.rect(box, (*INK, 70), (0, 6, rect.w, rect.h), border_radius=radius)
    pygame.draw.rect(box, (*color, alpha), (0, 0, rect.w, rect.h), border_radius=radius)
    pygame.draw.rect(box, INK, (0, 0, rect.w, rect.h), border, border_radius=radius)
    surf.blit(box, rect)


class Button:
    def __init__(self, rect, caption, action, color="green", size=22, icon=None, sub=None,
                 selected=None, enabled=None):
        self.rect, self.caption, self.action = pygame.Rect(rect), caption, action
        self.color, self.size, self.icon, self.sub = color, size, icon, sub
        self.selected = selected or (lambda: False)
        self.enabled = enabled or (lambda: True)

    def draw(self, surf):
        on = self.enabled()
        hover = on and self.rect.collidepoint(pygame.mouse.get_pos())
        base = COLORS.get(self.color, self.color) if on else (186, 188, 200)
        r = self.rect.move(0, -2 if hover else 0)
        radius = min(16, r.h // 3)
        pygame.draw.rect(surf, INK, self.rect.move(0, 5), border_radius=radius)
        pygame.draw.rect(surf, lighten(base, .18) if hover else base, r, border_radius=radius)
        pygame.draw.rect(surf, darken(base, .18), (r.x, r.bottom - 8, r.w, 8),
                         border_bottom_left_radius=radius, border_bottom_right_radius=radius)
        picked = self.selected()
        if picked:
            pygame.draw.rect(surf, COLORS["yellow"], r.inflate(8, 8), 6, border_radius=radius + 4)
        pygame.draw.rect(surf, INK, r, 3, border_radius=radius)
        dark_text = sum(base) > 480 or not on
        ink, edge = (INK, None) if dark_text else (WHITE, INK)
        y = r.centery - (2 if not self.sub else 0)
        if self.icon:
            bottom = 28 + (17 if self.sub else 0) if self.caption else 0
            surf.blit(self.icon, self.icon.get_rect(center=(r.centerx, r.y + (r.h - bottom) // 2)))
            y = r.bottom - bottom + 6
        if self.caption:
            text(surf, self.caption, self.size, ink, edge, 2, center=(r.centerx, y))
        if self.sub:
            text(surf, self.sub, 13, ink, center=(r.centerx, r.bottom - 18))

    def click(self, pos):
        if self.rect.collidepoint(pos) and self.enabled():
            self.action()
            return True
        return False
