"""Draw 'design love' in the courtney* logo brush style and trace it to one SVG path."""
import math
import cairocffi as cairo, cv2, numpy as np

S = 4
SW = 44
TOP, BASE = 26, 136
ASC = -34


def letter(ctx, ch):
    pi = math.pi
    if ch == 'o':
        ctx.arc(52, 81, 50, 0, 2 * pi); ctx.close_path()
    elif ch == 'd':
        ctx.arc(52, 81, 48, 0, 2 * pi); ctx.close_path()
        ctx.move_to(100, ASC); ctx.line_to(100, BASE)
    elif ch == 'g':
        ctx.arc(52, 78, 46, 0, 2 * pi); ctx.close_path()
        ctx.move_to(98, TOP); ctx.line_to(98, 160)
        ctx.arc(68, 160, 30, 0, pi * 0.95)
    elif ch == 'e':
        ctx.move_to(4, 86); ctx.line_to(121, 86)
        ctx.arc_negative(61, 82, 60, 0.07, 0.36 * pi)
    elif ch == 's':
        ctx.move_to(84, 40)
        ctx.curve_to(70, 18, 16, 20, 16, 52)
        ctx.curve_to(16, 82, 88, 74, 88, 106)
        ctx.curve_to(88, 140, 26, 142, 8, 116)
    elif ch == 'i':
        ctx.move_to(6, TOP + 2); ctx.line_to(6, BASE)
        ctx.move_to(6, -24); ctx.line_to(6, -22)
    elif ch == 'n':
        ctx.move_to(6, TOP); ctx.line_to(6, BASE)
        ctx.move_to(6, 84); ctx.arc(48, 76, 42, pi, 2 * pi); ctx.line_to(90, BASE)
    elif ch == 'l':
        ctx.move_to(6, ASC); ctx.line_to(6, BASE)
    elif ch == 'v':
        ctx.move_to(4, TOP); ctx.line_to(44, BASE); ctx.line_to(84, TOP)


def letter_mask(ch, tilt, dy):
    w, h = 220 * S, 320 * S
    surf = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    ctx = cairo.Context(surf)
    ctx.scale(S, S)
    ctx.translate(60, 90 + dy)
    ctx.translate(50, 80); ctx.rotate(tilt); ctx.translate(-50, -80)
    letter(ctx, ch)
    ctx.set_line_width(SW)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    surf.flush()
    return np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride())[:, :w].copy()


word = 'design love'
tilts = [0.04, -0.05, 0.03, -0.04, 0.05, -0.03, 0, -0.05, 0.04, -0.03, 0.05]
dys = [-2, 3, -3, 2, -2, 3, 0, 2, -3, 3, -2]
gap, space = 5 * S, 72 * S
x, placed = 0, []
for ch, t, d in zip(word, tilts, dys):
    if ch == ' ':
        x += space - gap; continue
    m = letter_mask(ch, t, d)
    cols = np.where(m.max(0) > 0)[0]
    placed.append((m[:, cols.min():cols.max() + 1], x))
    x += cols.max() - cols.min() + 1 + gap
H = 320 * S
canvas = np.zeros((H, x), np.uint8)
for m, px in placed:
    canvas[:, px:px + m.shape[1]] = np.maximum(canvas[:, px:px + m.shape[1]], m)

rng = np.random.default_rng(7)
for sigma, amp in ((14, 2.2), (4, 1.1)):
    fx = cv2.GaussianBlur(rng.normal(0, 1, canvas.shape).astype(np.float32), (0, 0), sigma)
    fy = cv2.GaussianBlur(rng.normal(0, 1, canvas.shape).astype(np.float32), (0, 0), sigma)
    fx *= amp / (fx.std() + 1e-6); fy *= amp / (fy.std() + 1e-6)
    yy, xx = np.mgrid[0:canvas.shape[0], 0:canvas.shape[1]].astype(np.float32)
    canvas = cv2.remap(canvas, xx + fx, yy + fy, cv2.INTER_LINEAR)
canvas = (cv2.GaussianBlur(canvas.astype(np.float32) / 255, (0, 0), 1.4) > 0.5).astype(np.uint8)

pad = 3 * S
canvas = np.pad(canvas, pad)
rows = np.where(canvas.max(1) > 0)[0]; cols = np.where(canvas.max(0) > 0)[0]
y0, y1, x0, x1 = rows.min() - pad, rows.max() + pad, cols.min() - pad, cols.max() + pad
m = canvas[y0:y1, x0:x1]
cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
d = []
for c in cs:
    if cv2.contourArea(c) < 30: continue
    c = cv2.approxPolyDP(c, 0.9, True).reshape(-1, 2) / S
    d.append('M' + ' L'.join(f'{px:.2f} {py:.2f}' for px, py in c) + 'Z')
d = ' '.join(d)
vw, vh = (x1 - x0) / S, (y1 - y0) / S
# letter baseline in the viewBox: BASE + stroke half-width, shifted by the canvas offset
base = (90 + BASE + SW / 2) - (y0 - pad) / S
xtop = (90 + TOP - SW / 2) - (y0 - pad) / S
open('love-logo.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw:.0f} {vh:.0f}"><path fill-rule="evenodd" d="{d}"/></svg>')
open('love-paths.txt', 'w').write(f'{d}\n{vw:.0f} {vh:.0f}\n{base:.1f} {xtop:.1f}\n')
print('viewBox', round(vw), round(vh), 'base', round(base, 1), 'xtop', round(xtop, 1))
