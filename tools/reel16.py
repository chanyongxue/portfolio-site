"""Homepage reel, v6: Coop AI, cut like a product launch reel.

Hard cuts between short scenes on flat colour, each with a slow push-in:
  S1 feature list (big type)  S2 "Coop AI" typed and selected  S3 extreme close-up of the chat
  input being typed, pulling back to the real input card, send  S4 question bubble, Thinking...,
  agent steps one by one  S5 shimmer placeholder, answer streams with real sources
  S6 the chat squeezes from desktop to a phone  S7 nationwide rollout map.

Usage: python3 reel6.py still T out.png | python3 reel6.py video out.mp4
"""
import math
import os
import subprocess
import sys

import cairocffi as cairo
import cv2
import numpy as np

from reel import (INK, BURG, WHITE, US, Path, clamp, ease_out, fill, lerp, pencil, rrect, seg)
from reel import back as _back

W, H, FPS, DUR = 1920, 800, 30, 24.0
N = int(DUR * FPS)
PAPER = (0.937, 0.933, 0.913)
BLACK = (0.07, 0.066, 0.063)
DEEP = (0.17, 0.08, 0.36)         # deep Coop AI violet ground
PURPLE = (147 / 255, 74 / 255, 1.0)
LAV = (247 / 255, 243 / 255, 1.0)
LAV2 = (0.945, 0.915, 1.0)
LINE = (0.87, 0.87, 0.9)
GREYT = (0.45, 0.45, 0.5)
BURG = PURPLE                      # no burgundy: every accent is Coop AI purple
FONT = 'Golos Text'


def ease(x):
    x = clamp(x)
    return 16 * x ** 5 if x < 0.5 else 1 - (-2 * x + 2) ** 5 / 2


def back(x, s=2.2):
    v = _back(x, s)
    return v if abs(v) > 1e-4 else 0.0


def font(ctx, size, weight=400):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if weight >= 600 else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def say(ctx, s, x, y, color, alpha=1.0):
    ctx.move_to(x, y)
    ctx.set_source_rgba(*color, alpha)
    ctx.show_text(s)
    ctx.new_path()


def tw(ctx, s):
    return ctx.text_extents(s)[4]


