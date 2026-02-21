#!/usr/bin/env python3
"""
Find My Path - Pygame (UI Deluxe)
Single-file, multi-level path-following game with polished UI + vector icons.
Run:
  pip install pygame
  python path_game.py
Controls:
  Arrow Keys / WASD  - move
  R                  - restart level
  ESC                - back/menu or quit
"""

from __future__ import annotations
import math
import time
import traceback
from dataclasses import dataclass
from typing import List, Tuple, Optional

import pygame

Vec2 = pygame.math.Vector2

# ---------- Config ----------
TITLE = "Find My Path"
FPS = 60

WINDOW_W, WINDOW_H = 1000, 640
PANEL_W = 300

GRID_MARGIN = 22
BG = (10, 11, 16)
GRID_BG = (14, 16, 24)
PANEL_BG = (16, 18, 28)

TEXT = (235, 238, 246)
MUTED = (160, 170, 190)
ACCENT = (120, 210, 255)
ACCENT2 = (255, 195, 120)
OK = (120, 240, 160)
DANGER = (255, 95, 120)

# ---------- Levels ----------
LEVELS: List[List[str]] = [
    [
        "###############",
        "#S....#.......#",
        "#####.#.#####.#",
        "#.....#.....#.#",
        "#.#########.#.#",
        "#.......#...#.#",
        "#.#####...###.#",
        "#.#...#.#.....#",
        "#.#.#.#.#####.#",
        "#...#...#...E.#",
        "###############",
    ],
    [
        "###################",
        "#S....#...........#",
        "#####.#.#########.#",
        "#.....#.....#.....#",
        "#.#########.#.#####",
        "#.......#...#.....#",
        "#.#####.#.#######.#",
        "#.#...#.#.......#.#",
        "#.#.#.#.##.##.#.#.#",
        "#...#...#...#.#...#",
        "###.#####.#.#.#####",
        "#.....#...#.#.....#",
        "#.###.#.###.#####.#",
        "#...#.......#...E.#",
        "###################",
    ],
    [
        "#####################",
        "#S....#.....#.......#",
        "#####.#.###.#.#####.#",
        "#.....#.#...#.....#.#",
        "#.#####.#.#######.#.#",
        "#.....#.#.....#...#.#",
        "###.#.#.#####.#.###.#",
        "#...#.#.....#.#.....#",
        "#.###.#####.#.#####.#",
        "#.#...#.....#.....#.#",
        "#.#.###.#########.#.#",
        "#.#.....#.......#.#.#",
        "#.#######.#####.#.#.#",
        "#.......#.....#...E.#",
        "#####################",
    ],
]


# ---------- Helpers ----------
def clamp(x: float, a: float, b: float) -> float:
    return max(a, min(b, x))


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3


