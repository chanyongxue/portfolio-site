"""Homepage reel, v2: responsive wireframe -> phone -> nationwide rollout. Loops.

A browser wireframe builds in, is dragged from desktop through a tablet breakpoint to
mobile (the layout snaps at each breakpoint), settles into a phone, Publish is tapped,
the phone collapses into an app icon on Sacramento, a ripple builds a dot-matrix US map,
and packets fly along hand-drawn arcs to cities across the country.

Usage: python3 reel2.py still T out.png | python3 reel2.py video out.mp4
"""
import math
import os
import subprocess
import sys

import cairocffi as cairo
import cv2
import numpy as np

from reel import (PAPER, SHEET, INK, BURG, WHITE, US, Path, back, clamp, ease, ease_out, fill, lerp,
                  make_grain, pencil, rrect, seg)

W, H, FPS = 1920, 800, 30
SPEED = 1.45              # story time runs this much faster than real time
DUR = 9.8                 # seconds of video

N = int(DUR * FPS)
GREY = (0.90, 0.89, 0.87)


def ease(x):  # quint in-out: quick departures and arrivals, fast middle
    x = clamp(x)
    return 16 * x ** 5 if x < 0.5 else 1 - (-2 * x + 2) ** 5 / 2


_back = back


def back(x, s=2.4):  # a punchier overshoot than the shared default
    return _back(x, s)

MID = (0.55, 0.54, 0.52)

# ---------------------------------------------------------------- wireframe
FL = -490                 # frame left edge (fixed while dragging the right edge)
DW, MW = 980, 390
BAR = 46
BP_T, BP_M = 760, 520     # breakpoints, in frame widths


def width(t):
    return lerp(DW, MW, ease(seg(t, 2.5, 5.6)))


def _cross(wv):
    ts = np.linspace(2.5, 5.6, 2000)
    return float(ts[np.argmin([abs(width(x) - wv) for x in ts])])


TC_T, TC_M = _cross(BP_T), _cross(BP_M)


def snap(t):
    """Spring-in amounts for the tablet and mobile layouts."""
    return back(seg(t, TC_T, TC_T + 0.42), 1.5), back(seg(t, TC_M, TC_M + 0.42), 1.5)


def px_label(w):
    return int(round(390 + (w - MW) / (DW - MW) * (1440 - 390)))


def lay_desktop(iw):
    L = {'logo': (24, 20, 84, 20, 1)}
    for i in range(4):
        L[f'n{i}'] = (140 + i * 74, 25, 52, 10, 1)
        L[f'a{i}'] = (iw - 262 + i * 22, 16, 28, 28, 1)
    L['btn'] = (iw - 122, 16, 98, 28, 1)
    L['burger'] = (iw - 46, 18, 24, 20, 0)
    L['eye'] = (40, 92, 92, 12, 1)
    L['t0'] = (40, 116, min(430, iw * 0.45), 34, 1)
    L['t1'] = (40, 160, min(330, iw * 0.35), 34, 1)
    L['p0'] = (40, 212, min(400, iw * 0.42), 10, 1)
    L['p1'] = (40, 230, min(330, iw * 0.35), 10, 1)
    L['cta'] = (40, 260, 142, 40, 1)
    L['cta2'] = (194, 260, 122, 40, 1)
    L['img'] = (iw * 0.52, 82, iw * 0.48 - 40, 222, 1)
    cw = (iw - 80 - 40) / 3
    for i in range(3):
        L[f'c{i}'] = (40 + i * (cw + 20), 334, cw, 206, 1)
    return L


