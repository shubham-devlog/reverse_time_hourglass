"""Rewind Time — Reverse-Time 3D Crystal Hourglass in Python.

3D hyperbolic crystal hourglass with glowing concentric arcane clockwork,
4,000 golden sand grains falling smoothly under gravity (2.55-6.80s),
freezing in mid-air bullet-time (6.80-7.20s), and reversing upward in
blazing rose-gold streams at the 7.20s drop.

Run live interactive window:
    python reverse_time_hourglass.py [--size WxH]

Export verification snapshots:
    python reverse_time_hourglass.py --snapshot ./check_frames

Controls:
    Space   Pause / Resume
    R       Restart timeline from 0.0s
    C       Cycle temporal themes
    Esc/Q   Quit
"""

from __future__ import annotations

import argparse
import math
import os
import time
from pathlib import Path

import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 540, 960
FPS = 60
DURATION = 14.00

HOOK_END = 0.55
IDE_START = 0.55
IDE_END = 2.55
SIM_START = 2.55
FREEZE_START = 6.78
DROP_T = 7.20
QUOTE_START = 7.70
TITLE_START = 8.15

N_SAND = 4000

FONT_CONSOLA = r"C:\Windows\Fonts\consola.ttf"
FONT_CONSOLAB = r"C:\Windows\Fonts\consolab.ttf"
FONT_GEORGIAI = r"C:\Windows\Fonts\georgiai.ttf"
FONT_GEORGIAB = r"C:\Windows\Fonts\georgiab.ttf"

THEMES = [
    {
        "name": "Chronos Gold & Rose Rewind",
        "bg": (5, 5, 11),
        "glass": (146, 206, 248),
        "brass": (235, 186, 88),
        "sand_fwd": (255, 204, 88),
        "sand_rev": (255, 128, 138),
        "clock": (218, 168, 72),
        "title_fg": (255, 224, 152),
        "title_glow": (245, 118, 132),
        "quote_glow": (232, 162, 64),
    },
    {
        "name": "Astral Sapphire Time",
        "bg": (4, 6, 14),
        "glass": (162, 232, 255),
        "brass": (182, 208, 255),
        "sand_fwd": (112, 224, 255),
        "sand_rev": (214, 138, 255),
        "clock": (106, 188, 255),
        "title_fg": (218, 244, 255),
        "title_glow": (112, 178, 255),
        "quote_glow": (188, 118, 255),
    },
    {
        "name": "Ember Swarajya Sand",
        "bg": (7, 5, 10),
        "glass": (242, 212, 178),
        "brass": (245, 156, 52),
        "sand_fwd": (255, 158, 48),
        "sand_rev": (255, 226, 128),
        "clock": (240, 138, 42),
        "title_fg": (255, 228, 164),
        "title_glow": (248, 112, 32),
        "quote_glow": (222, 92, 42),
    },
]

CODE_LINES = [
    ("# reverse_time_hourglass.py — Chronos", (122, 134, 162)),
    ("from chronos3d import CrystalGlass, Sand", (196, 148, 255)),
    ("", (200, 200, 200)),
    ("glass = CrystalGlass(ribs=24, grains=4000)", (128, 224, 248)),
    ("clock = ArcaneDial(ticks=60, mode='forward')", (162, 232, 172)),
    ("glass.freeze_time(at=6.8, bullet=True)", (255, 198, 112)),
    ("glass.reverse_gravity(at=7.2, glow='rose')", (255, 124, 146)),
]


def clamp01(val: float) -> float:
    return 0.0 if val < 0.0 else (1.0 if val > 1.0 else val)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = clamp01((x - edge0) / max(1e-6, edge1 - edge0))
    return u * u * (3.0 - 2.0 * u)


def ease_out_cubic(u: float) -> float:
    u = clamp01(u)
    return 1.0 - (1.0 - u) ** 3


def lerp_rgb(c0: tuple[int, int, int], c1: tuple[int, int, int], u: float) -> tuple[int, int, int]:
    u = clamp01(u)
    return (
        int(round(c0[0] + (c1[0] - c0[0]) * u)),
        int(round(c0[1] + (c1[1] - c0[1]) * u)),
        int(round(c0[2] + (c1[2] - c0[2]) * u)),
    )