def ease_in_out_sine(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return -(math.cos(math.pi * t) - 1) / 2


def draw_round_rect(surf: pygame.Surface, rect: pygame.Rect, color, radius: int, border: int = 0,
                    border_color=None):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border > 0 and border_color is not None:
        pygame.draw.rect(surf, border_color, rect, width=border, border_radius=radius)


def shadow_blit(target: pygame.Surface, rect: pygame.Rect, radius: int = 18, alpha: int = 90,
                offset: Tuple[int, int] = (0, 8)):
    # soft shadow using a translucent rounded rect
    s = pygame.Surface((rect.w + 40, rect.h + 40), pygame.SRCALPHA)
    r = pygame.Rect(20, 20, rect.w, rect.h)
    pygame.draw.rect(s, (0, 0, 0, alpha), r, border_radius=radius)
    target.blit(s, (rect.x - 20 + offset[0], rect.y - 20 + offset[1]))


def draw_vertical_gradient(surface: pygame.Surface, rect: pygame.Rect, top_color, bottom_color):
    # fast gradient via horizontal lines (good enough for UI)
    x, y, w, h = rect
    for i in range(h):
        t = i / max(1, h - 1)
        c = (
            int(top_color[0] + (bottom_color[0] - top_color[0]) * t),
            int(top_color[1] + (bottom_color[1] - top_color[1]) * t),
            int(top_color[2] + (bottom_color[2] - top_color[2]) * t),
        )
        pygame.draw.line(surface, c, (x, y + i), (x + w - 1, y + i))


# ---------- Vector Icons ----------
class Icon:
    @staticmethod
    def play(surf: pygame.Surface, center: Tuple[int, int], size: int, color):
        cx, cy = center
        pts = [(cx - size // 3, cy - size // 2), (cx - size // 3, cy + size // 2),
               (cx + size // 2, cy)]
        pygame.draw.polygon(surf, color, pts)

    @staticmethod
    def restart(surf: pygame.Surface, center: Tuple[int, int], size: int, color):
        cx, cy = center
        r = size // 2
        pygame.draw.circle(surf, color, (cx, cy), r, 3)
        # arrow head
        ang = -math.pi / 3
        tip = (cx + int(math.cos(ang) * r), cy + int(math.sin(ang) * r))
        left = (tip[0] - 8, tip[1] - 2)
        right = (tip[0] - 2, tip[1] - 8)
        pygame.draw.polygon(surf, color, [tip, left, right])

    @staticmethod
    def home(surf: pygame.Surface, center: Tuple[int, int], size: int, color):
        cx, cy = center
        w = size
        h = size
        roof = [(cx, cy - h // 2), (cx - w // 2, cy), (cx + w // 2, cy)]
        pygame.draw.polygon(surf, color, roof)
        body = pygame.Rect(cx - w // 3, cy, (2 * w) // 3, h // 2)
        pygame.draw.rect(surf, color, body, border_radius=4)

    @staticmethod
    def next(surf: pygame.Surface, center: Tuple[int, int], size: int, color):
        cx, cy = center
        pts = [(cx - size // 4, cy - size // 2), (cx - size // 4, cy + size // 2),
               (cx + size // 2, cy)]
        pygame.draw.polygon(surf, color, pts)

    @staticmethod
    def close(surf: pygame.Surface, center: Tuple[int, int], size: int, color):
        cx, cy = center
        d = size // 2
        pygame.draw.line(surf, color, (cx - d, cy - d), (cx + d, cy + d), 4)
        pygame.draw.line(surf, color, (cx - d, cy + d), (cx + d, cy - d), 4)


# ---------- UI Components ----------
@dataclass
class FancyButton:
    rect: pygame.Rect
    label: str
    icon: str  # "play", "restart", "home", "next", "close"
    hotkey: Optional[str] = None
    enabled: bool = True

    def draw(self, surf: pygame.Surface, font: pygame.font.Font, small: pygame.font.Font,
             mouse_pos: Tuple[int, int], pulse: float = 0.0):
        r = self.rect
        hover = self.enabled and r.collidepoint(mouse_pos)

        base_top = (34, 40, 60)
        base_bottom = (26, 30, 46)
        if hover:
            base_top = (44, 54, 82)
            base_bottom = (32, 38, 60)
        if not self.enabled:
            base_top = (26, 28, 38)
            base_bottom = (20, 22, 30)

        # shadow + card
        shadow_blit(surf, r, radius=18, alpha=90 if self.enabled else 55, offset=(0, 8))
        card = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        draw_vertical_gradient(card, pygame.Rect(0, 0, r.w, r.h), base_top, base_bottom)
        draw_round_rect(card, pygame.Rect(0, 0, r.w, r.h), (0, 0, 0, 0), radius=18, border=2,
                        border_color=(80, 92, 130))
        surf.blit(card, r.topleft)

        # icon bubble
        bubble = pygame.Rect(r.x + 14, r.y + 12, r.h - 24, r.h - 24)
        bub = pygame.Surface((bubble.w, bubble.h), pygame.SRCALPHA)
        pygame.draw.ellipse(bub, (*ACCENT, 38 if hover else 26), (0, 0, bubble.w, bubble.h))
        pygame.draw.ellipse(bub, (90, 115, 160, 140 if hover else 110), (0, 0, bubble.w, bubble.h),
                            2)
        surf.blit(bub, bubble.topleft)

        # icon draw
        icon_center = bubble.center
        icon_color = TEXT if self.enabled else (130, 135, 150)
        size = int(bubble.w * (0.58 + 0.06 * pulse))
        if self.icon == "play":
            Icon.play(surf, icon_center, size, icon_color)
        elif self.icon == "restart":
            Icon.restart(surf, icon_center, size, icon_color)
        elif self.icon == "home":
            Icon.home(surf, icon_center, size, icon_color)
        elif self.icon == "next":
            Icon.next(surf, icon_center, size, icon_color)
        elif self.icon == "close":
            Icon.close(surf, icon_center, size, icon_color)

        # text
        label_color = TEXT if self.enabled else (130, 135, 150)
        label = font.render(self.label, True, label_color)
        surf.blit(label, (bubble.right + 12, r.y + 14))

        if self.hotkey:
            hk = small.render(f"[{self.hotkey}]", True, MUTED)
            surf.blit(hk, (bubble.right + 12, r.y + 38))

        # subtle highlight line
        # if self.enabled:
        #     pygame.draw.line(surf, (255, 255, 255, 50), (r.x + 18, r.y + 12), (r.right - 18, r.y + 12), 1)

    def hit(self, pos: Tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(pos)


# ---------- Particles ----------
@dataclass
class Spark:
    pos: Vec2
    vel: Vec2
    life: float
    age: float = 0.0

    def update(self, dt: float) -> bool:
        self.age += dt
        self.pos += self.vel * dt
        self.vel *= (0.94 ** (dt * 60))
        return self.age < self.life

    def draw(self, surf: pygame.Surface) -> None:
        t = 1.0 - (self.age / self.life)
        alpha = int(255 * clamp(t, 0.0, 1.0))
        radius = int(2 + 6 * t)
        if radius <= 0:
            return
        s = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*ACCENT, alpha), (radius + 1, radius + 1), radius)
        surf.blit(s, (self.pos.x - radius - 1, self.pos.y - radius - 1))


# ---------- Core Game ----------
class FindMyPathGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        self.clock = pygame.time.Clock()

        # Fonts
        try:
            self.font_title = pygame.font.SysFont("Segoe UI", 30, bold=True)
            self.font = pygame.font.SysFont("Segoe UI", 20, bold=True)
            self.font_small = pygame.font.SysFont("Segoe UI", 15)
            self.font_tiny = pygame.font.SysFont("Segoe UI", 13)
            self.font_mono = pygame.font.SysFont("Consolas", 16)
        except Exception as ex:
            self.font_title = pygame.font.Font(None, 34)
            self.font = pygame.font.Font(None, 24)
            self.font_small = pygame.font.Font(None, 18)
            self.font_tiny = pygame.font.Font(None, 16)
            self.font_mono = pygame.font.Font(None, 18)
            print(f"Exception : {ex}")

        self.state = "menu"  # menu, playing, level_complete
        self.level_index = 0

        self.grid: List[str] = []
        self.w = 0
        self.h = 0
        self.cell = 32
        self.grid_origin = Vec2(GRID_MARGIN, GRID_MARGIN)

        self.start_cell = (0, 0)
        self.end_cell = (0, 0)

        self.player_cell = (0, 0)
        self.player_pos = Vec2(0, 0)
        self.player_target = Vec2(0, 0)
        self.moving = False
        self.move_t = 0.0
        self.move_duration = 0.14

        self.bounce = 0.0
        self.moves = 0
        self.level_start_time = 0.0

        self.toast = ""
        self.toast_t = 0.0

        self.fade = 1.0
        self.fade_dir = -1

        self.sparks: List[Spark] = []

        # Buttons
        px = WINDOW_W - PANEL_W + 18
        bw = PANEL_W - 36
        self.btn_play = FancyButton(pygame.Rect(px, 320, bw, 62), "Play", icon="play",
                                    hotkey="ENTER")
        self.btn_quit = FancyButton(pygame.Rect(px, 392, bw, 62), "Quit", icon="close",
                                    hotkey="ESC")

        self.btn_restart = FancyButton(pygame.Rect(px, 320, bw, 62), "Restart Level",
                                       icon="restart", hotkey="R")
        self.btn_menu = FancyButton(pygame.Rect(px, 392, bw, 62), "Back to Menu", icon="home",
                                    hotkey="ESC")

        self.btn_next = FancyButton(pygame.Rect(px, 320, bw, 62), "Next Level", icon="next",
                                    hotkey="ENTER")
        self.btn_retry = FancyButton(pygame.Rect(px, 464, bw, 62), "Retry", icon="restart",
                                     hotkey="R")

        # animated UI pulse
        self.ui_pulse = 0.0

        self.load_level(0)

    # ----- Level / Grid -----
    def load_level(self, idx: int) -> None:
        idx = int(clamp(idx, 0, len(LEVELS) - 1))
        self.level_index = idx
        self.grid = LEVELS[idx]
        self.h = len(self.grid)
        self.w = len(self.grid[0]) if self.h else 0

        for row in self.grid:
            if len(row) != self.w:
                raise ValueError("Level grid rows must be same width.")

        s = e = None
        for y in range(self.h):
            for x in range(self.w):
                c = self.grid[y][x]
                if c == "S":
                    s = (x, y)
                elif c == "E":
                    e = (x, y)

        if s is None or e is None:
            raise ValueError("Each level must contain one S and one E.")

        self.start_cell = s
        self.end_cell = e

        avail_w = WINDOW_W - PANEL_W - GRID_MARGIN * 2
        avail_h = WINDOW_H - GRID_MARGIN * 2
        self.cell = int(min(avail_w / self.w, avail_h / self.h))
        self.cell = int(clamp(self.cell, 24, 54))

        grid_w_px = self.w * self.cell
        grid_h_px = self.h * self.cell
        self.grid_origin = Vec2(
            GRID_MARGIN + (avail_w - grid_w_px) / 2,
            GRID_MARGIN + (avail_h - grid_h_px) / 2
        )

        self.reset_level()

    def reset_level(self) -> None:
        self.player_cell = self.start_cell
        self.player_pos = self.cell_center(self.player_cell)
        self.player_target = Vec2(self.player_pos)
        self.moving = False
        self.move_t = 0.0
        self.bounce = 0.0
        self.moves = 0
        self.level_start_time = time.perf_counter()
        self.toast = ""
        self.toast_t = 2.2
        self.fade = 1.0
        self.fade_dir = -1
        self.sparks.clear()

    def cell_center(self, cell: Tuple[int, int]) -> Vec2:
        x, y = cell
        return Vec2(
            self.grid_origin.x + x * self.cell + self.cell / 2,
            self.grid_origin.y + y * self.cell + self.cell / 2
        )

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.w and 0 <= y < self.h

    def is_path(self, x: int, y: int) -> bool:
        if not self.in_bounds(x, y):
            return False
        return self.grid[y][x] in (".", "S", "E")

    # ----- Toast -----
    def show_toast(self, msg: str, duration: float = 1.4) -> None:
        self.toast = msg
        self.toast_t = duration

    # ----- Movement -----
    def try_move(self, dx: int, dy: int) -> None:
        if self.state != "playing" or self.moving:
            return

        nx = self.player_cell[0] + dx
        ny = self.player_cell[1] + dy

        if not self.is_path(nx, ny):
            self.bounce = 0.22
            self.show_toast("Nope — stay on the path!", 1.1)
            return

        self.moves += 1
        self.player_cell = (nx, ny)
        self.player_target = self.cell_center(self.player_cell)
        self.moving = True
        self.move_t = 0.0

        # sparkle burst
        for i in range(7):
            ang = (i / 7) * math.tau
            vel = Vec2(math.cos(ang), math.sin(ang)) * (70 + 18 * i)
            self.sparks.append(Spark(pos=Vec2(self.player_pos), vel=vel, life=0.32 + i * 0.03))

        if self.player_cell == self.end_cell:
            self.state = "level_complete"
            self.show_toast("Level complete!", 1.6)

    # ----- Update -----
    def update(self, dt: float) -> None:
        if self.toast_t > 0:
            self.toast_t = max(0.0, self.toast_t - dt)

        if self.fade_dir != 0:
            self.fade = clamp(self.fade + self.fade_dir * dt * 2.4, 0.0, 1.0)
            if self.fade == 0.0 and self.fade_dir < 0:
                self.fade_dir = 0

        if self.moving:
            self.move_t += dt / max(0.001, self.move_duration)
            t = ease_out_cubic(self.move_t)
            self.player_pos = self.player_pos.lerp(self.player_target, t)
            if self.move_t >= 1.0:
                self.player_pos = Vec2(self.player_target)
                self.moving = False

        if self.bounce > 0:
            self.bounce = max(0.0, self.bounce - dt)

        if self.sparks:
            alive = []
            for sp in self.sparks:
                if sp.update(dt):
                    alive.append(sp)
            self.sparks = alive

        self.ui_pulse += dt
        if self.ui_pulse > 10_000:
            self.ui_pulse = 0.0

    # ----- Draw: Grid -----
    def draw_grid(self, surf: pygame.Surface) -> None:
        grid_rect = pygame.Rect(
            int(self.grid_origin.x), int(self.grid_origin.y),
            int(self.w * self.cell), int(self.h * self.cell)
        )

        # container shadow + card
        shadow_blit(surf, grid_rect, radius=20, alpha=110, offset=(0, 10))
        card = pygame.Surface((grid_rect.w, grid_rect.h), pygame.SRCALPHA)
        draw_vertical_gradient(card, pygame.Rect(0, 0, grid_rect.w, grid_rect.h), (18, 20, 30),
                               (12, 14, 22))
        draw_round_rect(card, pygame.Rect(0, 0, grid_rect.w, grid_rect.h), (0, 0, 0, 0), radius=20,
                        border=2, border_color=(70, 82, 115))
        surf.blit(card, grid_rect.topleft)

        # cells
        for y in range(self.h):
            for x in range(self.w):
                c = self.grid[y][x]
                r = pygame.Rect(
                    int(self.grid_origin.x + x * self.cell),
                    int(self.grid_origin.y + y * self.cell),
                    self.cell, self.cell
                )

                # subtle grid line
                # pygame.draw.rect(surf, (20, 23, 34), r, width=1)

                if c == "#":
                    # wall tile
                    inner = r.inflate(-3, -3)
                    pygame.draw.rect(surf, (0, 0, 0), inner, border_radius=10)
                    # pygame.draw.rect(surf, (28, 30, 40), inner, width=2, border_radius=10)
                else:
                    # path tile
                    inner = r.inflate(-7, -7)
                    base = (22, 28, 44)
                    label = None
                    label_color = (255, 255, 255)

                    if c == "S":
                        base = (24, 52, 42)
                        label = "START"
                    elif c == "E":
                        base = (60, 46, 22)
                        label = "END"

                    pygame.draw.rect(surf, base, inner, border_radius=12)
                    if label:
                        text_surf = self.font_tiny.render(label, True, label_color)
                        surf.blit(text_surf, text_surf.get_rect(center=inner.center))

        # goal glow
        ex, ey = self.end_cell
        center = self.cell_center((ex, ey))
        glow = pygame.Surface((self.cell * 1, self.cell * 1), pygame.SRCALPHA)
        for i in range(10):
            a = int(70 - i * 6)
            rad = int(self.cell * 1.5 - i * 4)
            if a > 0 and rad > 0:
                pygame.draw.circle(glow, (*ACCENT2, a),
                                   (glow.get_width() // 2, glow.get_height() // 2), rad)
        surf.blit(glow, (center.x - glow.get_width() / 2, center.y - glow.get_height() / 2))

    # ----- Draw: Player -----
    def draw_player(self, surf: pygame.Surface) -> None:
        b = 0.0
        if self.bounce > 0:
            t = 1.0 - (self.bounce / 0.22)
            b = math.sin(t * math.pi) * 0.18

        bob = 0.0
        if self.moving:
            bob = math.sin(time.perf_counter() * 12.0) * 1.6

        r = self.cell * (0.30 + b)
        pos = Vec2(self.player_pos.x, self.player_pos.y + bob)

        # glow ring
        ring = pygame.Surface((int(r * 8), int(r * 8)), pygame.SRCALPHA)
        pygame.draw.circle(ring, (*ACCENT, 55), (ring.get_width() // 2, ring.get_height() // 2),
                           int(r * 3.2))
        surf.blit(ring, (pos.x - ring.get_width() / 2, pos.y - ring.get_height() / 2))

        # shadow
        sh = pygame.Surface((int(r * 6), int(r * 3.2)), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), (0, 0, sh.get_width(), sh.get_height()))
        surf.blit(sh, (pos.x - sh.get_width() / 2, pos.y + r * 1.4))

        # body
        pygame.draw.circle(surf, ACCENT, (int(pos.x), int(pos.y)), int(r * 1.45))
        pygame.draw.circle(surf, (240, 250, 255), (int(pos.x - r * 0.28), int(pos.y - r * 0.18)),
                           int(r * 0.50))
        pygame.draw.circle(surf, (16, 18, 28), (int(pos.x), int(pos.y)), int(r * 1.45), width=2)

    # ----- Draw: Panel -----
    def draw_panel(self, surf: pygame.Surface, mouse_pos: Tuple[int, int]) -> None:
        panel = pygame.Rect(WINDOW_W - PANEL_W, 0, PANEL_W, WINDOW_H)

        # background gradient
        draw_vertical_gradient(surf, panel, (18, 20, 32), (12, 14, 22))
        pygame.draw.line(surf, (70, 82, 115), (panel.left, 0), (panel.left, WINDOW_H), 2)

        x = panel.left + 18
        y = 18

        # top badge
        badge = pygame.Rect(x, y, PANEL_W - 36, 60)
        shadow_blit(surf, badge, radius=18, alpha=90, offset=(0, 7))
        badge_s = pygame.Surface((badge.w, badge.h), pygame.SRCALPHA)
        draw_vertical_gradient(badge_s, pygame.Rect(0, 0, badge.w, badge.h), (46, 54, 82),
                               (28, 32, 50))
        draw_round_rect(badge_s, pygame.Rect(0, 0, badge.w, badge.h), (0, 0, 0, 0), radius=18,
                        border=2, border_color=(90, 105, 150))
        surf.blit(badge_s, badge.topleft)

        title = self.font_title.render("Find My Path", True, TEXT)
        surf.blit(title, (badge.x + 14, badge.y))

        # tiny tagline
        tag = self.font_tiny.render("Stay on path & reach E: no cheating.", True, MUTED)
        surf.blit(tag, (badge.x + 14, badge.y + 35))

        y += 70

        # stats card
        stats = pygame.Rect(x, y, PANEL_W - 36, 130)
        shadow_blit(surf, stats, radius=18, alpha=95, offset=(0, 8))
        stats_s = pygame.Surface((stats.w, stats.h), pygame.SRCALPHA)
        draw_vertical_gradient(stats_s, pygame.Rect(0, 0, stats.w, stats.h), (30, 34, 52),
                               (22, 25, 38))
        draw_round_rect(stats_s, pygame.Rect(0, 0, stats.w, stats.h), (0, 0, 0, 0), radius=18,
                        border=2, border_color=(80, 92, 130))
        surf.blit(stats_s, stats.topleft)

        lvl = self.font.render(f"Level {self.level_index + 1} / {len(LEVELS)}", True, TEXT)
        surf.blit(lvl, (stats.x + 14, stats.y + 12))

        tsec = max(0.0,
                   time.perf_counter() - self.level_start_time) if self.state != "menu" else 0.0
        mv = self.font_small.render(f"Moves: {self.moves}", True, MUTED)
        tm = self.font_small.render(f"Time: {tsec:0.1f}s", True, MUTED)
        surf.blit(mv, (stats.x + 14, stats.y + 46))
        surf.blit(tm, (stats.x + 14, stats.y + 68))

        # progress bar (level completion approximation: distance-to-goal)
        # purely UI polish; doesn't affect gameplay
        gx, gy = self.end_cell
        px, py = self.player_cell
        dist = abs(gx - px) + abs(gy - py)
        maxd = (self.w + self.h)
        progress = 1.0 - clamp(dist / maxd, 0.0, 1.0)

        bar = pygame.Rect(stats.x + 14, stats.y + 98, stats.w - 28, 18)
        pygame.draw.rect(surf, (16, 18, 28), bar, border_radius=999)
        fill = pygame.Rect(bar.x, bar.y, int(bar.w * progress), bar.h)
        pygame.draw.rect(surf, ACCENT, fill, border_radius=999)
        pygame.draw.rect(surf, (90, 105, 150), bar, width=2, border_radius=999)

        y += 150

        # buttons
        pulse = 0.5 + 0.5 * math.sin(self.ui_pulse * 2.2)
        if self.state == "menu":
            self.btn_play.draw(surf, self.font, self.font_small, mouse_pos, pulse=pulse)
            self.btn_quit.draw(surf, self.font, self.font_small, mouse_pos)
        elif self.state == "playing":
            self.btn_restart.draw(surf, self.font, self.font_small, mouse_pos)
            self.btn_menu.draw(surf, self.font, self.font_small, mouse_pos)
        elif self.state == "level_complete":
            self.btn_next.enabled = (self.level_index < len(LEVELS) - 1)
            self.btn_next.draw(surf, self.font, self.font_small, mouse_pos, pulse=pulse)
            self.btn_retry.draw(surf, self.font, self.font_small, mouse_pos)
            self.btn_menu.draw(surf, self.font, self.font_small, mouse_pos)

        # toast
        if self.toast_t > 0 and self.toast:
            toast_rect = pygame.Rect(x, WINDOW_H - 92, PANEL_W - 36, 66)
            shadow_blit(surf, toast_rect, radius=16, alpha=90, offset=(0, 8))

            toast_s = pygame.Surface((toast_rect.w, toast_rect.h), pygame.SRCALPHA)
            draw_vertical_gradient(toast_s, pygame.Rect(0, 0, toast_rect.w, toast_rect.h),
                                   (26, 30, 46), (18, 20, 32))
            draw_round_rect(toast_s, pygame.Rect(0, 0, toast_rect.w, toast_rect.h), (0, 0, 0, 0),
                            radius=16, border=2, border_color=(80, 92, 130))
            surf.blit(toast_s, toast_rect.topleft)

            msg_color = TEXT
            if "Nope" in self.toast or "stay" in self.toast.lower():
                msg_color = DANGER
            if "complete" in self.toast.lower():
                msg_color = OK

            msg = self.font.render(self.toast, True, msg_color)
            surf.blit(msg, msg.get_rect(center=toast_rect.center))

    def draw_overlay(self, surf: pygame.Surface) -> None:
        for sp in self.sparks:
            sp.draw(surf)

        if self.fade > 0:
            overlay = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, int(255 * self.fade)))
            surf.blit(overlay, (0, 0))

    # ----- Events -----
    def handle_mouse(self, pos: Tuple[int, int]) -> None:
        if self.state == "menu":
            if self.btn_play.hit(pos):
                self.state = "playing"
                self.reset_level()
            elif self.btn_quit.hit(pos):
                raise SystemExit
        elif self.state == "playing":
            if self.btn_restart.hit(pos):
                self.reset_level()
            elif self.btn_menu.hit(pos):
                self.state = "menu"
        elif self.state == "level_complete":
            if self.btn_next.hit(pos) and self.level_index < len(LEVELS) - 1:
                self.load_level(self.level_index + 1)
                self.state = "playing"
            elif self.btn_retry.hit(pos):
                self.reset_level()
                self.state = "playing"
            elif self.btn_menu.hit(pos):
                self.state = "menu"

    def handle_keydown(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self.state == "menu":
                raise SystemExit
            self.state = "menu"
            return

        if self.state == "menu":
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.state = "playing"
                self.reset_level()
            return

        if key == pygame.K_r:
            if self.state in ("playing", "level_complete"):
                self.reset_level()
                self.state = "playing"
            return

        if self.state == "level_complete":
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.level_index < len(LEVELS) - 1:
                self.load_level(self.level_index + 1)
                self.state = "playing"
            return

        # playing movement
        if key in (pygame.K_LEFT, pygame.K_a):
            self.try_move(-1, 0)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.try_move(1, 0)
        elif key in (pygame.K_UP, pygame.K_w):
            self.try_move(0, -1)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.try_move(0, 1)

    # ----- Main Loop -----
    def run(self) -> None:
        self.state = "menu"
        self.fade = 0.0
        self.fade_dir = 0

        while True:
            dt = self.clock.tick(FPS) / 1000.0
            dt = clamp(dt, 0.0, 1.0 / 20.0)

            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    raise SystemExit
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_mouse(event.pos)
                if event.type == pygame.KEYDOWN:
                    self.handle_keydown(event.key)

            self.update(dt)

            # Draw
            self.draw_grid(self.screen)
            self.draw_player(self.screen)
            self.draw_panel(self.screen, mouse_pos)

            # center hints
            if self.state == "menu":
                area = pygame.Rect(0, 0, WINDOW_W - PANEL_W, WINDOW_H)
                msg = self.font_title.render("Press ENTER or click Play", True, TEXT)
                sub = self.font.render("Arrow keys / WASD to move. Stay on the path.", True, MUTED)
                self.screen.blit(msg, msg.get_rect(center=(area.centerx, area.centery - 18)))
                self.screen.blit(sub, sub.get_rect(center=(area.centerx, area.centery + 18)))

            elif self.state == "level_complete":
                area = pygame.Rect(0, 0, WINDOW_W - PANEL_W, WINDOW_H)
                done = self.font_title.render("✅ Goal reached!", True, OK)
                hint = self.font.render("ENTER: next level   |   R: retry   |   ESC: menu", True,
                                        MUTED)
                self.screen.blit(done, done.get_rect(center=(area.centerx, area.centery - 18)))
                self.screen.blit(hint, hint.get_rect(center=(area.centerx, area.centery + 18)))

            self.draw_overlay(self.screen)
            pygame.display.flip()


# ---------- Entry ----------
def main() -> int:
    try:
        game = FindMyPathGame()
        game.run()
        return 0
    except SystemExit:
        return 0
    except Exception:
        print("\n--- Unhandled Exception ---")
        traceback.print_exc()
        print("---------------------------\n")
        return 1
    finally:
        try:
            pygame.quit()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