def wrap(ctx, words, maxw):
    lines, cur = [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if cur and tw(ctx, trial) > maxw:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def fit(ctx, s, maxw):
    if tw(ctx, s) <= maxw:
        return s
    while s and tw(ctx, s + '…') > maxw:
        s = s[:-1]
    return s + '…'


def shadow_card(ctx, x, y, w, h, r, color=WHITE, alpha=1.0):
    for k, al in ((26, 0.05), (16, 0.06), (8, 0.07)):
        rrect(ctx, x, y + k * 0.6, w, h, r + k / 3)
        fill(ctx, (0, 0, 0), al * alpha)
    rrect(ctx, x, y, w, h, r)
    fill(ctx, color, alpha)
    rrect(ctx, x, y, w, h, r)
    ctx.set_source_rgba(0.86, 0.86, 0.89, alpha)
    ctx.set_line_width(1.5)
    ctx.stroke()


def sparkle(ctx, cx, cy, r, color, alpha=1.0):
    for rr, dx, dy in ((r, 0, 0), (r * 0.48, r * 1.3, -r * 1.2)):
        ctx.move_to(cx + dx, cy + dy - rr)
        for a in range(1, 8):
            ang = a * math.pi / 4
            q = rr if a % 2 == 0 else rr * 0.28
            ctx.line_to(cx + dx + q * math.sin(ang), cy + dy - q * math.cos(ang))
        ctx.close_path()
        fill(ctx, color, alpha)


def icon(ctx, name, cx, cy, s, color, alpha=1.0, lw=None):
    """Line icons in the Coop AI style. s is the icon's half size."""
    ctx.save()
    ctx.new_path()
    ctx.set_source_rgba(*color, alpha)
    ctx.set_line_width(lw or max(1.4, s * 0.17))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if name == 'globe':
        ctx.arc(cx, cy, s, 0, 2 * math.pi)
        ctx.move_to(cx - s, cy)
        ctx.line_to(cx + s, cy)
        ctx.stroke()
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(0.45, 1)
        ctx.arc(0, 0, s, 0, 2 * math.pi)
        ctx.restore()
        ctx.stroke()
    elif name == 'building':
        ctx.rectangle(cx - s * 0.75, cy - s, s * 1.5, s * 2)
        ctx.stroke()
        for r in range(3):
            for c in range(2):
                ctx.rectangle(cx - s * 0.4 + c * s * 0.55, cy - s * 0.68 + r * s * 0.5, s * 0.22, s * 0.2)
        ctx.fill()
    elif name == 'doc':
        ctx.move_to(cx - s * 0.7, cy - s)
        ctx.line_to(cx + s * 0.25, cy - s)
        ctx.line_to(cx + s * 0.7, cy - s * 0.55)
        ctx.line_to(cx + s * 0.7, cy + s)
        ctx.line_to(cx - s * 0.7, cy + s)
        ctx.close_path()
        ctx.stroke()
        for k in range(3):
            ctx.move_to(cx - s * 0.38, cy - s * 0.2 + k * s * 0.38)
            ctx.line_to(cx + s * 0.38, cy - s * 0.2 + k * s * 0.38)
        ctx.stroke()
    elif name == 'mic':
        rrect(ctx, cx - s * 0.32, cy - s, s * 0.64, s * 1.25, s * 0.32)
        ctx.stroke()
        ctx.arc(cx, cy - s * 0.1, s * 0.62, 0.15, math.pi - 0.15)
        ctx.stroke()
        ctx.move_to(cx, cy + s * 0.55)
        ctx.line_to(cx, cy + s)
        ctx.stroke()
    elif name == 'send':
        ctx.move_to(cx - s * 0.75, cy)
        ctx.line_to(cx + s * 0.7, cy)
        ctx.move_to(cx + s * 0.1, cy - s * 0.6)
        ctx.line_to(cx + s * 0.7, cy)
        ctx.line_to(cx + s * 0.1, cy + s * 0.6)
        ctx.stroke()
    elif name == 'lock':
        rrect(ctx, cx - s * 0.7, cy - s * 0.1, s * 1.4, s * 1.1, s * 0.2)
        ctx.stroke()
        ctx.arc(cx, cy - s * 0.15, s * 0.45, math.pi, 0)
        ctx.stroke()
    elif name == 'copy':
        rrect(ctx, cx - s * 0.75, cy - s * 0.35, s * 1.1, s * 1.1, s * 0.2)
        ctx.stroke()
        ctx.move_to(cx - s * 0.35, cy - s * 0.55)
        ctx.line_to(cx - s * 0.35, cy - s * 0.75)
        ctx.line_to(cx + s * 0.75, cy - s * 0.75)
        ctx.line_to(cx + s * 0.75, cy + s * 0.35)
        ctx.line_to(cx + s * 0.55, cy + s * 0.35)
        ctx.stroke()
    elif name in ('up', 'down'):
        if name == 'down':
            ctx.translate(cx, cy)
            ctx.scale(1, -1)
            ctx.translate(-cx, -cy)
        ctx.rectangle(cx - s * 0.85, cy - s * 0.05, s * 0.4, s * 0.9)
        ctx.stroke()
        ctx.move_to(cx - s * 0.45, cy - s * 0.05)
        ctx.line_to(cx - s * 0.1, cy - s * 0.8)
        ctx.curve_to(cx + s * 0.1, cy - s * 0.95, cx + s * 0.3, cy - s * 0.7, cx + s * 0.18, cy - s * 0.3)
        ctx.line_to(cx + s * 0.75, cy - s * 0.3)
        ctx.line_to(cx + s * 0.6, cy + s * 0.85)
        ctx.line_to(cx - s * 0.45, cy + s * 0.85)
        ctx.stroke()
    elif name == 'search':
        ctx.arc(cx - s * 0.15, cy - s * 0.15, s * 0.62, 0, 2 * math.pi)
        ctx.stroke()
        ctx.move_to(cx + s * 0.3, cy + s * 0.3)
        ctx.line_to(cx + s * 0.85, cy + s * 0.85)
        ctx.stroke()
    elif name == 'eye':
        ctx.move_to(cx - s, cy)
        ctx.curve_to(cx - s * 0.5, cy - s * 0.75, cx + s * 0.5, cy - s * 0.75, cx + s, cy)
        ctx.curve_to(cx + s * 0.5, cy + s * 0.75, cx - s * 0.5, cy + s * 0.75, cx - s, cy)
        ctx.stroke()
        ctx.arc(cx, cy, s * 0.28, 0, 2 * math.pi)
        ctx.fill()
    elif name == 'pen':
        ctx.move_to(cx - s * 0.8, cy + s * 0.8)
        ctx.line_to(cx - s * 0.65, cy + s * 0.25)
        ctx.line_to(cx + s * 0.45, cy - s * 0.85)
        ctx.line_to(cx + s * 0.85, cy - s * 0.45)
        ctx.line_to(cx - s * 0.25, cy + s * 0.65)
        ctx.close_path()
        ctx.stroke()
    elif name == 'check':
        ctx.move_to(cx - s * 0.7, cy)
        ctx.line_to(cx - s * 0.2, cy + s * 0.5)
        ctx.line_to(cx + s * 0.75, cy - s * 0.5)
        ctx.stroke()
    elif name == 'chev':
        ctx.move_to(cx - s * 0.35, cy - s * 0.7)
        ctx.line_to(cx + s * 0.35, cy)
        ctx.line_to(cx - s * 0.35, cy + s * 0.7)
        ctx.stroke()
    elif name == 'down_chev':
        ctx.move_to(cx - s * 0.6, cy - s * 0.25)
        ctx.line_to(cx, cy + s * 0.35)
        ctx.line_to(cx + s * 0.6, cy - s * 0.25)
        ctx.stroke()
    elif name in ('bookmark', 'bookmark_fill'):
        ctx.move_to(cx - s * 0.6, cy - s)
        ctx.line_to(cx + s * 0.6, cy - s)
        ctx.line_to(cx + s * 0.6, cy + s)
        ctx.line_to(cx, cy + s * 0.45)
        ctx.line_to(cx - s * 0.6, cy + s)
        ctx.close_path()
        if name == 'bookmark_fill':
            ctx.fill()
        else:
            ctx.stroke()
    elif name == 'info':
        ctx.arc(cx, cy, s, 0, 2 * math.pi)
        ctx.stroke()
        ctx.move_to(cx, cy - s * 0.05)
        ctx.line_to(cx, cy + s * 0.5)
        ctx.stroke()
        ctx.arc(cx, cy - s * 0.42, s * 0.11, 0, 2 * math.pi)
        ctx.fill()
    elif name == 'close':
        ctx.arc(cx, cy, s, 0, 2 * math.pi)
        ctx.stroke()
        ctx.move_to(cx - s * 0.4, cy - s * 0.4)
        ctx.line_to(cx + s * 0.4, cy + s * 0.4)
        ctx.move_to(cx + s * 0.4, cy - s * 0.4)
        ctx.line_to(cx - s * 0.4, cy + s * 0.4)
        ctx.stroke()
    ctx.restore()


# ---------------------------------------------------------------- real sidebar (from the Coop AI design)
_s = cv2.imread('/mnt/user-data/uploads/3fa8dcf0-1794111706691_image.png')[112:2300, 112:738]
_s = cv2.resize(_s, (313, 1094), interpolation=cv2.INTER_AREA)
_sa = np.ascontiguousarray(cv2.cvtColor(_s, cv2.COLOR_BGR2BGRA))
_sbuf = bytearray(_sa.tobytes())
SIDEBAR = cairo.ImageSurface.create_for_data(_sbuf, cairo.FORMAT_ARGB32, 313, 1094, 313 * 4)


# ---------------------------------------------------------------- avatar (a sample person from the Next Gen designs)
_p = cv2.imread('/home/claude/portfolio-site/public/images/work/next-gen-profile/next-gen-profile.webp')[180:415, 515:750]
_p = cv2.resize(_p, (240, 240), interpolation=cv2.INTER_AREA)
_pa = np.ascontiguousarray(cv2.cvtColor(_p, cv2.COLOR_BGR2BGRA))
_pbuf = bytearray(_pa.tobytes())
AVATAR = cairo.ImageSurface.create_for_data(_pbuf, cairo.FORMAT_ARGB32, 240, 240, 960)


def avatar(ctx, cx, cy, r, alpha=1.0):
    ctx.save()
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.clip()
    ctx.translate(cx - r, cy - r)
    ctx.scale(2 * r / 240, 2 * r / 240)
    ctx.set_source_surface(AVATAR, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


# ---------------------------------------------------------------- timeline
S1, S2, S3 = 0.0, 2.3, 3.5
T_OFF = S3                 # the video starts on the Coop AI window
SELECTED = 'VA Lenders Handbook'
Q = 'Veteran, 2 years active duty: how can they get a VA loan?'
T_ZOOM0, T_ZOOM1 = 3.9, 4.32
# the Agency Guidelines dropdown, shown in a close zoom
T_MENU_OPEN, T_SUB, T_PIN, T_INFO, T_MENU_CLOSE = 4.5, 5.1, 5.75, 6.2, 6.95
# then the input runs through loan scenarios, each with its own filter: (chip, selection, question)
SCEN = [(0, 'FHA Single Family Handbook', '580 credit score, 3.5% down: does this borrower qualify?'),
        (0, 'Fannie Mae Selling Guide', 'Self-employed 2 years, income down 15%: which year counts?'),
        (0, 'USDA Guidelines', 'Family of 4 earning $98K in Placer County: under the limit?'),
        (1, '2024 Department Processes', 'Rate lock expires Friday: how do I request an extension?')]
# only the first scenario types; the rest appear whole, long enough to read
SCEN_STEPS = [1.28, 0.8, 0.8, 0.8]
SCEN_START = [sum(SCEN_STEPS[:i]) for i in range(len(SCEN_STEPS))]
T_SCEN0 = T_MENU_CLOSE + 0.45
T_CHIP = T_SCEN0 - 0.05
T_TYPE0 = T_SCEN0 + sum(SCEN_STEPS)
T_TYPE1 = T_TYPE0 + 0.02
T_SEND = T_TYPE1 + 0.55
S4 = T_SEND + 0.2
S6 = S4 + 4.9
S5 = S6                      # (no separate questions scene)
S7 = S6 + 2.0              # the last ~0.55s of the phone scene is the hand-off to the map
DUR = S7 + 3.5
N = int(DUR * FPS)
ANSWER = ('A veteran can receive a VA loan by meeting eligibility criteria related to their length and '
          'character of service, obtaining a Certificate of Eligibility, and ensuring they meet credit and '
          'income standards.')
REFS = ['m26-7-chapter2-veterans-eligibility-and-entitlement (pg 2): Defines eligibility and entitlement for VA loans.',
        'm26-7-chapter2-veterans-eligibility-and-entitlement (pg 10): Outlines basic eligibility requirements.']
STEPS = [('search', 'Searching Agency Guidelines'), ('eye', 'Reading VA Lenders Handbook, chapter 2'),
         ('eye', 'Checking eligibility requirements'), ('pen', 'Writing an answer with sources')]
T_THINK = S4 + 0.35
T_STEP0, T_STEP_GAP = S4 + 0.85, 0.38
T_COLLAPSE = T_STEP0 + len(STEPS) * T_STEP_GAP + 0.15
T_SHIMMER0, T_ANS0, T_ANS1 = T_COLLAPSE + 0.15, T_COLLAPSE + 0.6, T_COLLAPSE + 1.6
T_REF = T_ANS1 + 0.05
T_CLICKREF = T_REF + 0.55
PHONE_C = (0, 0)
RIPPLE_T0 = S7 + 0.02
T_ARCS = RIPPLE_T0 + 0.45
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
    t0 = T_ARCS + i * 0.09
    ARCS.append(dict(path=Path([ORIGIN, mid, c], seed=2000 + i, n=90), c=c, t0=t0, t1=t0 + 0.3 + d / 7000,
                     kind=i % 2))
gx, gy = np.meshgrid(np.arange(OFF[0], OFF[0] + 2600, 29), np.arange(OFF[1], OFF[1] + 1400, 29))
pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
DOTS = pts[[cv2.pointPolygonTest(US_POLY, (float(x), float(y)), False) >= 0 for x, y in pts]]
_d0 = np.linalg.norm(DOTS - ORIGIN, axis=1)
RIPPLE_V = 3200.0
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


def smooth(ctx, path, frac, width, color, alpha=1.0):
    """A clean, anti-aliased stroke along a path, drawn up to frac of its length."""
    if frac <= 0:
        return
    q = path.wobbled(0, 0.0, frac)
    if len(q) < 2:
        return
    ctx.new_path()
    ctx.move_to(*q[0])
    for x, y in q[1:]:
        ctx.line_to(x, y)
    ctx.set_source_rgba(*color, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def draw_map(ctx, t, boil):
    if t < RIPPLE_T0 - 0.05:
        return
    # ripple that builds the map
    q = (t - RIPPLE_T0)
    if 0 < q < 1.0:
        r = q * RIPPLE_V
        ctx.arc(ORIGIN[0], ORIGIN[1], r, 0, 2 * math.pi)
        ctx.set_source_rgba(*BURG, 0.7 * (1 - q))
        ctx.set_line_width(10)
        ctx.stroke()
    smooth(ctx, OUTLINE, ease(seg(t, RIPPLE_T0 + 0.15, RIPPLE_T0 + 1.1)), 2.5, INK, 0.35)
    side = 17
    up = np.clip((t - DOT_T) / 0.3, 0, 1)
    red = t >= DOT_RED
    for col, mask, al in ((INK, ~red, 0.28), (BURG, red, 0.85)):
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
        smooth(ctx, a['path'], pos, 4, BURG, fade)
        if f < 1:  # packet travelling along the arc
            px_, py_ = a['path'].at(pos)
            ctx.arc(px_, py_, 13, 0, 2 * math.pi)
            fill(ctx, BURG)
            ctx.arc(px_, py_, 5, 0, 2 * math.pi)
            fill(ctx, WHITE)
        else:
            x, y = a['c']
            q2 = seg(t, a['t1'], a['t1'] + 0.4)
            if q2 < 1:
                ctx.arc(x, y, 16 + 80 * ease_out(q2), 0, 2 * math.pi)
                ctx.set_source_rgba(*BURG, 1 - q2)
                ctx.set_line_width(6)
                ctx.stroke()
            k = 22 * back(seg(t, a['t1'], a['t1'] + 0.3))
            if k > 0:
                ctx.arc(x, y, k + 7, 0, 2 * math.pi)
                fill(ctx, WHITE)
                ctx.arc(x, y, k, 0, 2 * math.pi)
                fill(ctx, BURG)



# ---------------------------------------------------------------- camera, cursor


# ---------------------------------------------------------------- xue* asterisk (from Courtney's logo)
import re as _re
XUE_STAR = [[(float(a), float(b)) for a, b in _re.findall(r'(-?[\d.]+) (-?[\d.]+)', sp)]
            for sp in "M546.75 47.75 L544.00 48.25 L540.50 50.00 L538.25 52.00 L536.00 55.75 L535.00 59.50 L534.75 68.75 L534.00 70.25 L534.75 71.75 L535.00 74.25 L534.25 75.00 L534.00 76.50 L531.50 75.25 L529.25 73.25 L528.25 73.00 L526.50 71.25 L526.25 70.25 L525.25 69.00 L522.75 68.00 L520.75 66.75 L520.25 66.00 L515.50 63.00 L511.50 61.00 L508.50 60.25 L505.25 60.25 L502.75 61.00 L500.50 62.00 L498.75 63.25 L496.50 65.75 L495.25 68.00 L494.50 71.00 L494.50 75.00 L496.00 79.25 L498.00 82.00 L501.00 85.00 L503.25 86.50 L504.50 89.00 L506.00 89.25 L511.25 94.75 L512.50 95.00 L515.50 98.00 L515.75 99.00 L519.00 102.25 L519.00 102.75 L518.25 103.75 L516.25 105.00 L515.25 106.50 L514.00 107.25 L513.00 108.50 L512.75 110.00 L511.75 111.00 L510.50 111.25 L508.75 113.00 L506.25 114.00 L505.25 115.00 L503.50 115.25 L502.50 116.00 L497.25 118.25 L495.00 120.00 L493.00 122.25 L491.25 125.50 L490.25 129.25 L490.25 131.50 L491.00 135.50 L493.50 140.00 L497.50 143.50 L500.25 144.75 L504.00 145.50 L506.25 145.50 L510.50 144.25 L513.00 144.25 L513.75 143.75 L515.50 143.50 L516.75 142.50 L517.50 141.25 L518.50 141.25 L519.50 140.50 L520.25 140.50 L521.00 141.00 L523.25 140.50 L524.50 139.75 L525.25 138.75 L529.00 137.00 L529.75 136.25 L531.50 136.50 L533.75 134.00 L534.25 134.00 L534.75 134.75 L534.25 136.50 L534.25 138.50 L533.75 139.50 L532.75 144.50 L533.00 150.25 L534.25 153.25 L536.50 156.50 L539.00 158.75 L543.25 160.75 L548.00 161.25 L551.25 160.75 L553.75 159.75 L558.00 156.75 L560.25 153.50 L560.75 151.75 L562.75 148.50 L562.75 147.25 L563.50 146.25 L563.50 145.00 L562.75 144.50 L563.25 141.75 L564.75 140.75 L565.25 139.00 L566.25 138.00 L567.75 138.25 L570.00 140.25 L572.00 141.00 L573.00 141.00 L574.00 140.50 L575.25 141.25 L576.50 141.25 L577.25 142.75 L578.50 143.50 L579.50 143.50 L581.00 144.25 L583.25 144.25 L584.25 144.75 L588.00 145.50 L590.25 145.50 L593.50 144.75 L596.50 143.50 L598.75 141.75 L601.75 138.00 L602.75 136.00 L603.00 134.25 L603.75 133.50 L603.75 127.75 L603.25 127.50 L602.75 125.75 L600.50 121.75 L597.75 119.00 L590.50 115.25 L588.50 115.00 L587.50 114.00 L585.25 113.00 L583.50 111.25 L581.75 110.75 L580.00 107.50 L576.50 104.00 L575.00 103.00 L575.00 102.00 L578.25 99.00 L578.50 97.75 L581.00 95.50 L583.25 94.25 L587.50 89.50 L589.25 89.00 L590.00 88.00 L590.00 87.25 L591.25 86.00 L592.25 85.75 L597.75 79.50 L599.25 75.75 L599.50 71.25 L598.75 68.25 L597.00 65.25 L594.50 62.75 L591.25 61.00 L588.50 60.25 L585.25 60.25 L582.25 61.00 L578.75 62.75 L574.50 65.75 L573.75 65.75 L572.75 67.00 L570.25 68.50 L569.25 68.50 L568.25 69.50 L567.25 71.50 L565.50 73.00 L564.50 73.50 L563.50 73.50 L562.75 72.75 L562.75 71.50 L562.00 70.00 L561.75 68.00 L562.25 66.25 L560.75 65.00 L561.00 63.75 L560.75 59.00 L559.50 55.25 L558.50 53.50 L556.50 51.00 L551.75 48.25Z".split('M') if sp.strip()]
_xs = [p[0] for sp in XUE_STAR for p in sp]
_ys = [p[1] for sp in XUE_STAR for p in sp]
STAR_C = ((min(_xs) + max(_xs)) / 2, (min(_ys) + max(_ys)) / 2)
STAR_H = max(_ys) - min(_ys)


def draw_icon(ctx, cx, cy, size, alpha, spin=0.0):
    """The logo's asterisk in Coop AI purple, sized by height."""
    if size <= 0.5:
        return
    k = size / STAR_H
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(spin)
    ctx.scale(k, k)
    ctx.translate(-STAR_C[0], -STAR_C[1])
    ctx.new_path()
    for sp in XUE_STAR:
        ctx.move_to(*sp[0])
        for p in sp[1:]:
            ctx.line_to(*p)
        ctx.close_path()
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.set_source_rgba(*PURPLE, alpha)
    ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- scenes
def push(ctx, t, t0, t1, cx=W / 2, cy=H / 2, amt=0.045):
    """The slow push-in every scene has."""
    k = 1 + amt * clamp((t - t0) / (t1 - t0))
    ctx.translate(cx, cy)
    ctx.scale(k, k)
    ctx.translate(-cx, -cy)


FEATURES = ['Pick the guidelines to search', 'Ask in plain English', 'Get answers with sources',
            'Built for loan officers']


def scene_list(ctx, t):
    ctx.set_source_rgb(*BLACK)
    ctx.paint()
    push(ctx, t, S1, S2)
    font(ctx, 72)
    step = 0.5
    k = (t - S1 - 0.15) / step
    i = int(clamp(k, 0, len(FEATURES) - 1))
    frac = ease(clamp((k - i) / 0.35)) if k >= 0 else 0
    pos = i + (frac if i < len(FEATURES) - 1 and k - i > 0 else 0)
    pos = min(pos, len(FEATURES) - 1)
    for j, s in enumerate(FEATURES):
        y = H / 2 + 26 + (j - pos) * 112
        d = abs(j - pos)
        a = 1 - 0.68 * clamp(d)
        if d < 2.5:
            say(ctx, s, 150, y, WHITE, a * (1 - 0.6 * clamp(d - 1)))
    # chevron beside the active line
    icon(ctx, 'chev', 112, H / 2 + 2, 16, WHITE, lw=5)


def scene_logo(ctx, t):
    ctx.set_source_rgb(*BLACK)
    ctx.paint()
    push(ctx, t, S2, S3)
    font(ctx, 150, 600)
    word = 'Coop AI'
    n = int(clamp((t - S2 - 0.08) / 0.38) * len(word))
    full = tw(ctx, word)
    x0, y0 = W / 2 - full / 2, H / 2 + 52
    sel = seg(t, S2 + 0.62, S2 + 0.72)
    swap = ease(seg(t, S2 + 0.86, S2 + 1.05))
    if sel > 0 and swap < 1:
        e = ctx.text_extents(word)
        bx, by, bw, bh = x0 - 10, y0 + e[1] - 12, full + 20, e[3] + 24
        a = 1 - swap
        ctx.rectangle(bx, by, bw * sel, bh)
        fill(ctx, BURG, a)
        for hx, hy in ((bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh)):
            ctx.rectangle(hx - 7, hy - 7, 14, 14)
            fill(ctx, WHITE, a * sel)
            ctx.rectangle(hx - 7, hy - 7, 14, 14)
            ctx.set_source_rgba(*BURG, a * sel)
            ctx.set_line_width(3)
            ctx.stroke()
    if swap < 1:
        ctx.save()
        cx = W / 2
        ctx.translate(cx, H / 2)
        ctx.scale(1 - 0.85 * swap, 1 - 0.85 * swap)
        ctx.translate(-cx, -H / 2)
        say(ctx, word[:n], x0, y0, WHITE, 1 - swap)
        if sel <= 0 and (n < len(word) or int(t * 4) % 2 == 0):
            ctx.rectangle(x0 + tw(ctx, word[:n]) + 6, y0 - 108, 6, 128)
            fill(ctx, BURG)
        ctx.restore()
    if swap > 0:
        s = back(swap)
        sparkle(ctx, W / 2 - 20, H / 2, 70 * s, WHITE)


# --- the Coop AI window and input card (window coordinates, centre 0,0)
CARD_W, CARD_H = 940, 150
WIN = (-760, -430, 1520, 860)
SB_W = 300
IN_C = (SB_W / 2, 40)          # input card centre


def draw_input_card(ctx, t, typed, ready, chip_on=True, ox=0, oy=0, w=CARD_W, foot_a=1.0, sel=None, pop=None, hl=False,
                    flip=None):
    x, y, h = ox - w / 2, oy - CARD_H / 2, CARD_H
    shadow_card(ctx, x, y, w, h, 22)
    rrect(ctx, x, y, w, h, 22)
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(2)
    ctx.stroke()
    font(ctx, 26)
    if flip and flip['p'] < 1:
        p_ = flip['p']
        ctx.save()
        ctx.rectangle(x + 20, y + 18, w - 40, 46)
        ctx.clip()
        if flip['prev_typed']:
            say(ctx, fit(ctx, flip['prev_typed'], w - 60), x + 30, y + 52 - 42 * p_, INK, 1 - p_)
        say(ctx, fit(ctx, typed, w - 60), x + 30, y + 52 + 42 * (1 - p_), INK, p_)
        ctx.restore()
    elif typed:
        if hl:
            ctx.rectangle(x + 28, y + 30, min(tw(ctx, typed), w - 60) + 4, 30)
            fill(ctx, LAV2)
        say(ctx, fit(ctx, typed, w - 60), x + 30, y + 52, INK)
        if not hl and (int(t * 4) % 2 == 0 or not ready):
            ctx.rectangle(x + 32 + min(tw(ctx, typed), w - 60), y + 28, 2.6, 32)
            fill(ctx, PURPLE)
    elif not chip_on:
        icon(ctx, 'lock', x + 40, y + 42, 11, GREYT)
        say(ctx, 'Select a guideline before entering your question', x + 62, y + 52, GREYT)
    else:
        say(ctx, 'Ask a question', x + 30, y + 52, GREYT)
    cy = y + h - 62
    cx = x + 24
    pos = {}
    if sel is None:
        sel = {0: SELECTED} if chip_on else {}
    for i, (lab, ic) in enumerate((('Agency Guidelines', 'globe'), ('Internal Collections', 'building'))):
        on = i in sel
        default = lab
        lab = sel.get(i, default)
        font(ctx, 19, 600)
        cw = tw(ctx, lab) + 100
        prev_lab = flip['prev_sel'].get(i, default) if flip else lab
        fp = flip['p'] if (flip and prev_lab != lab) else 1.0
        if fp < 1:
            cw = lerp(tw(ctx, prev_lab) + 100, cw, fp)
        k = back(pop[1]) if (pop and pop[0] == i) else 1.0
        ctx.save()
        ctx.translate(cx + cw / 2, cy + 23)
        ctx.scale(max(k, 1e-3), max(k, 1e-3))
        ctx.translate(-(cx + cw / 2), -(cy + 23))
        rrect(ctx, cx, cy, cw, 46, 10)
        fill(ctx, LAV2 if on else WHITE)
        rrect(ctx, cx, cy, cw, 46, 10)
        ctx.set_source_rgb(*PURPLE)
        ctx.set_line_width(2.6 if on else 1.8)
        ctx.stroke()
        icon(ctx, ic, cx + 26, cy + 23, 10, PURPLE)
        if fp < 1:
            ctx.save()
            ctx.rectangle(cx + 40, cy + 2, cw - 70, 42)
            ctx.clip()
            say(ctx, prev_lab, cx + 46, cy + 30 - 30 * fp, PURPLE, 1 - fp)
            say(ctx, lab, cx + 46, cy + 30 + 30 * (1 - fp), PURPLE, fp)
            ctx.restore()
        else:
            say(ctx, lab, cx + 46, cy + 30, PURPLE)
        icon(ctx, 'down_chev', cx + cw - 24, cy + 23, 8, PURPLE, lw=2.2)
        ctx.restore()
        pos[i] = (cx + min(cw * 0.45, 120), cy + 23)
        cx += cw + 12
    for j, on in ((0, False), (1, ready)):
        ccx, ccy = x + w - 96 + j * 54, cy + 23
        ctx.arc(ccx, ccy, 23, 0, 2 * math.pi)
        fill(ctx, PURPLE if on else (0.95, 0.95, 0.96))
        icon(ctx, 'send' if j else 'mic', ccx, ccy, 11, WHITE if on else GREYT, lw=2.3)
        pos['send' if j else 'mic'] = (ccx, ccy)
    pos['park'] = (x + w - 230, cy + 30)
    font(ctx, 15)
    foot = 'Coop AI Assistant is currently in beta and can make mistakes. Check important information.'
    say(ctx, foot, ox - tw(ctx, foot) / 2, y + h + 34, GREYT, foot_a)
    return pos


# Agency Guidelines dropdown (mock options), built like the nested collections menu
MENU_MAIN = ['FHA', 'VA', 'Fannie Mae', 'Freddie Mac', 'USDA']
MENU_SUB = ['VA Lenders Handbook', 'VA Circulars', 'Funding Fee Tables']
HOV = 1                      # the hovered row (VA)
MW_, SW_, ROW = 260, 330, 44


def menu_geom(chip):
    left, top = chip[0] - 110, chip[1] + 34
    sub_left, sub_top = left + MW_ + 8, top + 8 + HOV * ROW - 8
    row = lambda i: top + 8 + i * ROW + ROW / 2
    srow = lambda i: sub_top + 8 + i * ROW + ROW / 2
    return dict(left=left, top=top, sub_left=sub_left, sub_top=sub_top, row=row, srow=srow,
                h=8 + len(MENU_MAIN) * ROW + 17 + ROW + 8, sh=8 + 3 * ROW + 8)


def menu_points(chip):
    g = menu_geom(chip)
    return {'row1': (g['left'] + 80, g['row'](HOV)),
            'pin': (g['sub_left'] + SW_ - 58, g['srow'](1)),
            'info': (g['sub_left'] + SW_ - 28, g['srow'](2)),
            'sel': (g['sub_left'] + 150, g['srow'](0)),
            'menu_c': ((g['left'] + g['sub_left'] + SW_) / 2, (chip[1] - 30 + g['top'] + g['h']) / 2)}


def draw_menu(ctx, t, chip):
    open_ = back(seg(t, T_MENU_OPEN, T_MENU_OPEN + 0.22)) * (1 - ease(seg(t, T_MENU_CLOSE, T_MENU_CLOSE + 0.15)))
    if open_ <= 0.01:
        return
    g = menu_geom(chip)
    L, T = g['left'], g['top']
    ctx.save()
    ctx.translate(L, T)
    ctx.scale(1, max(open_, 0.02))
    ctx.translate(-L, -T)
    shadow_card(ctx, L, T, MW_, g['h'], 14)
    for i, lab in enumerate(MENU_MAIN):
        y = g['row'](i)
        if i == HOV and t >= T_SUB - 0.06:
            rrect(ctx, L + 6, y - ROW / 2 + 2, MW_ - 12, ROW - 4, 8)
            fill(ctx, (0.95, 0.95, 0.96))
        font(ctx, 17)
        say(ctx, fit(ctx, lab, MW_ - 70), L + 20, y + 6, INK)
        icon(ctx, 'chev', L + MW_ - 26, y, 7, INK, lw=1.8)
    dy = g['row'](len(MENU_MAIN) - 1) + ROW / 2 + 8
    ctx.rectangle(L + 12, dy, MW_ - 24, 1.2)
    fill(ctx, LINE)
    font(ctx, 17)
    say(ctx, 'Explore All Guidelines', L + 20, dy + 8 + ROW / 2 + 6, INK)
    ctx.restore()
    # nested list for the hovered collection
    sub = ease_out(seg(t, T_SUB, T_SUB + 0.22)) * (1 - ease(seg(t, T_MENU_CLOSE, T_MENU_CLOSE + 0.12)))
    if sub > 0.01:
        SL, ST = g['sub_left'] - 12 * (1 - sub), g['sub_top']
        ctx.push_group()
        shadow_card(ctx, SL, ST, SW_, g['sh'], 14)
        for i, lab in enumerate(MENU_SUB):
            y = g['srow'](i)
            hov = ((i == 1 and T_PIN - 0.1 <= t < T_INFO - 0.2) or (i == 2 and T_INFO - 0.1 <= t < T_INFO + 0.5)
                   or (i == 0 and t >= T_INFO + 0.5))
            if hov:
                rrect(ctx, SL + 6, y - ROW / 2 + 2, SW_ - 12, ROW - 4, 8)
                fill(ctx, LAV2 if (i == 0 and t >= T_MENU_CLOSE - 0.05) else (0.95, 0.95, 0.96))
            font(ctx, 17)
            say(ctx, fit(ctx, lab, SW_ - 100), SL + 20, y + 6, INK)
            bx = SL + SW_ - 58
            if i == 1 and t >= T_PIN:
                p = back(seg(t, T_PIN, T_PIN + 0.2))
                ctx.arc(bx, y, 15 * p, 0, 2 * math.pi)
                fill(ctx, INK)
                icon(ctx, 'bookmark_fill', bx, y, 6.5 * p, WHITE)
            else:
                icon(ctx, 'bookmark', bx, y, 7.5, INK, lw=1.8)
            icon(ctx, 'info', SL + SW_ - 28, y, 8.5, INK, lw=1.7)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(sub)
        # "Updated on" tooltip under the info icon
        tip = ease_out(seg(t, T_INFO + 0.05, T_INFO + 0.22)) * (1 - ease(seg(t, T_INFO + 0.45, T_INFO + 0.55)))
        if tip > 0.01:
            ix, iy = SL + SW_ - 28, g['srow'](2) + 24
            font(ctx, 15, 600)
            lab = 'Updated on 12/06/25'
            w_ = tw(ctx, lab) + 26
            rrect(ctx, ix - w_ / 2, iy + 6 * (1 - tip), w_, 34, 8)
            fill(ctx, (0.1, 0.1, 0.12), tip)
            say(ctx, lab, ix - w_ / 2 + 13, iy + 23 + 6 * (1 - tip), WHITE, tip)


def draw_window(ctx, t, typed, ready, chip_on, sel=None, hl=False, flip=None):
    x, y, w, h = WIN
    shadow_card(ctx, x, y, w, h, 28)
    ctx.save()
    rrect(ctx, x, y, w, h, 28)
    ctx.clip()
    ctx.set_source_rgb(0.965, 0.968, 0.98)
    ctx.rectangle(x, y, SB_W, h)
    ctx.fill()
    k = SB_W / SIDEBAR.get_width()
    ctx.save()
    ctx.translate(x, y + 6)
    ctx.scale(k, k)
    ctx.set_source_surface(SIDEBAR, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    ctx.restore()
    ctx.rectangle(x + SB_W - 1, y, 1.5, h)
    fill(ctx, LINE)
    ctx.restore()
    icon(ctx, 'close', x + w - 44, y + 44, 13, INK, lw=2)
    # empty-state title
    font(ctx, 38, 600)
    title = 'Select a guideline or collection'
    t_w = tw(ctx, title)
    tx = IN_C[0] - t_w / 2 + 22
    say(ctx, title, tx, IN_C[1] - 128, INK)
    sparkle(ctx, tx - 34, IN_C[1] - 142, 13, INK)
    fa = 1 - seg(t, T_MENU_OPEN, T_MENU_OPEN + 0.15) * (1 - seg(t, T_MENU_CLOSE, T_MENU_CLOSE + 0.25))
    pos = draw_input_card(ctx, t, typed, ready, chip_on, IN_C[0], IN_C[1], foot_a=fa, sel=sel, hl=hl, flip=flip)
    draw_menu(ctx, t, pos[0])
    pos.update(menu_points(pos[0]))
    return pos


def _menu_centre():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10)
    c = cairo.Context(surf)
    pos = draw_input_card(c, 0, '', False, False, IN_C[0], IN_C[1])
    return menu_points(pos[0])['menu_c']


MENU_C = _menu_centre()


def scene_input(ctx, t):
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    sel, hl, flip = None, False, None
    FLIP = 0.24
    if T_SCEN0 <= t < T_TYPE0:
        # a loan officer running through scenarios: filter swaps, question types, select-all, next
        u = t - T_SCEN0
        i = max(k for k in range(len(SCEN)) if SCEN_START[k] <= u)
        local = u - SCEN_START[i]
        chip, label, q = SCEN[i]
        sel = {chip: label}
        n = int(clamp((local - 0.08) / (len(q) * 0.016)) * len(q)) if i == 0 else len(q)
        typed = q[:n]
        ready = n == len(q)
        if local < FLIP:
            prev = SCEN[i - 1] if i > 0 else (0, SELECTED, '')
            flip = dict(p=ease_out(local / FLIP), prev_typed=prev[2] if i > 0 else '', prev_sel={prev[0]: prev[1]})
            if i == 0:
                flip['prev_typed'] = ''
    else:
        typed = Q
        ready = t >= T_TYPE1
        local = t - T_TYPE0
        if 0 <= local < FLIP:
            prev = SCEN[-1]
            flip = dict(p=ease_out(local / FLIP), prev_typed=prev[2], prev_sel={prev[0]: prev[1]})
        if t < T_TYPE0:
            typed = ''
    p = ease(seg(t, T_ZOOM0, T_ZOOM1))
    z = math.exp(lerp(math.log(0.86), math.log(1.78), p)) * (1 + 0.02 * seg(t, T_ZOOM1, S4))
    cx, cy = lerp(0, IN_C[0], p), lerp(0, IN_C[1] + 6, p)
    m = ease(seg(t, T_MENU_OPEN + 0.05, T_MENU_OPEN + 0.5)) * (1 - ease(seg(t, T_MENU_CLOSE, T_MENU_CLOSE + 0.45)))
    if m > 0:
        mc = MENU_C
        z = math.exp(lerp(math.log(z), math.log(2.05), m))
        cx, cy = lerp(cx, mc[0], m), lerp(cy, mc[1], m)
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-cx, -cy)
    pos = draw_window(ctx, t, typed, ready, t >= T_MENU_CLOSE, sel=sel, hl=hl, flip=flip)
    ctx.restore()
    to_s = lambda pt: ((pt[0] - cx) * z + W / 2, (pt[1] - cy) * z + H / 2)
    return {k: to_s(v) for k, v in pos.items()}


def scene_variety(ctx, t):
    """The input cycles through other questions, each with a different filter applied."""
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    z = 1.62 * (1 + 0.03 * clamp((t - S5) / (S6 - S5)))
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-CARD_W / 2 + 470, -10)
    u = t - S5 - 0.12
    i = int(clamp(u / V_STEP, 0, len(VARIETY) - 1))
    local = u - i * V_STEP
    chip, label, q = VARIETY[i]
    typing = clamp((local - 0.18) / (len(q) * 0.017))
    clear = seg(local, V_STEP - 0.12, V_STEP)
    shown = q[:int(typing * len(q))]
    ready = typing >= 1
    pop = (chip, seg(local, 0, 0.22)) if local < 0.22 and u >= 0 else None
    ctx.push_group()
    draw_input_card(ctx, t, shown if clear < 1 else '', ready and clear == 0, True, 0, 0, sel={chip: label}, pop=pop)
    ctx.pop_group_to_source()
    ctx.paint()
    ctx.restore()


def answer_layout(ctx, colx, colw):
    font(ctx, 24)
    lines = wrap(ctx, ANSWER.split(), colw - 56)
    return lines


CHAT_Z = 1.45


def chat_cy(t):
    return lerp(250, 300, ease(seg(t, T_COLLAPSE, T_ANS0)))


def chat_to_screen(pt, t):
    k = CHAT_Z * (1 + 0.04 * clamp((t - S4) / (S5 - S4)))
    return ((pt[0] - W / 2) * k + W / 2, (pt[1] - chat_cy(t)) * k + H / 2)


def scene_chat(ctx, t):
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    k = CHAT_Z * (1 + 0.04 * clamp((t - S4) / (S5 - S4)))
    ctx.translate(W / 2, H / 2)
    ctx.scale(k, k)
    ctx.translate(-W / 2, -chat_cy(t))
    colx, colw = W / 2 - 520, 1040
    # question bubble with avatar
    up = back(seg(t, S4 + 0.02, S4 + 0.3))
    font(ctx, 26)
    qw = tw(ctx, Q) + 50
    bx, by = colx + colw - qw - 70, 52
    if up > 0:
        ctx.save()
        ctx.translate(bx + qw, by + 64)
        ctx.scale(max(up, 1e-3), max(up, 1e-3))
        ctx.translate(-(bx + qw), -(by + 64))
        rrect(ctx, bx, by, qw, 64, 20)
        fill(ctx, PURPLE)
        say(ctx, Q, bx + 25, by + 41, WHITE)
        avatar(ctx, colx + colw - 28, by + 40, 28)
        ctx.restore()
    top = 150
    # thinking -> steps -> collapsed summary
    if T_THINK <= t < T_COLLAPSE + 0.25:
        grow = ease(seg(t, T_STEP0 - 0.15, T_STEP0 + 0.1))
        nsteps = sum(1 for i in range(len(STEPS)) if t >= T_STEP0 + i * T_STEP_GAP)
        collapse = ease(seg(t, T_COLLAPSE, T_COLLAPSE + 0.22))
        ch_full = 40 + max(1, nsteps) * 62
        ch = lerp(lerp(76, ch_full, grow), 64, collapse)
        cw = lerp(lerp(340, 720, grow), 440, collapse)
        pop = back(seg(t, T_THINK, T_THINK + 0.25))
        ctx.save()
        ctx.translate(colx, top)
        ctx.scale(max(pop, 1e-3), max(pop, 1e-3))
        ctx.translate(-colx, -top)
        shadow_card(ctx, colx, top, cw, ch, 24)
        ctx.save()
        rrect(ctx, colx, top, cw, ch, 24)
        ctx.clip()
        if grow < 1 and collapse == 0:
            a = 1 - grow
            rrect(ctx, colx + 26, top + 22, 32, 32, 8)
            fill(ctx, PURPLE, a)
            ctx.save()
            ctx.translate(colx + 42, top + 38)
            ctx.rotate(t * 5)
            sparkle(ctx, 0, 0, 9, WHITE, a)
            ctx.restore()
            font(ctx, 26)
            dots = '.' * (1 + int(t * 6) % 3)
            say(ctx, 'Thinking' + dots, colx + 74, top + 47, INK, a)
        if grow > 0 and collapse < 1:
            for i, (ic, lab) in enumerate(STEPS):
                ts = T_STEP0 + i * T_STEP_GAP
                if t < ts:
                    continue
                q = ease_out(seg(t, ts, ts + 0.2))
                y = top + 30 + i * 62 + (1 - q) * 18
                a = q * (1 - collapse)
                live = t < ts + T_STEP_GAP and i < len(STEPS)
                col = INK if not live else lerp(0.45, 0.1, 0.5 + 0.5 * math.sin(t * 12))
                col = (col, col, col) if live else INK
                icon(ctx, ic, colx + 44, y + 19, 13, GREYT, a, lw=2.4)
                font(ctx, 26)
                say(ctx, lab, colx + 76, y + 28, col, a)
        if collapse > 0:
            font(ctx, 22)
            icon(ctx, 'check', colx + 40, top + 32, 11, PURPLE, collapse, lw=3)
            say(ctx, 'Searched 2 guideline sources', colx + 66, top + 40, GREYT, collapse)
        ctx.restore()
        ctx.restore()
    elif t >= T_COLLAPSE + 0.25:
        shadow_card(ctx, colx, top, 440, 64, 24)
        font(ctx, 22)
        icon(ctx, 'check', colx + 40, top + 32, 11, PURPLE, lw=3)
        say(ctx, 'Searched 2 guideline sources', colx + 66, top + 40, GREYT)
    # shimmer placeholder, then the answer with its sources
    ay = top + 92
    aw = 980
    lines = answer_layout(ctx, colx, aw)
    ah = 34 + len(lines) * 36 + 16 + 2 * 54
    if T_SHIMMER0 <= t < T_ANS0 + 0.1:
        a = seg(t, T_SHIMMER0, T_SHIMMER0 + 0.12) * (1 - seg(t, T_ANS0, T_ANS0 + 0.1))
        font(ctx, 20, 600)
        sparkle(ctx, colx + 14, ay - 6, 8, PURPLE, a)
        say(ctx, 'Answer', colx + 34, ay + 1, PURPLE, a)
        ctx.save()
        rrect(ctx, colx, ay + 16, aw, ah - 16, 20)
        ctx.clip()
        sx = colx - 400 + ((t - T_SHIMMER0) / 0.5 % 1) * (aw + 800)
        grad = cairo.LinearGradient(sx - 300, 0, sx + 300, 0)
        grad.add_color_stop_rgba(0, *LAV, 0)
        grad.add_color_stop_rgba(0.5, *PURPLE, 0.35 * a)
        grad.add_color_stop_rgba(1, *LAV, 0)
        ctx.set_source(grad)
        ctx.paint()
        ctx.restore()
        ctx.set_dash([12, 9])
        rrect(ctx, colx, ay + 16, aw, ah - 16, 20)
        ctx.set_source_rgba(*PURPLE, a)
        ctx.set_line_width(2.5)
        ctx.stroke()
        ctx.set_dash([])
    if t >= T_ANS0:
        pop = back(seg(t, T_ANS0, T_ANS0 + 0.25))
        ctx.save()
        ctx.translate(colx, ay)
        ctx.scale(max(pop, 1e-3), max(pop, 1e-3))
        ctx.translate(-colx, -ay)
        rrect(ctx, colx, ay, aw, ah, 20)
        fill(ctx, LAV)
        font(ctx, 24)
        words = ANSWER.split()
        n = int(clamp((t - T_ANS0) / (T_ANS1 - T_ANS0)) * len(words))
        left = n
        for i, l in enumerate(lines):
            lw_ = l.split()
            if left <= 0:
                break
            say(ctx, ' '.join(lw_[:left]), colx + 28, ay + 46 + i * 36, INK)
            left -= len(lw_)
        ry = ay + 34 + len(lines) * 36 + 10
        for i in range(2):
            r = back(seg(t, T_REF + i * 0.13, T_REF + 0.25 + i * 0.13))
            if r <= 0:
                continue
            clicked = i == 0 and t >= T_CLICKREF
            ctx.save()
            ctx.translate(colx + 28, ry + 22)
            ctx.scale(max(r, 1e-3), max(r, 1e-3))
            ctx.translate(-(colx + 28), -(ry + 22))
            rrect(ctx, colx + 28, ry, aw - 56, 44, 10)
            fill(ctx, LAV2 if clicked else WHITE)
            if clicked:
                rrect(ctx, colx + 28, ry, aw - 56, 44, 10)
                ctx.set_source_rgb(*PURPLE)
                ctx.set_line_width(2.4)
                ctx.stroke()
            icon(ctx, 'doc', colx + 50, ry + 22, 10, GREYT, lw=1.8)
            font(ctx, 14, 600)
            s_ = fit(ctx, REFS[i], aw - 110)
            say(ctx, s_, colx + 70, ry + 27, INK)
            ctx.rectangle(colx + 70, ry + 30, tw(ctx, s_), 1.3)
            fill(ctx, INK)
            ctx.restore()
            ry += 54
        ctx.restore()
        fb = back(seg(t, T_REF + 0.3, T_REF + 0.5))
        if fb > 0:
            for i, nm in enumerate(('copy', 'up', 'down')):
                fx_, fy_ = colx + 20 + i * 46, ay + ah + 30
                ctx.arc(fx_, fy_, 18 * fb, 0, 2 * math.pi)
                ctx.set_source_rgb(*PURPLE)
                ctx.set_line_width(1.8)
                ctx.stroke()
                icon(ctx, nm, fx_, fy_, 8 * fb, PURPLE, lw=1.7)
    return (colx + 28 + 260, ay + 34 + len(lines) * 36 + 10 + 22)


def chat_ui(ctx, t, x, y, w, h):
    """The finished conversation at any width (reflows), used for the desktop-to-phone squeeze."""
    ctx.save()
    rrect(ctx, x, y, w, h, 22)
    ctx.clip()
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    pad = 18 if w < 600 else 28
    font(ctx, 15)
    qw = min(tw(ctx, Q) + 30, w - 2 * pad)
    qlines = wrap(ctx, Q.split(), qw - 30)
    qh = len(qlines) * 21 + 20
    rrect(ctx, x + w - pad - qw, y + 60, qw, qh, 12)
    fill(ctx, PURPLE)
    for i, l in enumerate(qlines):
        say(ctx, l, x + w - pad - qw + 15, y + 85 + i * 21, WHITE)
    ay = y + 60 + qh + 16
    aw = min(w - 2 * pad, 620)
    lines = wrap(ctx, ANSWER.split(), aw - 30)
    font(ctx, 11, 600)
    ref_h = 0
    for i in range(2):
        rl = wrap(ctx, REFS[i].replace('-', '-\u200b').split(), aw - 60)
        ref_h += 10 + len(rl) * 14 + 6
    font(ctx, 15)
    ah = 22 + len(lines) * 21 + 10 + ref_h
    rrect(ctx, x + pad, ay, aw, ah, 12)
    fill(ctx, LAV)
    for i, l in enumerate(lines):
        say(ctx, l, x + pad + 15, ay + 28 + i * 21, INK)
    font(ctx, 11, 600)
    ry = ay + 22 + len(lines) * 21 + 4
    for i in range(2):
        rl = wrap(ctx, REFS[i].replace('-', '-\u200b').split(), aw - 60)
        rl = [r.replace('\u200b', '') for r in rl]
        rh = 10 + len(rl) * 14
        rrect(ctx, x + pad + 12, ry, aw - 24, rh, 6)
        fill(ctx, WHITE)
        icon(ctx, 'doc', x + pad + 26, ry + rh / 2, 6, GREYT, lw=1.3)
        for j, r in enumerate(rl):
            say(ctx, r, x + pad + 38, ry + 16 + j * 14, INK)
        ry += rh + 6
    for i, nm in enumerate(('copy', 'up', 'down')):
        ctx.arc(x + pad + 12 + i * 30, ay + ah + 20, 11, 0, 2 * math.pi)
        ctx.set_source_rgb(*PURPLE)
        ctx.set_line_width(1.3)
        ctx.stroke()
        icon(ctx, nm, x + pad + 12 + i * 30, ay + ah + 20, 5, PURPLE, lw=1.2)
    # input at the bottom
    ih = 74
    iy = y + h - ih - 18
    rrect(ctx, x + pad, iy, w - 2 * pad, ih, 12)
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(1.5)
    ctx.stroke()
    font(ctx, 14)
    say(ctx, 'Your question', x + pad + 14, iy + 26, GREYT)
    compact = w < 600
    cx = x + pad + 12
    for i, (lab, ic) in enumerate(((SELECTED, 'globe'), ('Internal Collections', 'building'))):
        font(ctx, 12, 600)
        cw = 30 if compact else tw(ctx, lab) + 40
        rrect(ctx, cx, iy + 38, cw, 26, 13 if compact else 7)
        fill(ctx, LAV2 if i == 0 else WHITE)
        rrect(ctx, cx, iy + 38, cw, 26, 13 if compact else 7)
        ctx.set_source_rgb(*PURPLE)
        ctx.set_line_width(1.5)
        ctx.stroke()
        icon(ctx, ic, cx + 15, iy + 51, 6, PURPLE, lw=1.3)
        if not compact:
            say(ctx, lab, cx + 27, iy + 55, PURPLE)
        cx += cw + 8
    for j in range(2):
        ccx = x + w - pad - 52 + j * 30
        ctx.arc(ccx, iy + 51, 13, 0, 2 * math.pi)
        fill(ctx, (0.95, 0.95, 0.96))
        icon(ctx, 'send' if j else 'mic', ccx, iy + 51, 6, GREYT, lw=1.4)
    ctx.restore()


def origin_on_screen():
    z = 0.47
    return ((ORIGIN[0] - MAP_C[0]) * z + W / 2, (ORIGIN[1] - (MAP_C[1] - 20)) * z + H / 2)


STAR_MAP = 110 * 0.47        # the asterisk's on-screen height once the map is up


def scene_squeeze(ctx, t):
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    _x = seg(t, S7 - 0.8, S7 - 0.02)
    tr = _x * _x * (3 - 2 * _x)
    if tr > 0:
        ox, oy = origin_on_screen()
        k = lerp(1.0, 0.075, tr)
        cx, cy = lerp(W / 2, ox, tr), lerp(H / 2, oy, tr)
        ctx.push_group()
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(k, k)
        ctx.translate(-W / 2, -H / 2)
        out = _squeeze_body(ctx, t)
        ctx.restore()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1 - seg(tr, 0.45, 0.9))
        star = seg(tr, 0.4, 1.0)
        if star > 0:
            draw_icon(ctx, cx, cy, lerp(90, STAR_MAP, ease(star)), star, spin=tr * 2 * math.pi / 3)
        return out
    return _squeeze_body(ctx, t)