def lay_tablet(iw):
    L = {'logo': (24, 20, 84, 20, 1)}
    for i in range(4):
        L[f'n{i}'] = (iw - 46, 20 + i * 5, 24, 3, 0)
        L[f'a{i}'] = (iw - 176 + i * 22, 16, 28, 28, 1)
    L['btn'] = (iw - 46, 16, 24, 28, 0)
    L['burger'] = (iw - 46, 18, 24, 20, 1)
    L['eye'] = (32, 84, 92, 12, 1)
    L['t0'] = (32, 108, iw - 200, 32, 1)
    L['t1'] = (32, 148, iw - 300, 32, 1)
    L['p0'] = (32, 196, iw - 120, 10, 1)
    L['p1'] = (32, 214, iw - 220, 10, 1)
    L['cta'] = (32, 240, 142, 40, 1)
    L['cta2'] = (186, 240, 122, 40, 1)
    L['img'] = (32, 298, iw - 64, 150, 1)
    cw = (iw - 64 - 20) / 2
    L['c0'] = (32, 468, cw, 200, 1)
    L['c1'] = (32 + cw + 20, 468, cw, 200, 1)
    L['c2'] = (32, 688, cw, 200, 1)
    return L


def lay_mobile(iw):
    L = {'logo': (18, 18, 70, 18, 1)}
    for i in range(4):
        L[f'n{i}'] = (iw - 42, 18 + i * 5, 24, 3, 0)
        L[f'a{i}'] = (iw - 122 + i * 16, 15, 24, 24, 1)
    L['btn'] = (iw - 42, 16, 24, 24, 0)
    L['burger'] = (iw - 42, 17, 24, 20, 1)
    L['eye'] = (18, 66, 72, 10, 1)
    L['t0'] = (18, 86, iw - 36, 26, 1)
    L['t1'] = (18, 118, iw - 96, 26, 1)
    L['p0'] = (18, 158, iw - 36, 9, 1)
    L['p1'] = (18, 174, iw - 86, 9, 1)
    L['cta'] = (18, 198, iw - 36, 40, 1)
    L['cta2'] = (18, 246, iw - 36, 40, 1)
    L['img'] = (18, 302, iw - 36, 150, 1)
    for i in range(3):
        L[f'c{i}'] = (18, 468 + i * 206, iw - 36, 192, 1)
    return L


KEYS = list(lay_desktop(900).keys())
BUILD = {k: 0.45 + i * 0.055 for i, k in enumerate(KEYS)}


def frame_h(t):
    b1, b2 = snap(t)
    return lerp(lerp(600, 680, b1), 700, b2)


def layout(t):
    iw = width(t) - 24
    b1, b2 = snap(t)
    D, T, M = lay_desktop(iw), lay_tablet(iw), lay_mobile(iw)
    out = {}
    for k in KEYS:
        out[k] = tuple(lerp(lerp(D[k][i], T[k][i], b1), M[k][i], b2) for i in range(5))
    return out


def pill(ctx, x, y, w, h):
    rrect(ctx, x, y, w, h, h / 2)