def load_pil_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    sz = max(10, int(round(size)))
    if Path(path).exists():
        return ImageFont.truetype(path, sz)
    return ImageFont.load_default()


def pil_to_rgb_surface(img: Image.Image) -> pygame.Surface:
    rgb = img.convert("RGB")
    return pygame.image.frombytes(rgb.tobytes(), rgb.size, "RGB")


def render_glow_text_surface(
    text: str,
    font_path: str,
    size: int,
    fg_rgb: tuple[int, int, int],
    glow_rgb: tuple[int, int, int],
    blur_radius: float = 8.5,
) -> pygame.Surface:
    font = load_pil_font(font_path, size)
    pad = max(14, int(round(blur_radius * 2.5)))
    dummy = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
    cw, ch = tw + pad * 2, th + pad * 2
    tx, ty = pad - bbox[0], pad - bbox[1]

    glow_l = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow_l).text((tx, ty), text, font=font, fill=(*glow_rgb, 240))
    glow_l = glow_l.filter(ImageFilter.GaussianBlur(blur_radius))

    fg_l = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(fg_l).text((tx, ty), text, font=font, fill=(*fg_rgb, 255))

    base = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    comp = Image.alpha_composite(base, glow_l)
    comp = Image.alpha_composite(comp, fg_l)
    return pil_to_rgb_surface(comp)


def build_ide_card_surface(scale: float) -> pygame.Surface:
    cw = int(round(472 * scale))
    ch = int(round(360 * scale))
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    draw = ImageDraw.Draw(canvas)

    draw.rounded_rectangle(
        (2, 2, cw - 3, ch - 3),
        radius=max(10, int(round(18 * scale))),
        fill=(13, 14, 24, 255),
        outline=(146, 114, 62, 255),
        width=max(2, int(round(1.6 * scale))),
    )
    hdr_h = int(round(44 * scale))
    draw.rounded_rectangle(
        (4, 4, cw - 5, hdr_h + int(round(10 * scale))),
        radius=max(8, int(round(16 * scale))),
        fill=(21, 22, 34, 255),
    )
    draw.rectangle((4, hdr_h - 4, cw - 5, hdr_h + int(round(10 * scale))), fill=(21, 22, 34, 255))
    draw.line((6, hdr_h + 4, cw - 7, hdr_h + 4), fill=(52, 50, 70, 255), width=max(1, int(round(scale))))

    dot_r = max(3, int(round(5.5 * scale)))
    dot_y = hdr_h // 2 + 1
    for i, col in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        dx = int(round((22 + i * 19) * scale))
        draw.ellipse((dx - dot_r, dot_y - dot_r, dx + dot_r, dot_y + dot_r), fill=col)

    f_tab = load_pil_font(FONT_CONSOLA, max(10, int(round(12 * scale))))
    draw.text((int(round(88 * scale)), int(round(15 * scale))), "reverse_time_hourglass.py", font=f_tab, fill=(204, 198, 218))

    bw = int(round(98 * scale))
    bh = int(round(26 * scale))
    bx = cw - bw - int(round(16 * scale))
    by = (hdr_h - bh) // 2 + 2
    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh),
        radius=bh // 2,
        fill=(48, 30, 14, 255),
        outline=(245, 186, 78, 255),
        width=max(1, int(round(1.5 * scale))),
    )
    f_btn = load_pil_font(FONT_CONSOLAB, max(10, int(round(11.5 * scale))))
    bbox = draw.textbbox((0, 0), "▶ Rewind", font=f_btn)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((bx + (bw - tw) * 0.5 - bbox[0], by + (bh - th) * 0.5 - bbox[1]), "▶ Rewind", font=f_btn, fill=(255, 228, 168))

    f_stat = load_pil_font(FONT_CONSOLA, max(9, int(round(10.5 * scale))))
    draw.text(
        (int(round(20 * scale)), ch - int(round(32 * scale))),
        "> Ready  ·  4,000 grains · Bullet-time gravity flip",
        font=f_stat,
        fill=(152, 152, 174),
    )
    return pil_to_rgb_surface(canvas)


