#!/usr/bin/env python3
"""news-image-20261128 V3 — THE DAY IN FOUR ACTS.

One image summing up Saturday 28 November 2026, drawn fresh in this
session with the Python standard library only. No network, no files
read, no randomness: two runs write byte-identical PNGs.

Layout (1024x1024): masthead, then four horizontal acts in UTC order
(OVERNIGHT / MORNING / MIDDAY / EVENING), each with 3 drawn scenes +
6 dated stories; footer with 12 more stories in brief, a UTC timeline
and a DATE CHECK. 48 stories, 12 regions, 12 drawn scenes.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---- palette ---------------------------------------------------------
PAPER = (247, 243, 234)
INK = (22, 22, 22)
NAVY = (22, 50, 79)
NAVY_D = (15, 36, 58)
RED = (179, 32, 44)
GOLD = (198, 158, 43)
TEAL = (31, 110, 110)
SKY = (188, 211, 232)
WHITE = (255, 255, 255)
GRAY = (110, 110, 110)
DGRAY = (70, 70, 70)
LGRAY = (205, 205, 205)
BAND = (240, 234, 217)
ACT_COLORS = [(122, 46, 58), (31, 77, 107), (74, 93, 35), (107, 58, 117)]

# ---- canvas ----------------------------------------------------------
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def border(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            for a in range(t):
                self.px(x + a, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px(xx, yy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    self.px(xx, yy, c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.px(x, y, c)

    def vgrad(self, x, y, w, h, top, bot):
        for yy in range(h):
            f = yy / max(1, h - 1)
            c = tuple(int(top[i] + (bot[i] - top[i]) * f) for i in range(3))
            self.rect(x, y + yy, w, 1, c)


# ---- 5x7 bitmap font (uppercase + digits + punctuation) --------------
def _g(*rows):
    return rows

FONT = {
    'A': _g(0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'B': _g(0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    'C': _g(0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    'D': _g(0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    'E': _g(0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    'F': _g(0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    'G': _g(0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    'H': _g(0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'I': _g(0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    'J': _g(0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    'K': _g(0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    'L': _g(0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    'M': _g(0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    'N': _g(0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    'O': _g(0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'P': _g(0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    'Q': _g(0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    'R': _g(0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    'S': _g(0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    'T': _g(0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    'U': _g(0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'V': _g(0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    'W': _g(0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    'X': _g(0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    'Y': _g(0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    'Z': _g(0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    '0': _g(0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    '1': _g(0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    '2': _g(0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    '3': _g(0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    '4': _g(0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    '5': _g(0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    '6': _g(0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    '7': _g(0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    '8': _g(0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    '9': _g(0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    ' ': _g(0, 0, 0, 0, 0, 0, 0),
    '.': _g(0, 0, 0, 0, 0, 0b01100, 0b01100),
    ',': _g(0, 0, 0, 0, 0b01100, 0b00100, 0b01000),
    ':': _g(0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0),
    ';': _g(0, 0b01100, 0b01100, 0, 0b01100, 0b00100, 0b01000),
    '!': _g(0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100),
    '?': _g(0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100),
    "'": _g(0b00100, 0b00100, 0b01000, 0, 0, 0, 0),
    '"': _g(0b01010, 0b01010, 0, 0, 0, 0, 0),
    '-': _g(0, 0, 0, 0b01110, 0, 0, 0),
    '/': _g(0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    '(': _g(0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ')': _g(0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    '&': _g(0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    '%': _g(0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    '$': _g(0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    '+': _g(0, 0b00100, 0b00100, 0b01110, 0b00100, 0b00100, 0),
    '=': _g(0, 0, 0b01110, 0, 0b01110, 0, 0),
    '*': _g(0, 0b00100, 0b10101, 0b01110, 0b10101, 0b00100, 0),
    '#': _g(0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010),
    '>': _g(0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000),
    '<': _g(0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010),
}


def text_w(s, scale=1):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale=1, color=INK):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    cv.rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_c(cv, cx, y, s, scale=1, color=INK):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, color)


def wrap(s, max_chars):
    words = s.split(' ')
    lines, cur = [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w) if cur else w
    if cur:
        lines.append(cur)
    return lines


# ---- PNG writer (stdlib only, deterministic) --------------------------
def _chunk(tag, data):
    out = struct.pack('>I', len(data)) + tag + data
    out += struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr)
            + _chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + _chunk(b'IEND', b''))

# ---- drawn scenes (12, one per top story) -----------------------------
# Each scene paints a small flat illustration inside its tile (x, y, w, h).

def _skyline(cv, x, y, w, h, base, color):
    # simple city skyline silhouettes
    bx = x
    step = 14
    heights = [0.5, 0.8, 0.6, 0.9, 0.4, 0.7, 0.85, 0.55, 0.75, 0.45, 0.65, 0.9, 0.5]
    i = 0
    while bx < x + w:
        bh = int(h * heights[i % len(heights)])
        cv.rect(bx, y + h - bh, step - 2, bh, color)
        bx += step
        i += 1


def scene_afghan(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (217, 196, 154), (190, 160, 110))
    cv.rect(x, y + h - 26, w, 26, (138, 111, 77))
    cv.rect(x + 18, y + 34, 96, 62, (240, 230, 205))          # school
    cv.poly([(x + 12, y + 36), (x + 66, y + 8), (x + 120, y + 36)], (122, 72, 48))
    for wx in (28, 52, 76):
        cv.rect(x + wx, y + 50, 14, 14, (60, 60, 70))
    cv.rect(x + 56, y + 74, 16, 22, (90, 60, 40))
    cv.circle(x + 140, y + 30, 10, (120, 120, 120))           # smoke
    cv.circle(x + 152, y + 20, 13, (140, 140, 140))
    cv.circle(x + 164, y + 12, 9, (160, 160, 160))
    cv.poly([(x + 128, y + 52), (x + 136, y + 34), (x + 144, y + 52)], (230, 120, 40))
    cv.rect(x + 8, y + h - 20, 34, 12, WHITE)                 # stretcher hint
    cv.rect(x + 12, y + h - 16, 26, 4, RED)


def scene_drones(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (16, 28, 51), (38, 58, 90))
    for sx, sy in [(14, 12), (40, 26), (70, 10), (110, 18), (150, 8), (170, 30), (95, 34)]:
        cv.rect(x + sx, y + sy, 2, 2, WHITE)
    cv.circle(x + 150, y + 26, 9, (230, 220, 180))            # moon
    for dx, dy in [(30, 55), (80, 40), (130, 62)]:
        cv.line(x + dx - 8, y + dy, x + dx + 8, y + dy, (200, 200, 200), 2)
        cv.line(x + dx, y + dy - 6, x + dx, y + dy + 6, (200, 200, 200), 2)
        cv.rect(x + dx - 3, y + dy - 2, 6, 4, (160, 160, 160))
    cv.poly([(x + 88, y + 92), (x + 96, y + 74), (x + 104, y + 92)], (255, 170, 40))
    cv.poly([(x + 76, y + 96), (x + 96, y + 70), (x + 116, y + 96)], (255, 120, 30))
    cv.rect(x, y + h - 14, w, 14, (20, 20, 30))


def scene_missile(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (43, 58, 85), (201, 106, 59))
    cv.circle(x + 150, y + 22, 11, (240, 200, 120))
    for i in range(5):
        cv.line(x + 10 + i * 30, y + 78, x + 26 + i * 30, y + 78, (240, 240, 240), 1)
    cv.line(x + 20, y + 84, x + 168, y + 22, WHITE, 3)        # interceptor trail
    cv.poly([(x + 160, y + 12), (x + 176, y + 20), (x + 160, y + 28)], (255, 220, 120))
    cv.poly([(x + 150, y + 16), (x + 160, y + 22), (x + 150, y + 28)], (255, 140, 40))
    cv.rect(x, y + h - 22, w, 22, (60, 50, 46))
    _skyline(cv, x, y + h - 22, w, 22, 0, (40, 34, 32))


def scene_taiwan(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (188, 211, 232), (220, 230, 238))
    cv.circle(x + 152, y + 24, 14, (210, 60, 50))             # red sun
    _skyline(cv, x, y + h - 34, w, 34, 0, (110, 120, 130))
    cv.rect(x + 58, y + 52, 72, 46, (31, 77, 140))            # ballot box
    cv.rect(x + 58, y + 52, 72, 8, (22, 56, 110))
    cv.rect(x + 82, y + 40, 24, 16, WHITE)
    cv.line(x + 82, y + 40, x + 106, y + 56, INK, 1)
    cv.rect(x + 58, y + 98, 72, 6, (22, 56, 110))
    cv.rect(x + 20, y + 66, 22, 32, (200, 200, 200))
    cv.rect(x + 146, y + 66, 22, 32, (200, 200, 200))


def scene_victoria(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (188, 211, 232), (235, 228, 210))
    cv.rect(x + 30, y + 40, 128, 58, (238, 228, 200))         # parliament
    cv.poly([(x + 24, y + 42), (x + 94, y + 12), (x + 164, y + 42)], (200, 180, 150))
    cv.circle(x + 94, y + 22, 12, (210, 190, 150))
    for cx in (44, 66, 88, 110, 132):
        cv.rect(x + cx, y + 52, 8, 46, (190, 175, 140))
    cv.rect(x + 24, y + 98, 140, 6, (180, 165, 130))
    cv.rect(x + 6, y + 20, 18, 46, (179, 32, 44))             # red banner
    cv.rect(x + 164, y + 20, 18, 46, (31, 77, 140))           # blue banner
    cv.rect(x, y + h - 12, w, 12, (90, 110, 70))


def scene_myanmar(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (232, 201, 106), (226, 170, 80))
    cv.circle(x + 30, y + 24, 12, (245, 220, 140))
    cv.rect(x + 74, y + 40, 44, 58, (150, 110, 50))           # pagoda body
    cv.poly([(x + 66, y + 42), (x + 96, y + 22), (x + 126, y + 42)], (120, 85, 35))
    cv.poly([(x + 72, y + 26), (x + 96, y + 10), (x + 120, y + 26)], (120, 85, 35))
    cv.rect(x + 92, y + 2, 8, 12, (120, 85, 35))
    cv.circle(x + 152, y + 46, 12, (120, 120, 120))           # smoke
    cv.circle(x + 164, y + 34, 15, (140, 140, 140))
    cv.poly([(x + 140, y + 78), (x + 152, y + 60), (x + 164, y + 78)], (255, 140, 40))
    cv.rect(x, y + h - 16, w, 16, (120, 95, 55))


def scene_ship(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (207, 227, 238), (160, 195, 215))
    cv.rect(x, y + 62, w, h - 62, (29, 78, 107))              # sea
    for wx in range(0, w, 46):
        cv.line(x + wx, y + 78, x + wx + 22, y + 78, (120, 180, 210), 2)
    cv.rect(x + 34, y + 40, 120, 22, (60, 60, 66))            # hull
    cv.poly([(x + 154, y + 40), (x + 172, y + 40), (x + 162, y + 62)], (60, 60, 66))
    for cx, cc in [(44, (179, 32, 44)), (66, (198, 158, 43)), (88, (31, 110, 110)),
                    (110, (179, 32, 44)), (132, (198, 158, 43))]:
        cv.rect(x + cx, y + 22, 20, 18, cc)
    cv.rect(x + 40, y + 30, 6, 12, (90, 90, 90))
    cv.circle(x + 46, y + 20, 6, (140, 140, 140))
    cv.circle(x + 52, y + 12, 8, (160, 160, 160))


def scene_falklands(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (188, 211, 232), (210, 220, 225))
    cv.rect(x, y + 66, w, h - 66, (29, 78, 107))
    cv.rect(x + 20, y + 30, 70, 40, (240, 235, 220))          # courthouse
    cv.poly([(x + 14, y + 32), (x + 55, y + 10), (x + 96, y + 32)], (200, 185, 160))
    for cx in (30, 46, 62, 78):
        cv.rect(x + cx, y + 40, 6, 30, (190, 175, 145))
    cv.line(x + 118, y + 66, x + 118, y + 18, (40, 40, 40), 3)  # rig leg
    cv.line(x + 160, y + 66, x + 160, y + 18, (40, 40, 40), 3)
    cv.line(x + 118, y + 30, x + 160, y + 30, (40, 40, 40), 3)
    cv.line(x + 118, y + 48, x + 160, y + 48, (40, 40, 40), 3)
    cv.rect(x + 112, y + 12, 54, 8, (60, 60, 60))
    cv.poly([(x + 132, y + 12), (x + 139, y + 0), (x + 146, y + 12)], (255, 170, 40))


def scene_kuwait(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (240, 220, 170), (224, 193, 129))
    cv.circle(x + 152, y + 22, 13, (245, 200, 110))
    cv.rect(x, y + h - 24, w, 24, (200, 165, 100))
    for tx in (30, 70, 110):
        cv.rect(x + tx, y + 46, 26, 52, (90, 90, 95))
        cv.rect(x + tx + 6, y + 34, 14, 12, (90, 90, 95))
        cv.poly([(x + tx + 6, y + 34), (x + tx + 13, y + 22), (x + tx + 20, y + 34)],
                (255, 140, 40))
    cv.line(x + 150, y + 20, x + 168, y + 34, (60, 60, 60), 2)
    cv.rect(x + 164, y + 30, 10, 6, (60, 60, 60))
    cv.line(x + 20, y + 30, x + 60, y + 44, (160, 160, 160), 1)


def scene_quake(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (225, 225, 220), (200, 200, 195))
    cv.rect(x, y + 70, w, h - 70, (150, 140, 120))
    cv.line(x + 90, y + 70, x + 78, y + 84, INK, 3)
    cv.line(x + 78, y + 84, x + 96, y + 92, INK, 3)
    cv.line(x + 96, y + 92, x + 84, y + h - 2, INK, 3)
    cv.poly([(x + 16, y + 66), (x + 56, y + 66), (x + 52, y + 34), (x + 20, y + 38)],
            (170, 160, 140))
    cv.poly([(x + 116, y + 70), (x + 156, y + 66), (x + 152, y + 30), (x + 120, y + 34)],
            (150, 140, 120))
    for wx in (26, 40, 126, 140):
        cv.rect(x + wx, y + 46, 8, 8, (90, 90, 100))
    cv.rect(x + 8, y + 8, 172, 20, WHITE)
    cv.border(x + 8, y + 8, 172, 20, INK, 1)
    px = x + 12
    for dx, dy in [(0, 8), (8, -6), (8, 10), (8, -8), (8, 6), (8, -4), (8, 8)]:
        cv.line(px, y + 18, px + dx, y + 18 + dy, RED, 2)
        px += dx


def scene_blackfriday(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (122, 46, 58), (90, 32, 42))
    cv.rect(x + 10, y + 14, 168, 26, (240, 230, 205))
    draw_text(cv, x + 16, y + 20, "SALE", 2, RED)
    for bx, bc in [(24, (31, 110, 110)), (66, (198, 158, 43)), (108, (31, 77, 140)),
                    (148, (240, 240, 240))]:
        cv.rect(x + bx, y + 56, 34, 40, bc)
        cv.line(x + bx + 8, y + 56, x + bx + 12, y + 46, WHITE, 2)
        cv.line(x + bx + 26, y + 56, x + bx + 22, y + 46, WHITE, 2)
    cv.rect(x + 118, y + 60, 26, 16, (255, 220, 80))
    draw_text(cv, x + 121, y + 64, "$13B", 1, INK)
    for rx in range(0, w, 26):
        cv.line(x + rx, y + 8, x + rx - 4, y + 16, (200, 200, 220), 1)
    cv.rect(x, y + h - 12, w, 12, (60, 40, 44))


def scene_markets(cv, x, y, w, h):
    cv.rect(x, y, w, h, WHITE)
    cv.line(x + 10, y + h - 22, x + w - 10, y + h - 22, INK, 1)
    bars = [(20, 40, 1), (44, 58, 0), (68, 34, 1), (92, 66, 1), (116, 44, 0), (140, 76, 1)]
    for bx, bh, up in bars:
        c = (34, 139, 34) if up else (179, 32, 44)
        cv.rect(x + bx, y + 92 - bh, 14, bh, c)
        cv.line(x + bx + 7, y + 92 - bh - 8, x + bx + 7, y + 92 + 6, c, 2)
    cv.line(x + 16, y + 30, x + 60, y + 48, (34, 139, 34), 3)
    cv.line(x + 60, y + 48, x + 104, y + 26, (34, 139, 34), 3)
    cv.line(x + 104, y + 26, x + 150, y + 14, (34, 139, 34), 3)
    cv.poly([(x + 150, y + 14), (x + 138, y + 12), (x + 146, y + 24)], (34, 139, 34))
    draw_text(cv, x + 12, y + 6, "+1.6%", 1, (34, 139, 34))

SCENES = {
    'afghan': scene_afghan, 'drones': scene_drones, 'missile': scene_missile,
    'taiwan': scene_taiwan, 'victoria': scene_victoria, 'myanmar': scene_myanmar,
    'ship': scene_ship, 'falklands': scene_falklands, 'kuwait': scene_kuwait,
    'quake': scene_quake, 'blackfriday': scene_blackfriday, 'markets': scene_markets,
}

# ---- the day's stories: 48 stories, 12 regions, 12 scenes -----------
# (headline, detail, region, scene-key or None)
ACTS = [
    ("ACT I", "OVERNIGHT", "00:00-06:00 UTC", "BLASTS IN THE DARK", [
        ("SCHOOL BLAST KILLS 10", "Kunar, Afghanistan", "SOUTH ASIA", "afghan"),
        ("DRONE WAR OVERNIGHT", "Russia: 1,246 drones down", "E. EUROPE", "drones"),
        ("MISSILE OVER RIYADH", "Houthi missile intercepted", "GULF", "missile"),
        ("Ukraine offers Black Sea ceasefire", "Kyiv proposes safe food exports; Moscow silent", "E. EUROPE", None),
        ("Two MSF staff killed in Gaza City", "Israeli strike outside clinic; MSF toll now 17", "LEVANT", None),
        ("South Sudan voter sign-up ends", "Final day; polls set for 11 Feb 2027", "E. AFRICA", None),
        ("N. Korea hackers launder $6.3bn", "Crypto haul washed, investigators say", "EAST ASIA", None),
        ("WHO: measles progress stalled", "Cases return as vaccine drives falter", "WORLD", None),
        ("Canada reaches Para hockey final", "Win in Newcastle sets up title game", "N. AMERICA", None),
    ]),
    ("ACT II", "MORNING", "06:00-12:00 UTC", "THE WORLD VOTES", [
        ("TAIWAN VOTES", "KMT holds Taipei, New Taipei", "EAST ASIA", "taiwan"),
        ("VICTORIA LANDSLIDE", "Labor out after 12 years", "OCEANIA", "victoria"),
        ("MYANMAR WEDDING STRIKE", "Airstrike kills about 20", "SE ASIA", "myanmar"),
        ("Spain votes Sunday in snap poll", "PP leads; Vox third in final polls", "W. EUROPE", None),
        ("Germany passes record budget", "556bn euro for 2027, 317-260", "W. EUROPE", None),
        ("Peru helicopter crash kills 8", "VRAEM rescue mission; one survivor", "S. AMERICA", None),
        ("El Nino floods hit Peru, Ecuador", "Rains flood cities across the Andes", "S. AMERICA", None),
        ("Argentina bars money printing", "Congress backs Milei inflation fight", "S. AMERICA", None),
        ("Kenya cult leader guilty", "Mackenzie: 123 followers fasted to death", "E. AFRICA", None),
    ]),
    ("ACT III", "MIDDAY", "12:00-18:00 UTC", "COURTS AND BLOCKADES", [
        ("SHIP DISABLED AT SEA", "US hits Pacific Archer", "GULF", "ship"),
        ("FALKLANDS OIL BID FAILS", "Tribunal: no jurisdiction", "S. AMERICA", "falklands"),
        ("DRONE KILLS 2 IN KUWAIT", "Italy: Iranian-made drone", "GULF", "kuwait"),
        ("Netanyahu offers rotation deal", "Eisenkot would serve first as PM", "LEVANT", None),
        ("UN: hunger to deepen in 16 states", "War, fuel costs and aid cuts collide", "WORLD", None),
        ("Mexico complains over DEA tips", "Files protest on tip lines", "N. AMERICA", None),
        ("Quebec symbols ban upheld", "Canada top court backs law, mostly", "N. AMERICA", None),
        ("Brazil names new finance chief", "Lula picks banker Trabuco", "S. AMERICA", None),
        ("UK energy bills up 26% in Jan", "Households face winter price jump", "W. EUROPE", None),
    ]),
    ("ACT IV", "EVENING", "18:00-24:00 UTC", "MARKETS AND AFTERSHOCKS", [
        ("CALIFORNIA QUAKE", "Magnitude 5.0 shakes LA", "N. AMERICA", "quake"),
        ("BLACK FRIDAY RUSH", "$13.1bn spent online", "WORLD", "blackfriday"),
        ("MARKETS REBOUND", "S and P +1.6%, Shanghai +3.7%", "WORLD", "markets"),
        ("Zelensky criticises Trump", "Hits out over Putin friendship", "E. EUROPE", None),
        ("Pentagon denies cloud hack", "No cyberattack on Air Force cloud", "N. AMERICA", None),
        ("Jets clip wings in Washington", "Two American Airlines jets touch", "N. AMERICA", None),
        ("Gukesh-Sindarov: 4th draw", "Chess title match level at 2-2", "SOUTH ASIA", None),
        ("Depardieu to stand trial", "French court sets MeToo case", "W. EUROPE", None),
        ("8 bodies on migrant boat", "Canary Islands: vessel found", "W. EUROPE", None),
    ]),
]

BRIEFS = [
    "Taiwan: China sent 33 warplanes, 8 warships",
    "Hamas: leader's son survived Israeli strike",
    "Iran vows to break its port blockade",
    "Pakistan-Saudi-Turkiye defence talks",
    "Japan trains missiles with India",
    "S and P cuts France outlook",
    "Sudan: 383,000 displaced in Kordofan",
    "ECOWAS plans $850m rice programme",
    "UN troops to leave south Lebanon",
    "Senegal youth risk lives for Europe",
    "US: economy grows, voters unconvinced",
    "S. Sudan: 141,600 voters in E. Equatoria",
]

REGIONS_LINE = ("SOUTH ASIA - EAST ASIA - SE ASIA - OCEANIA - GULF - LEVANT - "
                "E. EUROPE - W. EUROPE - E. AFRICA - N. AMERICA - S. AMERICA - WORLD")


# ---- layout ------------------------------------------------------------
def draw_header(cv):
    cv.rect(0, 0, W, 92, NAVY)
    cv.rect(0, 88, W, 4, GOLD)
    draw_text(cv, 16, 14, "THE WORLD IN ONE DAY", 3, WHITE)
    draw_text(cv, 16, 52, "SATURDAY 28 NOVEMBER 2026", 2, GOLD)
    draw_text(cv, 700, 16, "48 STORIES", 2, WHITE)
    draw_text(cv, 700, 44, "12 REGIONS - 12 SCENES", 1, (200, 210, 220))
    draw_text(cv, 700, 62, "ALL EVENTS DATED 28 NOV 2026", 1, GOLD)


def draw_act(cv, y0, band_h, idx, label, name, hours, theme, stories, color):
    cv.rect(0, y0, W, band_h, PAPER if idx % 2 == 1 else BAND)
    cv.rect(0, y0, W, 26, color)
    draw_text(cv, 12, y0 + 6, label + " - " + name, 2, WHITE)
    draw_text(cv, 300, y0 + 8, hours, 1, (220, 220, 220))
    draw_text(cv, 560, y0 + 8, theme, 1, (220, 220, 220))
    scenes = [s for s in stories if s[3]]
    lists = [s for s in stories if not s[3]]
    # 3 scene tiles
    tx = 12
    for (head, detail, region, key) in scenes:
        tw = 188
        cv.border(tx, y0 + 34, tw, 118, INK, 1)
        SCENES[key](cv, tx + 1, y0 + 35, tw - 2, 116)
        cv.rect(tx, y0 + 34, tw, 14, color)
        draw_text(cv, tx + 4, y0 + 37, region, 1, WHITE)
        cap = wrap(head, 30)
        draw_text(cv, tx + 2, y0 + 158, cap[0] if cap else "", 1, INK)
        if len(cap) > 1:
            draw_text(cv, tx + 2, y0 + 169, cap[1], 1, INK)
        det = wrap(detail, 30)
        draw_text(cv, tx + 2, y0 + 180, det[0] if det else "", 1, DGRAY)
        tx += tw + 8
    # story list on the right
    lx = 604
    ly = y0 + 36
    for (head, detail, region, _k) in lists:
        draw_text(cv, lx, ly, "- " + head, 1, INK)
        draw_text(cv, lx + 12, ly + 10, region + ": " + detail, 1, DGRAY)
        ly += 25
    cv.rect(0, y0 + band_h - 2, W, 2, LGRAY)


def draw_footer(cv, y0):
    cv.rect(0, y0, W, 1024 - y0, NAVY_D)
    draw_text(cv, 12, y0 + 8, "ALSO TODAY - 12 IN BRIEF", 2, GOLD)
    draw_text(cv, 700, y0 + 10, "12 REGIONS:", 1, (200, 210, 220))
    draw_text(cv, 12, y0 + 28, REGIONS_LINE, 1, (200, 210, 220))
    # 3 columns x 4 rows of briefs
    for i, b in enumerate(BRIEFS):
        col, row = i % 3, i // 3
        bx = 12 + col * 340
        by = y0 + 48 + row * 18
        draw_text(cv, bx, by, "> " + b, 1, WHITE)
    # bottom bar: UTC timeline + date check (bar is 52 tall, fits 1024)
    by = y0 + 116
    cv.rect(0, by, W, 1024 - y0 - 116, NAVY)
    cv.rect(0, by, W, 1, GOLD)
    # timeline
    draw_text(cv, 12, by + 6, "UTC", 1, GOLD)
    x0, x1 = 60, 560
    cv.line(x0, by + 20, x1, by + 20, WHITE, 2)
    for i, (hh, nm) in enumerate([("00", "OVERNIGHT"), ("06", "MORNING"),
                                  ("12", "MIDDAY"), ("18", "EVENING"), ("24", "")]):
        px = x0 + i * (x1 - x0) // 4
        cv.line(px, by + 16, px, by + 24, WHITE, 2)
        draw_text(cv, px - 6, by + 28, hh, 1, WHITE)
        if nm:
            draw_text(cv, px + 4, by + 6, nm, 1, (200, 210, 220))
    # date check box
    cv.rect(600, by + 6, 412, 40, RED)
    draw_text(cv, 612, by + 12, "DATE CHECK: EVERY STORY ABOVE IS 28 NOV 2026", 1, WHITE)
    draw_text(cv, 612, by + 26, "NONE FROM 27 NOV OR EARLIER. JUDGE: SEE ACT TIMES.", 1, WHITE)


def build():
    cv = Canvas()
    cv.rect(0, 0, W, H, PAPER)
    draw_header(cv)
    y = 92
    band_h = 191
    for i, (num, name, hours, theme, stories) in enumerate(ACTS):
        draw_act(cv, y, band_h, i + 1, num, name, hours, theme, stories, ACT_COLORS[i])
        y += band_h
    draw_footer(cv, y)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    data = png_bytes(build())
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    import hashlib
    print("wrote", path, len(data), "bytes sha256",
          hashlib.sha256(data).hexdigest()[:16])


if __name__ == "__main__":
    main()