def draw_element(ctx, key, x, y, w, h, t):
    if key == 'logo':
        ctx.rectangle(x, y, h, h)
        fill(ctx, BURG)
        ctx.rectangle(x + h + 8, y + 3, w - h - 8, h - 6)
        fill(ctx, INK)
    elif key[0] == 'n':
        ctx.rectangle(x, y, w, h)
        fill(ctx, MID)
    elif key[0] == 'a':
        r = h / 2
        ctx.arc(x + r, y + r, r, 0, 2 * math.pi)
        fill(ctx, BURG if key == 'a1' else INK if key == 'a3' else (0.80, 0.79, 0.76))
        ctx.arc(x + r, y + r, r, 0, 2 * math.pi)
        ctx.set_source_rgb(*WHITE)
        ctx.set_line_width(3)
        ctx.stroke()
    elif key == 'btn':
        pill(ctx, x, y, w, h)
        fill(ctx, INK)
    elif key == 'burger':
        for j in range(3):
            ctx.rectangle(x, y + 2 + j * 7, w, 3)
        fill(ctx, INK)
    elif key == 'eye':
        ctx.rectangle(x, y, w, h)
        fill(ctx, BURG)
    elif key[0] == 't':
        ctx.rectangle(x, y, w, h)
        fill(ctx, INK)
    elif key[0] == 'p':
        ctx.rectangle(x, y, w, h)
        fill(ctx, INK, 0.35)
    elif key == 'cta':
        pill(ctx, x, y, w, h)
        fill(ctx, BURG)
        pub = seg(t, 7.18, 7.4)
        if pub > 0:  # Publish tapped: a check mark draws in
            cx, cy = x + w / 2, y + h / 2
            ctx.move_to(cx - 12, cy)
            ctx.line_to(cx - 12 + 8 * min(1, pub * 2), cy + 8 * min(1, pub * 2))
            if pub > 0.5:
                k = (pub - 0.5) * 2
                ctx.line_to(cx - 4 + 16 * k, cy + 8 - 16 * k)
            ctx.set_source_rgb(*WHITE)
            ctx.set_line_width(4)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        else:
            ctx.rectangle(x + w / 2 - 30, y + h / 2 - 4, 60, 8)
            fill(ctx, WHITE)
    elif key == 'cta2':
        pill(ctx, x + 1.5, y + 1.5, w - 3, h - 3)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(2.5)
        ctx.stroke()
        ctx.rectangle(x + w / 2 - 26, y + h / 2 - 4, 52, 8)
        fill(ctx, INK)
    elif key == 'img':
        ctx.save()
        rrect(ctx, x, y, w, h, 12)
        ctx.clip()
        ctx.set_source_rgb(*GREY)
        ctx.paint()
        ctx.arc(x + w * 0.72, y + h * 0.34, h * 0.2, 0, 2 * math.pi)
        fill(ctx, BURG)
        ctx.move_to(x - 10, y + h)
        ctx.line_to(x + w * 0.32, y + h * 0.42)
        ctx.line_to(x + w * 0.58, y + h)
        fill(ctx, INK)
        ctx.move_to(x + w * 0.38, y + h)
        ctx.line_to(x + w * 0.66, y + h * 0.58)
        ctx.line_to(x + w * 1.05, y + h)
        fill(ctx, (0.35, 0.34, 0.33))
        ctx.restore()
        rrect(ctx, x, y, w, h, 12)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(2.5)
        ctx.stroke()
    elif key[0] == 'c':
        rrect(ctx, x, y, w, h, 12)
        fill(ctx, WHITE)
        rrect(ctx, x, y, w, h, 12)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(2.5)
        ctx.stroke()
        ctx.arc(x + 36, y + 36, 20, 0, 2 * math.pi)
        fill(ctx, BURG if key == 'c1' else INK)
        ctx.rectangle(x + 66, y + 24, min(w * 0.42, 150), 11)
        fill(ctx, INK)
        ctx.rectangle(x + 66, y + 42, min(w * 0.3, 110), 8)
        fill(ctx, INK, 0.35)
        for j, cw in enumerate((64, 52)):
            pill(ctx, x + 16 + j * (cw + 10), y + 76, cw, 24)
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(2)
            ctx.stroke()
        ctx.rectangle(x + 16, y + 116, w * 0.7, 8)
        fill(ctx, INK, 0.3)
        ctx.rectangle(x + 16, y + 132, w * 0.5, 8)
        fill(ctx, INK, 0.3)
        pill(ctx, x + 16, y + h - 44, w - 32, 30)
        fill(ctx, INK if key != 'c1' else BURG)


PHONE_C = (FL + MW / 2, 0)
PHONE = (FL - 24, -398, MW + 48, 796)


def phone_amt(t):
    return ease_out(seg(t, 6.0, 6.7))