class ReverseHourglassEngine:
    """3D crystal hourglass + spinning arcane clock + bullet-time sand reversal."""

    def __init__(self, width: int = W, height: int = H, theme_idx: int = 0) -> None:
        self.w = int(width)
        self.h = int(height)
        self.scale = self.w / 540.0
        self.cx = self.w * 0.5
        self.cy = self.h * 0.435
        self.theme_idx = theme_idx % len(THEMES)

        pygame.font.init()
        self.mono_font = pygame.font.Font(
            FONT_CONSOLAB if Path(FONT_CONSOLAB).exists() else None,
            max(12, int(round(14 * self.scale))),
        )

        self._init_sand()
        self._init_theme_assets()
        self.ide_card = build_ide_card_surface(self.scale)
        self.ide_pos = ((self.w - self.ide_card.get_width()) // 2, int(round(self.h * 0.255)))

    def _glass_radius(self, y_norm: float) -> float:
        """Hyperbolic hourglass outer profile for y_norm in [-1, 1]."""
        waist = 8.5 * self.scale
        cap = 88.0 * self.scale
        ay = abs(y_norm)
        # Smooth rounded bulbs tapering softly into central throat
        return waist + (cap - waist) * (ay ** 1.18)

    def _init_sand(self) -> None:
        rng = np.random.default_rng(1999)
        # Assign each of 4,000 grains a fixed chronological index g_u in [0, 1]
        # So when bottom_fill = f, grains with g_u < f are in the bottom cone or waist stream,
        # and grains with g_u >= f are waiting smoothly in the upper bulb!
        self.g_u = rng.uniform(0.0, 1.0, N_SAND).astype(np.float32)
        self.g_ang = rng.uniform(0.0, math.tau, N_SAND).astype(np.float32)
        self.g_rad = np.sqrt(rng.uniform(0.0, 1.0, N_SAND)).astype(np.float32)
        self.g_jit = rng.uniform(-1.0, 1.0, N_SAND).astype(np.float32)
        self.g_size = rng.choice([1, 1, 1, 2], size=N_SAND).astype(np.int32)

    def _init_theme_assets(self) -> None:
        th = THEMES[self.theme_idx]
        # Subtle radial background aura around clock & waist
        h_sz = int(round(440 * self.scale))
        im = Image.new("RGBA", (h_sz, h_sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = h_sz * 0.5
        d.ellipse((c - h_sz * 0.42, c - h_sz * 0.42, c + h_sz * 0.42, c + h_sz * 0.42), fill=(*th["clock"], 28))
        d.ellipse((c - h_sz * 0.16, c - h_sz * 0.16, c + h_sz * 0.16, c + h_sz * 0.16), fill=(*th["sand_fwd"], 44))
        im = im.filter(ImageFilter.GaussianBlur(max(12, int(round(36 * self.scale)))))
        base = Image.new("RGBA", (h_sz, h_sz), (0, 0, 0, 255))
        self.aura_surf = pil_to_rgb_surface(Image.alpha_composite(base, im))

        self.badge_surf = render_glow_text_surface(
            "T I M E   R E V E R S E D",
            FONT_GEORGIAB,
            int(round(16 * self.scale)),
            th["title_fg"],
            th["title_glow"],
            blur_radius=7.5 * self.scale,
        )
        self.quote_l1 = render_glow_text_surface(
            '"Kaash waqt bhi code jaisa hota..."',
            FONT_GEORGIAI,
            int(round(15.5 * self.scale)),
            (248, 240, 230),
            th["quote_glow"],
            blur_radius=5.0 * self.scale,
        )
        self.quote_l2 = render_glow_text_surface(
            '"...ek line likh ke wapas palat dete."',
            FONT_GEORGIAI,
            int(round(15.5 * self.scale)),
            (248, 224, 210),
            th["title_glow"],
            blur_radius=5.0 * self.scale,
        )
        self.title_surf = render_glow_text_surface(
            "R E W I N D   T I M E",
            FONT_GEORGIAB,
            int(round(22 * self.scale)),
            th["title_fg"],
            th["title_glow"],
            blur_radius=10.0 * self.scale,
        )

    def set_theme(self, idx: int) -> None:
        self.theme_idx = idx % len(THEMES)
        self._init_theme_assets()

    def _project(self, x: float, y: float, z: float, yaw: float, pitch: float = 0.22) -> tuple[float, float, float]:
        cy, sy = math.cos(yaw), math.sin(yaw)
        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy
        cp, sp = math.cos(pitch), math.sin(pitch)
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        fov = 660.0 * self.scale
        p = fov / max(140.0 * self.scale, fov + z2)
        return self.cx + x1 * p, self.cy + y2 * p, z2

    def _time_state(self, cur_t: float) -> tuple[float, float, float, float]:
        """Return (bottom_fill_u, clock_angle, rev_mix, time_speed)."""
        if cur_t < FREEZE_START:
            u = clamp01((cur_t - SIM_START) / max(1e-6, FREEZE_START - SIM_START))
            return 0.08 + 0.78 * u, cur_t * 1.15, 0.0, 1.0
        if cur_t < DROP_T:
            # Bullet-time freeze! Everything hovers mid-air
            return 0.86, FREEZE_START * 1.15, 0.25, 0.0
        # Reverse rewind! (7.20s -> 14.00s)
        ru = clamp01((cur_t - DROP_T) / max(1e-6, DURATION - DROP_T))
        fill = 0.86 - 0.80 * (ru ** 1.05)
        # Clock spins rapidly backwards!
        clock_a = FREEZE_START * 1.15 - (cur_t - DROP_T) * 4.8
        rev_mix = smoothstep(DROP_T, DROP_T + 0.45, cur_t)
        return fill, clock_a, rev_mix, -1.0

    def _draw_clock_halo(self, surf: pygame.Surface, clock_a: float, rev_mix: float, fade: float, cur_t: float) -> None:
        """Draw concentric glowing arcane clock ticks & counter-rotating hands."""
        th = THEMES[self.theme_idx]
        col_c = lerp_rgb(th["clock"], th["sand_rev"], rev_mix * 0.75)
        r_outer = 188.0 * self.scale
        r_inner = 162.0 * self.scale

        pygame.draw.circle(surf, tuple(int(c * 0.35 * fade) for c in col_c), (int(self.cx), int(self.cy)), int(r_outer), max(1, int(round(1.5 * self.scale))))
        pygame.draw.circle(surf, tuple(int(c * 0.22 * fade) for c in col_c), (int(self.cx), int(self.cy)), int(r_inner), max(1, int(round(1.0 * self.scale))))

        # 60 minute / 12 hour dial ticks
        for i in range(60):
            a = (i / 60.0) * math.tau + clock_a * 0.08
            is_hr = (i % 5 == 0)
            r0 = r_outer - (12.0 if is_hr else 5.0) * self.scale
            c_tick = tuple(int(c * (0.78 if is_hr else 0.36) * fade) for c in col_c)
            pygame.draw.line(
                surf,
                c_tick,
                (self.cx + r0 * math.cos(a), self.cy + r0 * math.sin(a)),
                (self.cx + r_outer * math.cos(a), self.cy + r_outer * math.sin(a)),
                max(1, int(round((2.0 if is_hr else 1.0) * self.scale))),
            )

        # Glowing minute & hour hands rotating behind glass
        for mult, length, w_mult in ((1.0, r_inner * 0.88, 1.8), (0.12, r_inner * 0.56, 2.6)):
            ha = -math.pi * 0.5 + clock_a * mult
            hx = self.cx + length * math.cos(ha)
            hy = self.cy + length * math.sin(ha)
            pygame.draw.line(surf, tuple(int(c * 0.32 * fade) for c in col_c), (self.cx, self.cy), (hx, hy), max(1, int(round(w_mult * self.scale))))

    def _draw_hourglass_and_sand(self, surf: pygame.Surface, cur_t: float, alpha_u: float) -> None:
        th = THEMES[self.theme_idx]
        fill_u, clock_a, rev_mix, time_dir = self._time_state(cur_t)

        # Ambient halo
        ac = self.aura_surf.copy()
        ac.set_alpha(int(round(alpha_u * 215)))
        surf.blit(ac, (int(round(self.cx - ac.get_width() * 0.5)), int(round(self.cy - ac.get_height() * 0.5))), special_flags=pygame.BLEND_RGB_ADD)

        self._draw_clock_halo(surf, clock_a, rev_mix, alpha_u, cur_t)

        half_h = 136.0 * self.scale
        yaw = cur_t * (0.45 if cur_t < DROP_T else -0.85)
        pitch = 0.24

        # 1. Compute 3D sand grain positions vectorized inside upper bulb, neck stream & lower cone!
        # Stream band around fill_u (width ~ 0.095 in progress space)
        stream_w = 0.095
        in_stream = np.abs(self.g_u - fill_u) < stream_w
        in_bot = self.g_u <= (fill_u - stream_w)
        in_top = self.g_u >= (fill_u + stream_w)

        gx = np.zeros(N_SAND, dtype=np.float32)
        gy = np.zeros(N_SAND, dtype=np.float32)
        gz = np.zeros(N_SAND, dtype=np.float32)

        # Upper bulb grains: trapped between neck surface and upper fill level
        if np.any(in_top):
            # Height fraction in upper bulb [0 = waist, 1 = top]
            u_rem = np.clip((self.g_u[in_top] - fill_u) / max(0.05, 1.0 - fill_u), 0.0, 1.0)
            max_top_y = max(0.15, (1.0 - fill_u) * 0.88)
            yn = -(0.04 + u_rem * max_top_y)
            r_wall = 6.5 * self.scale + (78.0 * self.scale) * (np.abs(yn) ** 1.15)
            rr = r_wall * self.g_rad[in_top] * 0.90
            ang = self.g_ang[in_top] + cur_t * 0.2 * time_dir
            gx[in_top] = rr * np.cos(ang)
            gz[in_top] = rr * np.sin(ang)
            gy[in_top] = yn * half_h

        # Lower bulb pyramid cone (y_norm in [1 - fill_u*0.86, 1.0])
        if np.any(in_bot):
            cone_h = max(0.08, fill_u * 0.86)
            u_b = np.clip(self.g_u[in_bot] / max(0.05, fill_u), 0.0, 1.0)
            # Build pointed sand dune pyramid rising toward y = +half_h*(1 - cone_h)
            rad_factor = self.g_rad[in_bot]
            yn = (1.0 - cone_h * (1.0 - rad_factor * 0.88)) * (0.72 + 0.28 * u_b)
            yn = np.clip(yn, 0.14, 0.97)
            r_wall = 6.5 * self.scale + (78.0 * self.scale) * (yn ** 1.15)
            rr = r_wall * rad_factor * 0.92
            ang = self.g_ang[in_bot]
            gx[in_bot] = rr * np.cos(ang)
            gz[in_bot] = rr * np.sin(ang)
            gy[in_bot] = yn * half_h

        # Flowing neck stream (spanning y_norm from waist -0.05 down to lower dune tip!)
        if np.any(in_stream):
            cone_tip_yn = max(0.12, 1.0 - fill_u * 0.86)
            su = np.clip((self.g_u[in_stream] - (fill_u - stream_w)) / (2.0 * stream_w), 0.0, 1.0)
            # In rewind mode, widen stream slightly with swirling upward helix!
            swirl = rev_mix * 7.5 * self.scale * np.sin(su * math.pi)
            yn = -0.06 + (1.0 - su) * (cone_tip_yn + 0.06)
            ang_s = self.g_ang[in_stream] * 3.0 + cur_t * 5.0 * time_dir
            rr = (2.6 * self.scale + swirl) * self.g_rad[in_stream]
            gx[in_stream] = rr * np.cos(ang_s)
            gz[in_stream] = rr * np.sin(ang_s)
            gy[in_stream] = yn * half_h

        # Vectorized 3D projection of all 4,000 sand grains
        cy_v, sy_v = math.cos(yaw), math.sin(yaw)
        cp_v, sp_v = math.cos(0.24), math.sin(0.24)
        x1 = gx * cy_v + gz * sy_v
        z1 = -gx * sy_v + gz * cy_v
        y2 = gy * cp_v - z1 * sp_v
        z2 = gy * sp_v + z1 * cp_v
        fov = 660.0 * self.scale
        p = fov / np.maximum(140.0 * self.scale, fov + z2)
        sx = (self.cx + x1 * p).astype(np.int32)
        sy = (self.cy + y2 * p).astype(np.int32)

        sand_col = lerp_rgb(th["sand_fwd"], th["sand_rev"], rev_mix)
        sand_bright = lerp_rgb(sand_col, (255, 244, 215), 0.45 * clamp01(rev_mix + (0.6 if FREEZE_START <= cur_t < DROP_T else 0.0)))
        col_dune = tuple(int(c * alpha_u * 0.90) for c in sand_col)
        col_stream = tuple(int(c * alpha_u) for c in sand_bright)

        r_dot = max(1, int(round(1.35 * self.scale)))
        # Draw dune grains then radiant falling/rising stream
        for i in range(0, N_SAND, 1):
            px_i, py_i = int(sx[i]), int(sy[i])
            if 0 <= px_i < self.w and 0 <= py_i < self.h:
                col_i = col_stream if in_stream[i] else col_dune
                pygame.draw.circle(surf, col_i, (px_i, py_i), r_dot if not in_stream[i] else max(1, int(round(1.7 * self.scale))))

        # 2. Draw 3D Crystal Hourglass Ribs & Brass Caps on top of sand
        glass_col = tuple(int(c * 0.42 * alpha_u) for c in th["glass"])
        brass_col = tuple(int(c * 0.88 * alpha_u) for c in th["brass"])
        n_ribs = 20
        y_vals = np.linspace(-1.0, 1.0, 26)

        for r_i in range(n_ribs):
            phi = (r_i / float(n_ribs)) * math.tau
            pts = []
            for yv in y_vals:
                rv = self._glass_radius(float(yv))
                px, py, _ = self._project(rv * math.cos(phi), float(yv) * half_h, rv * math.sin(phi), yaw, pitch)
                pts.append((px, py))
            pygame.draw.lines(surf, glass_col, False, pts, max(1, int(round(1.0 * self.scale))))

        # Top & Bottom Brass Caps + Waist Ring + Side Brass Pillars
        for cap_y, cap_r in ((-half_h, 92.0 * self.scale), (half_h, 92.0 * self.scale), (0.0, 11.0 * self.scale)):
            ring_pts = []
            for k in range(36):
                a = (k / 35.0) * math.tau
                px, py, _ = self._project(cap_r * math.cos(a), cap_y, cap_r * math.sin(a), yaw, pitch)
                ring_pts.append((px, py))
            pygame.draw.lines(surf, brass_col, True, ring_pts, max(2, int(round((2.6 if cap_y != 0 else 1.8) * self.scale))))

        for p_i in range(4):
            ang = p_i * math.pi * 0.5 + math.pi * 0.25
            pr = 86.0 * self.scale
            p_top = self._project(pr * math.cos(ang), -half_h, pr * math.sin(ang), yaw, pitch)
            p_bot = self._project(pr * math.cos(ang), half_h, pr * math.sin(ang), yaw, pitch)
            pygame.draw.line(surf, brass_col, (p_top[0], p_top[1]), (p_bot[0], p_bot[1]), max(2, int(round(2.2 * self.scale))))

    def _render_ide_phase(self, surf: pygame.Surface, cur_t: float) -> None:
        ix, iy = self.ide_pos
        card = self.ide_card.copy()

        type_u = clamp01((cur_t - IDE_START) / 1.45)
        total_chars = sum(max(1, len(line)) for line, _ in CODE_LINES)
        chars_left = int(round(type_u * total_chars))

        y_off = int(round(68 * self.scale))
        x_pad = int(round(22 * self.scale))
        lh = int(round(32 * self.scale))
        code_pf = pygame.font.Font(FONT_CONSOLA if Path(FONT_CONSOLA).exists() else None, max(11, int(round(12.2 * self.scale))))

        for idx, (text, col) in enumerate(CODE_LINES):
            if chars_left <= 0:
                break
            take = min(len(text), chars_left)
            chars_left -= max(1, len(text))
            sub = text[:take]
            if sub:
                card.blit(code_pf.render(sub, True, col), (x_pad, y_off + idx * lh))
            if take < len(text) and int(cur_t * 6) % 2 == 0:
                tw = code_pf.size(sub)[0]
                pygame.draw.rect(card, (245, 186, 78), (x_pad + tw + 2, y_off + idx * lh + 2, max(2, int(round(2 * self.scale))), int(round(15 * self.scale))))
                break

        if cur_t >= 1.75:
            cu = ease_out_cubic(clamp01((cur_t - 1.75) / 0.45))
            cx0, cy0 = 210 * self.scale, 260 * self.scale
            cx1, cy1 = card.get_width() - 62 * self.scale, 24 * self.scale
            mx, my = cx0 + (cx1 - cx0) * cu, cy0 + (cy1 - cy0) * cu
            cs = 0.82 if 2.20 <= cur_t <= 2.34 else 1.0
            pts = [
                (mx, my),
                (mx, my + int(round(16 * self.scale * cs))),
                (mx + int(round(4.5 * self.scale * cs)), my + int(round(12.5 * self.scale * cs))),
                (mx + int(round(11 * self.scale * cs)), my + int(round(11.5 * self.scale * cs))),
            ]
            pygame.draw.polygon(card, (248, 244, 236), pts)
            pygame.draw.polygon(card, (18, 18, 28), pts, max(1, int(round(self.scale))))
            if cur_t >= 2.22:
                pr = int(round((cur_t - 2.22) * 160 * self.scale))
                if 2 < pr < int(round(46 * self.scale)):
                    pygame.draw.circle(card, (245, 186, 78), (int(cx1), int(cy1)), pr, max(1, int(round(1.5 * self.scale))))

        alpha_u = 1.0 - smoothstep(2.28, IDE_END, cur_t)
        if alpha_u > 0.02:
            card.set_alpha(int(round(alpha_u * 255)))
            surf.blit(card, (ix, iy))

    def render_frame(self, surf: pygame.Surface, cur_t: float) -> None:
        t = cur_t % DURATION
        th = THEMES[self.theme_idx]
        surf.fill(th["bg"])

        # 1. Opening 0.55s visual hook flash (mid-rewind hourglass!)
        if t < HOOK_END:
            fade = 1.0 - smoothstep(0.32, HOOK_END, t)
            self._draw_hourglass_and_sand(surf, 9.6 + t, fade)
            tp = self.title_surf.copy()
            tp.set_alpha(int(round(fade * 240)))
            surf.blit(tp, ((self.w - tp.get_width()) // 2, int(round(self.h * 0.83))), special_flags=pygame.BLEND_RGB_ADD)

        # 2. IDE Card phase
        if IDE_START <= t <= IDE_END:
            self._render_ide_phase(surf, t)

        # 3. Main Hourglass -> Bullet Freeze -> Reverse Rewind Drop
        if t >= 2.35:
            ha = smoothstep(2.35, 2.75, t)
            self._draw_hourglass_and_sand(surf, t, ha)

            # Temporal shockwave ring at 7.20s rewind drop
            if DROP_T <= t <= DROP_T + 0.90:
                su = (t - DROP_T) / 0.90
                sr = int(round(self.w * (0.04 + 0.56 * ease_out_cubic(su))))
                sa = (1.0 - su) ** 1.3
                scol = tuple(int(c * sa) for c in th["sand_rev"])
                pygame.draw.circle(surf, scol, (int(self.cx), int(self.cy)), sr, max(1, int(round(2.6 * self.scale * sa))))

            hdr_y = int(round(self.h * 0.10))
            if t < DROP_T + 0.15:
                hf = ha * (1.0 - smoothstep(DROP_T - 0.10, DROP_T + 0.15, t))
                if hf > 0.03:
                    lbl = "TIME FROZEN  ·  00:00" if t >= FREEZE_START else f"GRAVITY +1G  ·  T-{max(0.0, DROP_T - t):.1f}s"
                    ts = self.mono_font.render(lbl, True, tuple(int(c * hf) for c in (252, 224, 178)))
                    surf.blit(ts, ((self.w - ts.get_width()) // 2, hdr_y - ts.get_height() // 2))

            if t >= DROP_T - 0.05:
                ba = smoothstep(DROP_T - 0.05, DROP_T + 0.40, t)
                bs = self.badge_surf.copy()
                bs.set_alpha(int(round(ba * 245)))
                surf.blit(bs, ((self.w - bs.get_width()) // 2, hdr_y - bs.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        # 4. Two-line Hinglish Shayari + Title cleanly below clock/hourglass (y=75%, 79.5%, 85.5%)
        if t >= QUOTE_START:
            q1a = smoothstep(QUOTE_START, QUOTE_START + 0.55, t)
            q1 = self.quote_l1.copy()
            q1.set_alpha(int(round(q1a * 245)))
            surf.blit(q1, ((self.w - q1.get_width()) // 2, int(round(self.h * 0.742))), special_flags=pygame.BLEND_RGB_ADD)

            q2a = smoothstep(QUOTE_START + 0.30, QUOTE_START + 0.85, t)
            q2 = self.quote_l2.copy()
            q2.set_alpha(int(round(q2a * 245)))
            surf.blit(q2, ((self.w - q2.get_width()) // 2, int(round(self.h * 0.788))), special_flags=pygame.BLEND_RGB_ADD)

        if t >= TITLE_START:
            ta = smoothstep(TITLE_START, TITLE_START + 0.65, t)
            tc = self.title_surf.copy()
            tc.set_alpha(int(round(ta * 255)))
            surf.blit(tc, ((self.w - tc.get_width()) // 2, int(round(self.h * 0.848))), special_flags=pygame.BLEND_RGB_ADD)


def parse_size(s: str) -> tuple[int, int]:
    parts = s.lower().split("x")
    return int(parts[0]), int(parts[1])


def run_snapshots(out_dir: Path, width: int, height: int) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = ReverseHourglassEngine(width=width, height=height)
    surf = pygame.Surface((width, height))

    times_s = [0.20, 1.80, 3.80, 5.80, 7.00, 7.70, 9.40, 11.50]
    thumbs: list[Image.Image] = []
    ms_list: list[float] = []

    for ts in times_s:
        t0 = time.perf_counter()
        engine.render_frame(surf, ts)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ms_list.append(dt_ms)

        im = Image.frombytes("RGB", (width, height), pygame.image.tobytes(surf, "RGB"))
        fname = out_dir / f"frame_{ts:.2f}s.png"
        im.save(fname, "PNG")
        thumbs.append(im.resize((270, 480), Image.Resampling.LANCZOS))
        print(f"Snapshot t={ts:5.2f}s -> {fname.name} ({dt_ms:5.2f} ms)")

    sheet = Image.new("RGB", (270 * 4, 480 * 2), (10, 10, 16))
    for i, th_im in enumerate(thumbs):
        sheet.paste(th_im, ((i % 4) * 270, (i // 4) * 480))
    sheet_path = out_dir / "contact_sheet.png"
    sheet.save(sheet_path, "PNG")
    print(f"Saved contact sheet: {sheet_path} | Avg render: {sum(ms_list)/len(ms_list):.2f} ms (max {max(ms_list):.2f} ms)")
    pygame.quit()


def run_live_preview(width: int, height: int) -> None:
    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("1. Rewind Time — 3D Hourglass")
    engine = ReverseHourglassEngine(width=width, height=height)
    clock = pygame.time.Clock()

    cur_t = 0.0
    paused = False
    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif ev.key == pygame.K_SPACE:
                    paused = not paused
                elif ev.key == pygame.K_r:
                    cur_t = 0.0
                elif ev.key == pygame.K_c:
                    engine.set_theme(engine.theme_idx + 1)

        if not paused:
            cur_t = (cur_t + dt) % DURATION
        engine.render_frame(screen, cur_t)
        pygame.display.flip()
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Reverse-Time 3D Crystal Hourglass")
    parser.add_argument("--size", default=f"{W}x{H}", help="Window size WxH")
    parser.add_argument("--snapshot", type=Path, help="Output directory for diagnostic snapshots")
    args = parser.parse_args()
    width, height = parse_size(args.size)

    if args.snapshot:
        run_snapshots(args.snapshot, width, height)
    else:
        run_live_preview(width, height)


if __name__ == "__main__":
    main()