def _squeeze_body(ctx, t):
    push(ctx, t, S6, S7, amt=0.03)
    p = ease(seg(t, S6 + 0.1, S6 + 0.75))
    w = lerp(1180, 380, p)
    h = lerp(640, 600, p)
    x, y = W / 2 - w / 2, H / 2 - h / 2 + 18
    ph = back(seg(t, S6 + 0.8, S6 + 1.05))
    if ph > 0:
        k = lerp(1.12, 1.0, min(ph, 1))
        ctx.save()
        ctx.translate(W / 2, H / 2)
        ctx.scale(k, k)
        ctx.translate(-W / 2, -H / 2)
        rrect(ctx, x - 16, y - 50, w + 32, h + 100, 60)
        ctx.set_source_rgba(0.42, 0.18, 0.86, min(ph, 1))
        ctx.fill()
        rrect(ctx, x - 12, y - 46, w + 24, h + 92, 56)
        fill(ctx, PURPLE, min(ph, 1))
        rrect(ctx, W / 2 - 50, y - 32, 100, 26, 13)
        fill(ctx, (0.33, 0.13, 0.7), min(ph, 1))
        ctx.restore()
    if ph <= 0:
        shadow_card(ctx, x, y, w, h, 22)
    chat_ui(ctx, t, x, y, w, h)
    if ph <= 0:
        rrect(ctx, x, y, w, h, 22)
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(1.5)
        ctx.stroke()
    # px readout while squeezing
    a = seg(t, S6 + 0.05, S6 + 0.15) * (1 - seg(t, S6 + 0.8, S6 + 0.95))
    if a > 0:
        lab = f'{int(lerp(1440, 390, p))} px'
        font(ctx, 18, 600)
        wl = tw(ctx, lab)
        rrect(ctx, x + w - wl / 2 - 14 + 30, H / 2 - 17, wl + 28, 34, 17)
        fill(ctx, BURG, a)
        say(ctx, lab, x + w - wl / 2 + 30, H / 2 + 6, WHITE, a)
    return (x + w + 8, H / 2)