def draw_frame(ctx, t, boil):
    w, h = width(t), frame_h(t)
    x, y = FL, -h / 2
    ph = phone_amt(t)
    build = back(seg(t, 0.0, 0.01))  # frame is there from the first frame
    # breakpoint guides and the width readout while dragging
    ga = seg(t, 2.4, 2.8) * (1 - seg(t, 5.9, 6.3))
    if ga > 0:
        ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(17)
        for bp, label, tc in ((BP_T, 'Tablet', TC_T), (BP_M, 'Mobile', TC_M), (DW, 'Desktop', 0)):
            gx = x + bp
            hit = 1 - seg(t, tc, tc + 0.6) if tc and t >= tc else 0
            col = BURG if (tc and t >= tc) else INK
            ctx.set_dash([8, 8])
            ctx.move_to(gx, -400)
            ctx.line_to(gx, 330)
            ctx.set_source_rgba(*col, ga * (0.35 + 0.5 * hit))
            ctx.set_line_width(2 + 2 * hit)
            ctx.stroke()
            ctx.set_dash([])
            ctx.move_to(gx + 10, -384)
            ctx.set_source_rgba(*col, ga * 0.9)
            ctx.show_text(label)
    # the frame (white page) with browser chrome that becomes a phone status bar
    rrect(ctx, x + 10, y + 12, w, h, 18)
    fill(ctx, INK, 0.12 * (1 - ph))
    rrect(ctx, x, y, w, h, 18 + 28 * ph)
    fill(ctx, WHITE)
    ctx.save()
    rrect(ctx, x, y, w, h, 18 + 28 * ph)
    ctx.clip()
    chrome = 1 - ph
    if chrome > 0:
        ctx.rectangle(x, y, w, BAR)
        fill(ctx, INK, chrome)
        for i in range(3):
            ctx.rectangle(x + 18 + i * 20, y + 17, 11, 11)
            fill(ctx, BURG if i == 0 else WHITE, chrome)
        uw = max(0, min(w - 150, 420))
        if uw > 40:
            pill(ctx, x + 90, y + 11, uw, 24)
            fill(ctx, (0.25, 0.24, 0.23), chrome)
            ctx.rectangle(x + 102, y + 19, 8, 8)
            fill(ctx, BURG, chrome)
            ctx.rectangle(x + 118, y + 20, min(uw * 0.5, 160), 6)
            fill(ctx, WHITE, 0.5 * chrome)
    if ph > 0:  # status bar
        ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(17)
        ctx.move_to(x + 30, y + 32)
        ctx.set_source_rgba(*INK, ph)
        ctx.show_text('9:41')
        for j in range(4):
            ctx.rectangle(x + w - 92 + j * 6, y + 28 - j * 3, 4, 4 + j * 3)
        rrect(ctx, x + w - 58, y + 20, 30, 13, 4)
        fill(ctx, INK, ph)
    ix, iy = x + 12, y + BAR + 4
    L = layout(t)
    for k in KEYS:
        a0 = BUILD[k]
        if t < a0:
            continue
        ex, ey, ew, eh, ea = L[k]
        if ea < 0.02:
            continue
        po = back(seg(t, a0, a0 + 0.32))
        cx, cy = ix + ex + ew / 2, iy + ey + eh / 2
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(po, po)
        ctx.translate(-cx, -cy)
        ctx.push_group()
        draw_element(ctx, k, ix + ex, iy + ey, ew, eh, t)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(clamp(ea))
        ctx.restore()
    ctx.restore()
    rrect(ctx, x, y, w, h, 18 + 28 * ph)
    ctx.set_source_rgba(*INK, 1 - ph)
    ctx.set_line_width(4)
    ctx.stroke()
    # resize handle and width readout
    if 2.0 < t < 6.0:
        a = seg(t, 2.0, 2.3) * (1 - seg(t, 5.7, 6.0))
        on = 2.4 <= t <= 5.6
        hx, hy = x + w, 0
        rrect(ctx, hx - 8, hy - 34, 16, 68, 8)
        fill(ctx, BURG if on else WHITE, a)
        rrect(ctx, hx - 8, hy - 34, 16, 68, 8)
        ctx.set_source_rgba(*INK, a)
        ctx.set_line_width(3)
        ctx.stroke()
        if on or t > 5.6:
            lab = f'{px_label(w)} px'
            ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(18)
            tw = ctx.text_extents(lab)[4]
            pill(ctx, hx - tw / 2 - 14, y + h + 16, tw + 28, 34)
            fill(ctx, INK, a)
            ctx.move_to(hx - tw / 2, y + h + 39)
            ctx.set_source_rgba(*WHITE, a)
            ctx.show_text(lab)


def draw_phone_body(ctx, t):
    a = phone_amt(t)
    if a <= 0:
        return
    x, y, w, h = PHONE
    g = 1.1 - 0.1 * a
    ctx.save()
    ctx.translate(*PHONE_C)
    ctx.scale(g, g)
    ctx.translate(-PHONE_C[0], -PHONE_C[1])
    rrect(ctx, x + 14, y + 18, w, h, 70)
    fill(ctx, INK, 0.16 * a)
    for sx, sy, sh in ((x - 6, y + 170, 70), (x - 6, y + 260, 70), (x + w - 2, y + 210, 110)):
        rrect(ctx, sx, sy, 8, sh, 4)
        fill(ctx, INK, a)
    rrect(ctx, x, y, w, h, 70)
    fill(ctx, INK, a)
    rrect(ctx, x + 4, y + 4, w - 8, h - 8, 66)
    ctx.set_source_rgba(0.32, 0.31, 0.30, a)
    ctx.set_line_width(2)
    ctx.stroke()
    ctx.restore()


def draw_phone_front(ctx, t):
    a = phone_amt(t)
    if a <= 0:
        return
    x, y, w, h = PHONE
    pill(ctx, x + w / 2 - 58, y + 36, 116, 32)
    fill(ctx, INK, a)
    pill(ctx, x + w / 2 - 70, y + h - 22, 140, 7)
    fill(ctx, INK, 0.7 * a)
    # glass glare
    ctx.save()
    rrect(ctx, FL, -350, MW, 700, 46)
    ctx.clip()
    ctx.move_to(FL + MW * 0.55, -360)
    ctx.line_to(FL + MW * 0.85, -360)
    ctx.line_to(FL + MW * 0.25, 360)
    ctx.line_to(FL - MW * 0.05, 360)
    ctx.close_path()
    fill(ctx, WHITE, 0.10 * a)
    ctx.restore()


# ---------------------------------------------------------------- map
def proj0(lon, lat):
    k = 2600 / (57.8 * 0.79)
    return ((lon + 124.8) * 0.79 * k, (49.4 - lat) * k)


SAC0 = np.array(proj0(-121.5, 38.6))
OFF = np.array(PHONE_C) - SAC0


def proj(lon, lat):
    return np.array(proj0(lon, lat)) + OFF


US_POLY = np.array([proj(*p) for p in US], np.float32)
ORIGIN = np.array(PHONE_C, float)
MAP_C = (OFF[0] + 1300, OFF[1] + 690)
CITIES = [(-122.3, 47.6), (-118.2, 34.05), (-112.1, 33.4), (-111.9, 40.8), (-104.99, 39.7), (-96.8, 32.8),
          (-95.4, 29.8), (-94.6, 39.1), (-93.3, 44.98), (-90.2, 38.6), (-87.6, 41.9), (-86.8, 36.2),
          (-84.4, 33.7), (-80.8, 35.2), (-80.2, 25.8), (-77.0, 38.9), (-74.0, 40.7), (-71.06, 42.36)]
CITY_PTS = sorted([proj(*c) for c in CITIES], key=lambda c: np.linalg.norm(c - ORIGIN))
ARCS = []
for i, c in enumerate(CITY_PTS):
    d = np.linalg.norm(c - ORIGIN)
    mid = (ORIGIN + c) / 2 + np.array([0, -0.2 * d])
    t0 = 9.0 + i * 0.13
    ARCS.append(dict(path=Path([ORIGIN, mid, c], seed=2000 + i, n=28), c=c, t0=t0, t1=t0 + 0.5 + d / 5200,
                     kind=i % 2))