def scene_map(ctx, t):
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    z = 0.47 * (1 + 0.03 * seg(t, S7, DUR))
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-MAP_C[0], -(MAP_C[1] - 20))
    boil = int(t * FPS) // 4
    draw_map(ctx, t, boil)
    ctx.arc(ORIGIN[0], ORIGIN[1], 70, 0, 2 * math.pi)
    fill(ctx, WHITE)
    draw_icon(ctx, ORIGIN[0], ORIGIN[1], 110, 1, spin=2 * math.pi / 3)
    ctx.restore()


# ---------------------------------------------------------------- cursor
CLICKS = [T_CHIP, T_SEND, T_CLICKREF]


def draw_cursor(ctx, t, x, y, press=False):
    for c in []:  # no click marks
        q = seg(t, c - 0.02, c + 0.42)
        if 0 < q < 1:
            grow, shrink = ease_out(seg(q, 0, 0.22)), ease(seg(q, 0.55, 1))
            for inner, outer in (((14, -20), (14, -60)), ((34, -10), (40, -34)), ((45, -1), (76, -9))):
                ix, iy, ox, oy = x + inner[0], y + inner[1], x + outer[0], y + outer[1]
                ax, ay = lerp(ix, ox, shrink), lerp(iy, oy, shrink)
                bx, by = lerp(ix, ox, grow), lerp(iy, oy, grow)
                if math.hypot(bx - ax, by - ay) > 2:
                    ctx.move_to(ax, ay)
                    ctx.line_to(bx, by)
            ctx.set_source_rgb(*(WHITE if (S3 <= t < S4 or S6 <= t < S7) else INK))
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
    ctx.set_source_rgb(*WHITE)
    ctx.set_line_width(3.2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    fill(ctx, INK)
    ctx.restore()


# ---------------------------------------------------------------- scene dispatch
def draw_scene(ctx, t):
    if t < S2:
        scene_list(ctx, t)
    elif t < S3:
        scene_logo(ctx, t)
    elif t < S4:
        ctx.save()
        pos = scene_input(ctx, t)
        ctx.restore()
        if t >= T_ZOOM1 - 0.1:
            keys = [(T_ZOOM1 - 0.1, None), (T_MENU_OPEN - 0.03, 0), (T_SUB - 0.05, 'row1'),
                    (T_PIN - 0.04, 'pin'), (T_INFO - 0.04, 'info'), (T_MENU_CLOSE - 0.04, 'sel'),
                    (T_CHIP - 0.03, 'park'), (T_TYPE1, 'park'), (T_SEND - 0.04, 'send')]
            pt = lambda k: (1500.0, 820.0) if k is None else pos[k]
            x, y = pt(keys[-1][1])
            for (t0, k0), (t1, k1) in zip(keys, keys[1:]):
                if t <= t1:
                    q = ease(seg(t, max(t0, t1 - 0.38), t1))
                    a_, b_ = pt(k0), pt(k1)
                    x, y = lerp(a_[0], b_[0], q), lerp(a_[1], b_[1], q)
                    break
            clicks = (T_MENU_OPEN, T_PIN, T_MENU_CLOSE, T_SEND)
            draw_cursor(ctx, t, x - 4, y - 2, any(c - 0.05 <= t <= c + 0.1 for c in clicks))
    elif t < S5:
        ctx.save()
        rx, ry = scene_chat(ctx, t)
        ctx.restore()
        tx, ty = chat_to_screen((rx, ry), t)
        if t >= T_CLICKREF - 0.55:
            q = ease(seg(t, T_CLICKREF - 0.5, T_CLICKREF - 0.05))
            x, y = lerp(1980, tx, q), lerp(860, ty, q)
            draw_cursor(ctx, t, x, y, T_CLICKREF - 0.05 <= t <= T_CLICKREF + 0.1)
    elif t < S6:
        ctx.save()
        scene_variety(ctx, t)
        ctx.restore()
    elif t < S7:
        ctx.save()
        hx, hy = scene_squeeze(ctx, t)
        ctx.restore()
        if t < S6 + 0.95:
            draw_cursor(ctx, t, hx + 4, hy - 6, S6 + 0.05 <= t <= S6 + 0.75)
    else:
        scene_map(ctx, t)


FONT_OPTS = cairo.FontOptions()
FONT_OPTS.set_hint_style(cairo.HINT_STYLE_NONE)
FONT_OPTS.set_hint_metrics(cairo.HINT_METRICS_OFF)
FONT_OPTS.set_antialias(cairo.ANTIALIAS_GRAY)


def render(t, surf, ctx):
    ctx.save()
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    ctx.set_font_options(FONT_OPTS)
    draw_scene(ctx, t)
    ctx.restore()
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
    return cv2.cvtColor(a, cv2.COLOR_BGRA2RGB)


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
    for i in range(int((DUR - T_OFF) * FPS)):
        ff.stdin.write(render(T_OFF + i / FPS, surf, ctx).tobytes())
    ff.stdin.close()
    if ff.wait() == 0:
        os.replace(tmp, out)


if __name__ == '__main__':
    main()