gx, gy = np.meshgrid(np.arange(OFF[0], OFF[0] + 2600, 29), np.arange(OFF[1], OFF[1] + 1400, 29))
pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
DOTS = pts[[cv2.pointPolygonTest(US_POLY, (float(x), float(y)), False) >= 0 for x, y in pts]]
_d0 = np.linalg.norm(DOTS - ORIGIN, axis=1)
RIPPLE_T0, RIPPLE_V = 8.05, 2400.0
DOT_T = RIPPLE_T0 + _d0 / RIPPLE_V
DOT_RED = np.where(_d0 < 170, RIPPLE_T0 + 0.3 + 0.6 * _d0 / 170, 1e9)
for a in ARCS:
    d = np.linalg.norm(DOTS - a['c'], axis=1)
    DOT_RED = np.minimum(DOT_RED, np.where(d < 175, a['t1'] + 0.8 * d / 175, 1e9))
OUTLINE = Path(np.vstack([np.linspace(US_POLY[i], US_POLY[(i + 1) % len(US_POLY)], 8, endpoint=False)
                          for i in range(len(US_POLY))] + [US_POLY[:1]]), seed=2100, smooth=False)
FLAKE = ['#..#..#', '.#.#.#.', '..###..', '#######', '..###..', '.#.#.#.', '#..#..#']


def draw_icon(ctx, cx, cy, size, alpha):
    rrect(ctx, cx - size / 2, cy - size / 2, size, size, size * 0.24)
    fill(ctx, BURG, alpha)
    u = size * 0.09
    for r, row in enumerate(FLAKE):
        for c, ch in enumerate(row):
            if ch == '#':
                ctx.rectangle(cx + (c - 3.5) * u, cy + (r - 3.5) * u, u, u)
    fill(ctx, WHITE, alpha)


def draw_device(ctx, x, y, kind, s):
    if s <= 0.01:
        return
    ctx.save()
    ctx.translate(x, y - 62 * s)
    ctx.scale(s, s)
    if kind == 0:  # laptop
        rrect(ctx, -30, -22, 60, 38, 5)
        fill(ctx, INK)
        ctx.rectangle(-24, -16, 48, 26)
        fill(ctx, BURG)
        ctx.move_to(-38, 16)
        ctx.line_to(38, 16)
        ctx.line_to(42, 24)
        ctx.line_to(-42, 24)
        ctx.close_path()
        fill(ctx, INK)
    else:  # phone
        rrect(ctx, -15, -26, 30, 52, 7)
        fill(ctx, INK)
        rrect(ctx, -11, -20, 22, 40, 3)
        fill(ctx, BURG)
    ctx.restore()


def draw_map(ctx, t, boil):
    if t < RIPPLE_T0 - 0.05:
        return
    # ripple that builds the map
    q = (t - RIPPLE_T0)
    if 0 < q < 1.4:
        r = q * RIPPLE_V
        ctx.arc(ORIGIN[0], ORIGIN[1], r, 0, 2 * math.pi)
        ctx.set_source_rgba(*BURG, 0.7 * (1 - q / 1.4))
        ctx.set_line_width(10)
        ctx.stroke()
    pencil(ctx, OUTLINE, boil, ease(seg(t, 8.3, 9.6)), 3.5, INK, amp=2.5, alpha=0.55)
    side = 17
    up = np.clip((t - DOT_T) / 0.3, 0, 1)
    red = t >= DOT_RED
    for col, mask, al in ((INK, ~red, 0.78), (BURG, red, 1.0)):
        for i in np.nonzero(mask & (up > 0))[0]:
            k = back(up[i]) * side
            x, y = DOTS[i]
            ctx.rectangle(x - k / 2, y - k / 2, k, k)
        fill(ctx, col, al)
    for a in ARCS:
        f = seg(t, a['t0'], a['t1'])
        if f <= 0:
            continue
        pos = ease(f)
        fade = 1 - 0.65 * seg(t, a['t1'], a['t1'] + 0.8)
        pencil(ctx, a['path'], boil, pos, 4.5, BURG, amp=3, alpha=fade)
        if f < 1:  # packet travelling along the arc
            px_, py_ = a['path'].at(pos)
            ctx.rectangle(px_ - 13, py_ - 13, 26, 26)
            fill(ctx, BURG)
            ctx.rectangle(px_ - 5, py_ - 5, 10, 10)
            fill(ctx, WHITE)
        else:
            x, y = a['c']
            q2 = seg(t, a['t1'], a['t1'] + 0.55)
            if q2 < 1:
                ctx.arc(x, y, 16 + 80 * ease_out(q2), 0, 2 * math.pi)
                ctx.set_source_rgba(*BURG, 1 - q2)
                ctx.set_line_width(6)
                ctx.stroke()
            k = 24 * back(seg(t, a['t1'], a['t1'] + 0.3))
            ctx.rectangle(x - k / 2, y - k / 2, k, k)
            fill(ctx, BURG)
            ctx.rectangle(x - k / 5, y - k / 5, k / 2.5, k / 2.5)
            fill(ctx, WHITE)
            draw_device(ctx, x, y, a['kind'], back(seg(t, a['t1'] + 0.08, a['t1'] + 0.45)))


# ---------------------------------------------------------------- camera, cursor
KEYS_CAM = [
    (0.0, 0, 10, 1.12), (2.4, 0, 10, 1.12), (4.0, -110, 0, 0.94), (5.6, -200, 0, 0.94),
    (6.6, -295, 0, 0.95), (7.35, -295, 0, 0.95), (8.4, MAP_C[0], MAP_C[1] - 20, 0.47), (14.0, MAP_C[0], MAP_C[1] - 20, 0.47),
]


def camera(t):
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(KEYS_CAM, KEYS_CAM[1:]):
        if t <= t1:
            p = ease(seg(t, t0, t1))
            return lerp(x0, x1, p), lerp(y0, y1, p), math.exp(lerp(math.log(z0), math.log(z1), p))
    return KEYS_CAM[-1][1:]


def w2s(pt, cam):
    cx, cy, z = cam
    return np.array([(pt[0] - cx) * z + W / 2, (pt[1] - cy) * z + H / 2])


def el_center(key, t):
    L = layout(t)
    ex, ey, ew, eh, _ = L[key]
    h = frame_h(t)
    return (FL + 12 + ex + ew * 0.6, -h / 2 + BAR + 4 + ey + eh * 0.6)


CLICKS = [BUILD['t0'] + 0.02, BUILD['c1'] + 0.02, 2.4, 7.18]


def cursor(t, cam):
    keys = [
        (0.0, ('s', (2000, 760))),
        (BUILD['t0'] - 0.05, ('f', lambda tt: el_center('t0', tt))),
        (BUILD['t0'] + 0.15, ('f', lambda tt: el_center('t0', tt))),
        (BUILD['c1'] - 0.05, ('f', lambda tt: el_center('c1', tt))),
        (BUILD['c1'] + 0.15, ('f', lambda tt: el_center('c1', tt))),
        (2.35, ('f', lambda tt: (FL + width(tt), 0))),
        (5.6, ('f', lambda tt: (FL + width(tt), 0))),
        (6.3, ('w', (FL + MW + 160, 160))),
        (7.1, ('f', lambda tt: el_center('cta', tt))),
        (7.4, ('f', lambda tt: el_center('cta', tt))),
        (8.2, ('s', (1500, 650))),
        (14.0, ('s', (1560, 690))),
    ]

    def pos(k, tt):
        kind, v = k
        if kind == 's':
            return np.array(v, float)
        if kind == 'w':
            return w2s(v, cam)
        return w2s(v(tt), cam)

    for (t0, k0), (t1, k1) in zip(keys, keys[1:]):
        if t <= t1:
            if k0[0] == 'f' and k1[0] == 'f' and k0[1] is not None and t0 >= 2.35 and t1 <= 5.6:
                return pos(k1, t)
            p = ease(seg(t, t0, t1))
            return pos(k0, t) + (pos(k1, t) - pos(k0, t)) * p
    return pos(keys[-1][1], t)


def draw_cursor(ctx, t, cam):
    a = 1 - seg(t, 7.6, 8.0)
    if a <= 0:
        return
    x, y = cursor(t, cam)
    press = any(c - 0.05 <= t <= c + 0.1 for c in CLICKS) or 2.4 <= t <= 5.6
    for c in CLICKS:
        q = seg(t, c - 0.02, c + 0.5)
        if 0 < q < 1:
            grow, shrink = ease_out(seg(q, 0, 0.22)), ease(seg(q, 0.55, 1))
            for inner, outer in (((14, -20), (14, -60)), ((34, -10), (40, -34)), ((45, -1), (76, -9))):
                ix, iy, ox, oy = x + inner[0], y + inner[1], x + outer[0], y + outer[1]
                ax, ay = lerp(ix, ox, shrink), lerp(iy, oy, shrink)
                bx, by = lerp(ix, ox, grow), lerp(iy, oy, grow)
                if math.hypot(bx - ax, by - ay) > 2:
                    ctx.move_to(ax, ay)
                    ctx.line_to(bx, by)
            ctx.set_source_rgba(*INK, a)
            ctx.set_line_width(5.5)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
    s = (0.84 if press else 1.0) * 2.1
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.move_to(0, 0)
    for px_, py_ in ((0, 26), (7, 20), (12, 31), (17, 29), (12, 18), (21, 18)):
        ctx.line_to(px_, py_)
    ctx.close_path()
    ctx.set_source_rgba(*WHITE, a)
    ctx.set_line_width(3.2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    fill(ctx, BURG, a)
    ctx.restore()


# ---------------------------------------------------------------- scene
def shrink(t):
    return 1 - 0.93 * ease(seg(t, 7.45, 8.05))


def draw_scene(ctx, t_real):
    boil = int(t_real * FPS) // 4
    t = t_real * SPEED
    cam = camera(t)
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(cam[2], cam[2])
    ctx.translate(-cam[0], -cam[1])
    draw_map(ctx, t, boil)
    s = shrink(t)
    icon_k = seg(t, 7.8, 8.0)
    if icon_k < 1:
        ctx.save()
        ctx.translate(*PHONE_C)
        ctx.scale(s, s)
        ctx.translate(-PHONE_C[0], -PHONE_C[1])
        ctx.push_group()
        draw_phone_body(ctx, t)
        draw_frame(ctx, t, boil)
        draw_phone_front(ctx, t)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1 - icon_k)
        ctx.restore()
    if icon_k > 0:
        pop = back(seg(t, 8.0, 8.3), 2.2)
        size = lerp(56, 96, pop)
        draw_icon(ctx, ORIGIN[0], ORIGIN[1], size, icon_k)
    ctx.restore()
    draw_cursor(ctx, t, cam)


GRAIN = None


def render(t, surf, ctx):
    global GRAIN
    if GRAIN is None:
        GRAIN = make_grain()
    layers, dark, light = GRAIN
    ctx.save()
    draw_scene(ctx, t)
    ctx.restore()
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
    img = cv2.cvtColor(a, cv2.COLOR_BGRA2RGB)
    pos, neg = layers[(int(t * FPS) // 3) % 4]
    img = cv2.subtract(cv2.add(img, pos), neg)
    img = cv2.subtract(img, dark)
    mask = (cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) < 110).astype(np.uint8)
    return cv2.add(img, light, mask=mask, dst=img.copy())


def main():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if sys.argv[1] == 'still':
        cv2.imwrite(sys.argv[3], cv2.cvtColor(render(float(sys.argv[2]), surf, ctx), cv2.COLOR_RGB2BGR))
        return
    out = sys.argv[2]
    tmp = out.replace('.mp4', '.part.mp4')
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17',
                           '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    first = render(0.0, surf, ctx).copy()
    fade0 = DUR - 0.6
    for i in range(N):
        t = i / FPS
        img = render(t, surf, ctx)
        if t > fade0:
            k = ease((t - fade0) / 0.6)
            img = cv2.addWeighted(img, 1 - k, first, k, 0)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() == 0:
        os.replace(tmp, out)


if __name__ == '__main__':
    main()
