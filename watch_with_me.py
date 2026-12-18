#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Karolainy ♥ Master Chef - an animated, colorful terminal love note.

Run it in a real terminal (e.g. the VS Code *terminal panel*, not the
Interactive window), ideally maximized:

    python3 heart_masterchef.py

Mouse : click YES or NO; hover / click her name for star blinks.
Keys  : Y / N to answer, Q / Esc / Ctrl+C to quit.
Env   : HEART_COLORS=256 if your terminal has no truecolor support.
Standard library only (Python 3.7+).
"""

import codecs
import math
import os
import random
import re
import sys
import time
from bisect import bisect_left, bisect_right

# --------------------------------------------------------------------------
# configuration
# --------------------------------------------------------------------------
FPS = 30
FRAME = 1.0 / FPS
ASPECT = 2.1                     # terminal cell height / width
NAME = "Karolainy"
QUESTION = "will you watch Master Chef with me?"
YESNO = "yes or no?"             # must stay literally "yes or no?"
MIN_W, MIN_H = 40, 16
T_NAME, T_HEART, T_TEXT, T_YESNO, T_BUTTONS, T_HINT = 1.6, 2.3, 2.6, 3.9, 4.4, 5.0


def _can_encode(s):
    enc = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        s.encode(enc)
        return True
    except (UnicodeError, LookupError):
        return False


UNICODE = _can_encode("♥✦✧·•≈█▄▀▌╭╮╰╯─│╗╔╝╚═║")

if UNICODE:
    HEART, HEART_TXT, DOT, CURSOR = "♥", "♥", "·", "▌"
    BOX = "╭╮╰╯─│"
    TRAIL = "✦✧*+··"
    TWINKLE = "·+✦✧✦+·"
    STARS = "··.+✦"
    SPARKS = "✦✧*+·"
else:
    HEART, HEART_TXT, DOT, CURSOR = "*", "<3", ".", "_"
    BOX = "++++-|"
    TRAIL = "**+:.."
    TWINKLE = ".+*x*+."
    STARS = "...+*"
    SPARKS = "*x+.."

RAMP = ".:-=+*#%@"
CONFETTI = "|/-\\"
SUBTITLE = "It's a date, Karolainy! Snacks are on me " + HEART_TXT
HINT = ("click YES or NO  " + DOT + "  hover & click the name " + ("✦" if UNICODE else "*")
        + "  " + DOT + "  keys Y / N  " + DOT + "  Q quits")
HINT_SHORT = "click YES or NO " + DOT + " Q quits"

# "ANSI Shadow" style block font (every row of a glyph has the same width)
FONT = {
    "K": ("██╗  ██╗", "██║ ██╔╝", "█████╔╝ ", "██╔═██╗ ", "██║  ██╗", "╚═╝  ╚═╝"),
    "A": (" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"),
    "R": ("██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"),
    "O": (" ██████╗ ", "██╔═══██╗", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "),
    "L": ("██╗     ", "██║     ", "██║     ", "██║     ", "███████╗", "╚══════╝"),
    "I": ("██╗", "██║", "██║", "██║", "██║", "╚═╝"),
    "N": ("███╗   ██╗", "████╗  ██║", "██╔██╗ ██║", "██║╚██╗██║", "██║ ╚████║", "╚═╝  ╚═══╝"),
    "Y": ("██╗   ██╗", "╚██╗ ██╔╝", " ╚████╔╝ ", "  ╚██╔╝  ", "   ██║   ", "   ╚═╝   "),
    "E": ("███████╗", "██╔════╝", "█████╗  ", "██╔══╝  ", "███████╗", "╚══════╝"),
    "S": ("███████╗", "██╔════╝", "███████╗", "╚════██║", "███████║", "╚══════╝"),
    "C": (" ██████╗", "██╔════╝", "██║     ", "██║     ", "╚██████╗", " ╚═════╝"),
    "H": ("██╗  ██╗", "██║  ██║", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"),
    "F": ("███████╗", "██╔════╝", "█████╗  ", "██╔══╝  ", "██║     ", "╚═╝     "),
    "!": ("██╗", "██║", "██║", "╚═╝", "██╗", "╚═╝"),
    ",": ("   ", "   ", "   ", "▄▄╗", "██║", "▀═╝"),
    " ": ("  ", "  ", "  ", "  ", "  ", "  "),
}
FONT_SMALL = {
    "K": ("█▄▀", "█ █"), "A": ("▄▀█", "█▀█"), "R": ("█▀█", "█▀▄"),
    "O": ("█▀█", "█▄█"), "L": ("█  ", "█▄▄"), "I": ("█", "█"),
    "N": ("█▄ █", "█ ▀█"), "Y": ("█▄█", " █ "),
}
SOLID = "█▄▀"


# --------------------------------------------------------------------------
# colour helpers
# --------------------------------------------------------------------------
def _color_mode():
    forced = os.environ.get("HEART_COLORS", "").strip().lower()
    if forced in ("256", "8bit"):
        return 256
    if forced in ("24", "24bit", "true", "truecolor"):
        return 24
    ct = os.environ.get("COLORTERM", "").lower()
    if "truecolor" in ct or "24bit" in ct:
        return 24
    term = os.environ.get("TERM", "")
    if (os.environ.get("TERM_PROGRAM", "") == "Apple_Terminal" or term == "linux"
            or (term.startswith("screen") and not ct)):
        return 256
    return 24


COLOR_MODE = _color_mode()
_CUBE = (0, 95, 135, 175, 215, 255)


def _to256(r, g, b):
    def ci(v):
        return 0 if v < 48 else (1 if v < 115 else (v - 35) // 40)
    ri, gi, bi = ci(r), ci(g), ci(b)
    dc = (_CUBE[ri] - r) ** 2 + (_CUBE[gi] - g) ** 2 + (_CUBE[bi] - b) ** 2
    k = min(23, max(0, ((r + g + b) // 3 - 3) // 10))
    gv = 8 + 10 * k
    dg = (gv - r) ** 2 + (gv - g) ** 2 + (gv - b) ** 2
    return 16 + 36 * ri + 6 * gi + bi if dc <= dg else 232 + k


BOLD = 1 << 24
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GOLD = (255, 205, 110)
PINK = (255, 120, 190)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def hsv(h, s, v):
    h = (h % 1.0) * 6.0
    i = int(h)
    f = h - i
    v *= 255.0
    p = v * (1 - s)
    q = v * (1 - s * f)
    u = v * (1 - s * (1 - f))
    i %= 6
    if i == 0:
        return (v, u, p)
    if i == 1:
        return (q, v, p)
    if i == 2:
        return (p, v, u)
    if i == 3:
        return (p, q, v)
    if i == 4:
        return (u, p, v)
    return (v, p, q)


def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def mul(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


def grey(c):
    v = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    return (v, v, v)


def pack(c, mask=0xFC):
    r, g, b = int(c[0]), int(c[1]), int(c[2])
    r = 0 if r < 0 else (255 if r > 255 else r)
    g = 0 if g < 0 else (255 if g > 255 else g)
    b = 0 if b < 0 else (255 if b > 255 else b)
    return ((r & mask) << 16) | ((g & mask) << 8) | (b & mask)


def unpack(p):
    return ((p >> 16) & 255, (p >> 8) & 255, p & 255)


def ease_out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_out_back(x, s=1.70158):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_out_elastic(x):
    x = clamp(x)
    if x <= 0.0 or x >= 1.0:
        return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi) / 3) + 1


def ease_out_bounce(x):
    x = clamp(x)
    n1, d1 = 7.5625, 2.75
    if x < 1 / d1:
        return n1 * x * x
    if x < 2 / d1:
        x -= 1.5 / d1
        return n1 * x * x + 0.75
    if x < 2.5 / d1:
        x -= 2.25 / d1
        return n1 * x * x + 0.9375
    x -= 2.625 / d1
    return n1 * x * x + 0.984375


def heartbeat(p):
    """Lub-dub pulse for a phase p in [0, 1)."""
    return math.exp(-((p - 0.10) / 0.055) ** 2) + 0.6 * math.exp(-((p - 0.32) / 0.065) ** 2)


# --------------------------------------------------------------------------
# terminal back-ends
# --------------------------------------------------------------------------
ENTER = "\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[?1000h\x1b[?1003h\x1b[?1006h\x1b[0m\x1b[2J"
EXIT = "\x1b[?1006l\x1b[?1003l\x1b[?1000l\x1b[0m\x1b[2J\x1b[?7h\x1b[?25h\x1b[?1049l"


class PosixTerm:
    def __init__(self):
        self.fd = sys.stdin.fileno()
        self.out = sys.stdout.buffer
        self.saved = None
        self.decoder = codecs.getincrementaldecoder("utf-8")("ignore")

    def start(self):
        import termios
        self.saved = termios.tcgetattr(self.fd)
        mode = termios.tcgetattr(self.fd)
        mode[3] &= ~(termios.ECHO | termios.ICANON)
        mode[6][termios.VMIN] = 1
        mode[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, mode)
        self.write(ENTER)

    def stop(self):
        try:
            self.write(EXIT)
        finally:
            if self.saved is not None:
                import termios
                termios.tcsetattr(self.fd, termios.TCSADRAIN, self.saved)

    def size(self):
        try:
            s = os.get_terminal_size(sys.stdout.fileno())
            return s.columns, s.lines
        except OSError:
            return 80, 24

    def read(self, timeout):
        import select
        chunks = []
        wait = max(0.0, timeout)
        for _ in range(8):
            ready = select.select([self.fd], [], [], wait)[0]
            if not ready:
                break
            data = os.read(self.fd, 4096)
            if not data:
                break
            chunks.append(self.decoder.decode(data))
            wait = 0.0
        return "".join(chunks)

    def write(self, s):
        self.out.write(s.encode("utf-8", "replace"))
        self.out.flush()


class WinTerm:
    """Windows console: VT output + mouse via ReadConsoleInputW (best effort)."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes
        self.k32 = ctypes.windll.kernel32
        self.hin = self.k32.GetStdHandle(-10)
        self.hout = self.k32.GetStdHandle(-11)
        self.out = sys.stdout.buffer

        class COORD(ctypes.Structure):
            _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]

        class KEY(ctypes.Structure):
            _fields_ = [("down", wintypes.BOOL), ("repeat", wintypes.WORD),
                        ("vk", wintypes.WORD), ("scan", wintypes.WORD),
                        ("char", wintypes.WCHAR), ("state", wintypes.DWORD)]

        class MOUSE(ctypes.Structure):
            _fields_ = [("pos", COORD), ("buttons", wintypes.DWORD),
                        ("state", wintypes.DWORD), ("flags", wintypes.DWORD)]

        class EVENT(ctypes.Union):
            _fields_ = [("key", KEY), ("mouse", MOUSE)]

        class RECORD(ctypes.Structure):
            _fields_ = [("type", wintypes.WORD), ("ev", EVENT)]

        class SMALL_RECT(ctypes.Structure):
            _fields_ = [("Left", ctypes.c_short), ("Top", ctypes.c_short),
                        ("Right", ctypes.c_short), ("Bottom", ctypes.c_short)]

        class CSBI(ctypes.Structure):
            _fields_ = [("size", COORD), ("cursor", COORD), ("attr", wintypes.WORD),
                        ("window", SMALL_RECT), ("maxsize", COORD)]

        self.RECORD, self.CSBI = RECORD, CSBI
        self.saved = None

    def start(self):
        ct, wt = self.ct, self.wt
        mi, mo = wt.DWORD(), wt.DWORD()
        self.k32.GetConsoleMode(self.hin, ct.byref(mi))
        self.k32.GetConsoleMode(self.hout, ct.byref(mo))
        self.saved = (mi.value, mo.value)
        self.k32.SetConsoleMode(self.hout, mo.value | 0x0001 | 0x0004)
        self.k32.SetConsoleMode(self.hin, 0x0001 | 0x0008 | 0x0010 | 0x0080)
        self.write(ENTER)

    def stop(self):
        try:
            self.write(EXIT)
        finally:
            if self.saved:
                self.k32.SetConsoleMode(self.hin, self.saved[0])
                self.k32.SetConsoleMode(self.hout, self.saved[1])

    def size(self):
        try:
            s = os.get_terminal_size(sys.stdout.fileno())
            return s.columns, s.lines
        except OSError:
            return 80, 24

    def _top(self):
        info = self.CSBI()
        if self.k32.GetConsoleScreenBufferInfo(self.hout, self.ct.byref(info)):
            return info.window.Top
        return 0

    def read(self, timeout):
        ct, wt = self.ct, self.wt
        end = time.monotonic() + max(0.0, timeout)
        out = []
        while True:
            n = wt.DWORD(0)
            self.k32.GetNumberOfConsoleInputEvents(self.hin, ct.byref(n))
            if n.value:
                buf = (self.RECORD * n.value)()
                got = wt.DWORD(0)
                self.k32.ReadConsoleInputW(self.hin, buf, n.value, ct.byref(got))
                top = self._top()
                for k in range(got.value):
                    rec = buf[k]
                    if rec.type == 1:
                        key = rec.ev.key
                        if key.down and key.char:
                            out.append(key.char)
                    elif rec.type == 2:
                        m = rec.ev.mouse
                        x, y = m.pos.X + 1, m.pos.Y - top + 1
                        if m.flags & 1:
                            out.append("\x1b[<35;%d;%dM" % (x, y))
                        elif m.flags == 0 and m.buttons & 1:
                            out.append("\x1b[<0;%d;%dM" % (x, y))
                if out:
                    return "".join(out)
            if time.monotonic() >= end:
                return "".join(out)
            time.sleep(0.004)

    def write(self, s):
        self.out.write(s.encode("utf-8", "replace"))
        self.out.flush()


# --------------------------------------------------------------------------
# input parsing (SGR 1006 mouse + keys)
# --------------------------------------------------------------------------
_MOUSE_RE = re.compile(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])")
_CSI_RE = re.compile(r"\x1b\[[0-9;:<=>?]*[ -/]*[@-~]")
_PARTIAL_RE = re.compile(r"\x1b(\[[0-9;:<=>?]*)?\Z")


class Input:
    def __init__(self, term):
        self.term = term
        self.buf = ""
        self.mouse = None

    def poll(self, timeout=0.0):
        data = self.term.read(timeout)
        events = []
        if data:
            self.buf += data
        elif self.buf == "\x1b":
            self.buf = ""
            return [("key", "esc")]
        buf, i, n = self.buf, 0, len(self.buf)
        while i < n:
            c = buf[i]
            if c == "\x1b":
                m = _MOUSE_RE.match(buf, i)
                if m:
                    b = int(m.group(1))
                    x, y = int(m.group(2)) - 1, int(m.group(3)) - 1
                    if b & 32:
                        self.mouse = (x, y)
                        events.append(("move", x, y))
                    elif m.group(4) == "M" and (b & 3) == 0 and not (b & 64):
                        self.mouse = (x, y)
                        events.append(("click", x, y))
                    i = m.end()
                    continue
                m = _CSI_RE.match(buf, i)
                if m:
                    i = m.end()
                    continue
                if _PARTIAL_RE.match(buf, i):
                    break
                if buf[i + 1] == "O":
                    if i + 2 >= n:
                        break
                    i += 3
                    continue
                events.append(("key", "esc"))
                i += 1
                continue
            if c == "\x03":
                events.append(("key", "ctrl-c"))
            elif c in "\r\n":
                events.append(("key", "enter"))
            else:
                events.append(("key", c))
            i += 1
        self.buf = buf[i:]
        return events


# --------------------------------------------------------------------------
# cell screen with diff rendering
# --------------------------------------------------------------------------
_SGR_CACHE = ({}, {})


def _sgr(p, is_bg):
    cache = _SGR_CACHE[is_bg]
    s = cache.get(p)
    if s is None:
        r, g, b = (p >> 16) & 255, (p >> 8) & 255, p & 255
        lead = 48 if is_bg else 38
        if COLOR_MODE == 24:
            s = "\x1b[%d;2;%d;%d;%dm" % (lead, r, g, b)
        else:
            s = "\x1b[%d;5;%dm" % (lead, _to256(r, g, b))
        if len(cache) > 200000:
            cache.clear()
        cache[p] = s
    return s


class Screen:
    def __init__(self, w, h):
        self.w, self.h, self.n = w, h, w * h
        self.ch = [" "] * self.n
        self.fg = [0] * self.n
        self.bg = [0] * self.n
        self.prev = None

    def begin(self, base_bg):
        self.ch = [" "] * self.n
        self.fg = [0] * self.n
        self.bg = base_bg[:]

    def put(self, x, y, c, fg, bg=None):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            self.ch[i] = c
            self.fg[i] = fg
            if bg is not None:
                self.bg[i] = bg

    def blend(self, x, y, c, color, a, bold=False):
        """Draw glyph c faded in by a. Over an existing glyph a faint one only
        tints it (no dark holes) and a stronger one crossfades from its ink."""
        if a <= 0.03:
            return
        xi = int(x + 0.5) if x >= 0 else -1
        yi = int(y + 0.5) if y >= 0 else -1
        if 0 <= xi < self.w and 0 <= yi < self.h:
            i = yi * self.w + xi
            if a < 1.0:
                if self.ch[i] != " ":
                    b = self.fg[i]
                    if a < 0.5:
                        br, bg_, bb = (b >> 16) & 255, (b >> 8) & 255, b & 255
                        self.fg[i] = (b & BOLD) | pack((br + (color[0] - br) * a,
                                                        bg_ + (color[1] - bg_) * a,
                                                        bb + (color[2] - bb) * a))
                        return
                else:
                    b = self.bg[i]
                br, bg_, bb = (b >> 16) & 255, (b >> 8) & 255, b & 255
                color = (br + (color[0] - br) * a, bg_ + (color[1] - bg_) * a,
                         bb + (color[2] - bb) * a)
            self.ch[i] = c
            self.fg[i] = pack(color) | (BOLD if bold else 0)

    def tint(self, i, color, a):
        b = self.bg[i]
        br, bg_, bb = (b >> 16) & 255, (b >> 8) & 255, b & 255
        self.bg[i] = pack((br + (color[0] - br) * a, bg_ + (color[1] - bg_) * a,
                           bb + (color[2] - bb) * a), 0xFF)

    def text(self, x, y, s, color, a=1.0, bold=False):
        for k, c in enumerate(s):
            if c != " ":
                self.blend(x + k, y, c, color, a, bold)

    def render(self):
        w = self.w
        ch, fg, bg = self.ch, self.fg, self.bg
        if self.prev is None:
            pch = pfg = pbg = None
        else:
            pch, pfg, pbg = self.prev
        out = ["\x1b[?2026h"]
        app = out.append
        cf = cb = -1
        bold = False
        last = -2
        for i in range(self.n):
            c = ch[i]
            b = bg[i]
            f = fg[i]
            if pch is not None and pch[i] == c and pbg[i] == b and (c == " " or pfg[i] == f):
                continue
            if i != last + 1 or i % w == 0:
                app("\x1b[%d;%dH" % (i // w + 1, i % w + 1))
            if b != cb:
                app(_sgr(b, 1))
                cb = b
            if c != " ":
                if f & BOLD:
                    if not bold:
                        app("\x1b[1m")
                        bold = True
                elif bold:
                    app("\x1b[22m")
                    bold = False
                f &= 0xFFFFFF
                if f != cf:
                    app(_sgr(f, 0))
                    cf = f
            app(c)
            last = i
        if bold:
            app("\x1b[22m")
        app("\x1b[?2026l")
        self.prev = (ch, fg, bg)
        return "".join(out)


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------
GLOW = (255, 46, 120)
LIGHT = (-0.551, 0.651, 0.521)
_HV = (LIGHT[0], LIGHT[1], LIGHT[2] + 1.0)
_HL = math.sqrt(_HV[0] ** 2 + _HV[1] ** 2 + _HV[2] ** 2)
HALF = (_HV[0] / _HL, _HV[1] / _HL, _HV[2] / _HL)
HEART_YC = 0.115
STAR_COLS = ((255, 255, 255), (200, 220, 255), (255, 205, 235), (255, 240, 205))
BANNER = ["".join(FONT[c][r] for c in "YES, CHEF!") for r in range(6)]


def heart_f(x, y):
    a = x * x + y * y - 1.0
    return a * a * a - x * x * y * y * y


def chamfer(w, h, seeds):
    """Aspect-corrected distance (in columns) from every cell to the nearest seed."""
    d = [1e9] * (w * h)
    for i in seeds:
        d[i] = 0.0
    a, dg = ASPECT, math.hypot(1.0, ASPECT)
    for y in range(h):
        row = y * w
        for x in range(w):
            i = row + x
            v = d[i]
            if x and d[i - 1] + 1.0 < v:
                v = d[i - 1] + 1.0
            if y:
                j = i - w
                if d[j] + a < v:
                    v = d[j] + a
                if x and d[j - 1] + dg < v:
                    v = d[j - 1] + dg
                if x < w - 1 and d[j + 1] + dg < v:
                    v = d[j + 1] + dg
            d[i] = v
    for y in range(h - 1, -1, -1):
        row = y * w
        for x in range(w - 1, -1, -1):
            i = row + x
            v = d[i]
            if x < w - 1 and d[i + 1] + 1.0 < v:
                v = d[i + 1] + 1.0
            if y < h - 1:
                j = i + w
                if d[j] + a < v:
                    v = d[j] + a
                if x < w - 1 and d[j + 1] + dg < v:
                    v = d[j + 1] + dg
                if x and d[j - 1] + dg < v:
                    v = d[j - 1] + dg
            d[i] = v
    return d


def name_layout(style):
    """Rows of the rendered name plus the letter index owning each column."""
    letters = NAME.upper()
    owner = []
    if style == "big":
        for k, c in enumerate(letters):
            owner += [k] * len(FONT[c][0])
        rows = ["".join(FONT[c][r] for c in letters) for r in range(6)]
    elif style == "small":
        for k, c in enumerate(letters):
            if k:
                owner.append(-1)
            owner += [k] * len(FONT_SMALL[c][0])
        rows = [" ".join(FONT_SMALL[c][r] for c in letters) for r in range(2)]
    else:
        deco = "✦" if UNICODE else "*"
        rows = [deco + " " + NAME + " " + deco]
        owner = [-1, -1] + list(range(len(NAME))) + [-1, -1]
    return rows, owner


# --------------------------------------------------------------------------
# the shaded ASCII heart
# --------------------------------------------------------------------------
class Heart:
    def __init__(self, st):
        self.w, self.h = st.w, st.h
        self.cx, self.cy = st.cx, st.cy
        self.hw, self.hh = st.hw, st.hh
        self.cache = {}

    def cells(self, scale):
        """(index, col, row, u, v, diffuse, specular, rim, coverage, glyph) per cell."""
        key = max(10, int(round(scale * 100)))
        got = self.cache.get(key)
        if got is not None:
            return got
        if len(self.cache) > 64:
            self.cache.clear()
        s = key / 100.0
        ux, uy = 2.4 / (self.hw * s), 2.4 / (self.hh * s)
        cx, cy, w = self.cx, self.cy, self.w
        c0 = max(0, int(cx - 1.2 / ux) - 1)
        c1 = min(w - 1, int(cx + 1.2 / ux) + 1)
        r0 = max(0, int(cy - (1.3 - HEART_YC) / uy) - 1)
        r1 = min(self.h - 1, int(cy + (1.05 + HEART_YC) / uy) + 1)
        xs = [(c - cx) * ux for c in range(c0, c1 + 2)]
        ys = [(cy - r) * uy + HEART_YC for r in range(r0, r1 + 2)]
        grid = [[heart_f(x, y) for x in xs] for y in ys]
        top = len(RAMP) - 1
        out = []
        for r in range(r0, r1 + 1):
            g0, g1 = grid[r - r0], grid[r - r0 + 1]
            yc = (cy - r - 0.5) * uy + HEART_YC
            for c in range(c0, c1 + 1):
                k = c - c0
                xc = (c + 0.5 - cx) * ux
                fc = heart_f(xc, yc)
                inside = ((g0[k] <= 0) + (g0[k + 1] <= 0) + (g1[k] <= 0)
                          + (g1[k + 1] <= 0) + (fc <= 0))
                if inside == 0:
                    continue
                if inside == 5:
                    cov = 1.0
                else:
                    hits = 0
                    for sy in range(4):
                        yy = (cy - r - (sy + 0.5) / 4.0) * uy + HEART_YC
                        for sx in range(4):
                            if heart_f((c + (sx + 0.5) / 4.0 - cx) * ux, yy) <= 0:
                                hits += 1
                    if not hits:
                        continue
                    cov = hits / 16.0
                a = xc * xc + yc * yc - 1.0
                gx = 6 * xc * a * a - 2 * xc * yc * yc * yc
                gy = 6 * yc * a * a - 3 * xc * xc * yc * yc
                gl = math.hypot(gx, gy)
                if gl > 1e-9:
                    tilt = 1.0 - clamp(-fc / gl / 0.32)
                    nx, ny = gx / gl * tilt, gy / gl * tilt
                else:
                    tilt = nx = ny = 0.0
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                dif = clamp((nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2] + 0.25) / 1.25)
                spec = max(0.0, nx * HALF[0] + ny * HALF[1] + nz * HALF[2]) ** 28
                lum = 0.06 + 0.88 * dif + 0.5 * spec
                gi = int(clamp(lum) * top + 0.5)
                if cov < 0.5:
                    gi = min(gi, 1)
                out.append((r * w + c, c, r, (xc + 1.2) / 2.4, (yc + 1.05) / 2.35,
                            dif, spec, tilt ** 3, cov, RAMP[gi]))
        self.cache[key] = out
        return out

    def draw(self, scr, scale, t, beat, rainbow=0.0, mood=0.0, flash=0.0, alpha=1.0):
        chs, fgs, bgs = scr.ch, scr.fg, scr.bg
        spos = (t % 3.8) / 1.15 * 1.9 - 0.45
        bf = 0.86 + 0.24 * beat
        rimk = 0.45 * (0.6 + 0.4 * beat)
        st1, rt = t * 1.3, t * 0.4
        for (i, c, r, u, v, dif, spec, rim, cov, g) in self.cells(scale):
            val = (0.21 + 0.79 * dif) * bf
            if val > 1.0:
                val = 1.0
            col = hsv(0.955 + 0.055 * v - 0.035 * u + 0.012 * math.sin(st1 + u * 5.0), 0.86, val)
            if rainbow > 0.0:
                col = mix(col, hsv(u * 0.5 + v * 0.3 - rt, 0.72, min(1.0, val * 1.15)), rainbow)
            if rim > 0.05:
                col = mix(col, (255, 140, 195), rim * rimk)
            lit = spec * 0.9
            sh = 1.0 - abs(u * 0.8 + (1.0 - v) * 0.5 - spos) * 8.0
            if sh > 0.0:
                lit += sh * 0.42
            if lit > 0.01:
                col = mix(col, WHITE, lit if lit < 1.0 else 1.0)
            if mood > 0.0:
                col = mix(col, grey(col), mood)
            if flash > 0.0:
                col = mix(col, WHITE, flash)
            fr, fgc, fb = col[0] * 1.17 + 25.5, col[1] * 1.17 + 25.5, col[2] * 1.17 + 25.5
            br, bgc, bb = col[0] * 0.5, col[1] * 0.5, col[2] * 0.5
            a = cov * alpha
            if a < 0.999:
                p = bgs[i]
                ur, ug, ub = (p >> 16) & 255, (p >> 8) & 255, p & 255
                fr, fgc, fb = ur + (fr - ur) * a, ug + (fgc - ug) * a, ub + (fb - ub) * a
                br, bgc, bb = ur + (br - ur) * a, ug + (bgc - ug) * a, ub + (bb - ub) * a
            chs[i] = g
            fgs[i] = pack((fr, fgc, fb), 0xF8)
            bgs[i] = pack((br, bgc, bb), 0xF8)


class HeartIntro:
    """Sparkles spiralling in from far away to assemble the heart."""

    def __init__(self, st):
        reach = max(st.w, st.h * ASPECT) * 0.6
        self.parts = []
        for (i, c, r, u, v, dif, spec, rim, cov, g) in st.heart.cells(1.0):
            if cov < 0.35:
                continue
            self.parts.append((c, r, random.uniform(0, 2 * math.pi),
                               reach * random.uniform(0.75, 1.25),
                               random.uniform(0.0, 0.75) + v * 0.2, dif, g, v))

    def draw(self, scr, t):
        n = len(SPARKS) - 1
        for (c, r, ang, rad, delay, dif, g, v) in self.parts:
            p = (t - 0.1 - delay) / 1.2
            if p <= 0.0:
                continue
            if p >= 1.0:
                scr.blend(c, r, g, hsv(0.955 + 0.05 * v, 0.85, 0.3 + 0.55 * dif), 0.9)
                continue
            e = smooth(p)
            rr, aa = rad * (1.0 - e), ang + (1.0 - e) * 2.6
            scr.blend(c + math.cos(aa) * rr, r + math.sin(aa) * rr / ASPECT,
                      SPARKS[n - int(p * n)], hsv(0.9 + 0.1 * p, 0.55, 0.6 + 0.4 * p),
                      min(1.0, p * 3.0))


# --------------------------------------------------------------------------
# her name: gradient block letters, hover wave, star blinks
# --------------------------------------------------------------------------
STAR_INKS = ((255, 40, 140), (255, 135, 0), (150, 60, 255), (0, 150, 255), (235, 0, 90))
STAR_COLS = (WHITE, GOLD, (255, 170, 220), (190, 170, 255))
GLINT = ((-1, 0, 0.8), (1, 0, 0.8), (-2, 0, 0.5), (2, 0, 0.5), (-3, 0, 0.22), (3, 0, 0.22),
         (0, -1, 0.65), (0, 1, 0.65), (-1, -1, 0.18), (1, -1, 0.18), (-1, 1, 0.18), (1, 1, 0.18))


class NameArt:
    def __init__(self, st):
        self.style = st.style
        rows, owner = st.name_rows, st.name_owner
        self.x0, self.y0, self.nw, self.nh = st.nx, st.ny, st.nw, st.nh
        self.owner = owner
        self.cells = []
        for r, row in enumerate(rows):
            for c, g in enumerate(row):
                if g == " ":
                    continue
                li = owner[c] if c < len(owner) else -1
                solid = (li >= 0) if self.style == "plain" else (g in SOLID)
                self.cells.append((c, r, g, li, solid))
        self.solid = [k for k, cell in enumerate(self.cells) if cell[4]]
        self.at = {(cell[0], cell[1]): k for k, cell in enumerate(self.cells) if cell[4]}
        letters = len(NAME)
        span = [[] for _ in range(letters)]
        for c, li in enumerate(owner):
            if li >= 0:
                span[li].append(c)
        self.letter_cx = [(s[0] + s[-1]) / 2.0 if s else 0.0 for s in span]
        seeds = [(self.y0 + c[1]) * st.w + self.x0 + c[0] for c in self.cells if c[4]]
        dist = chamfer(st.w, st.h, seeds)
        self.halo = [(i, (1.0 - v / 3.2) ** 2) for i, v in enumerate(dist) if 0.0 < v < 3.2]
        self.twinkles = {}
        self.ripples = []
        self.flash = [-9.0] * letters
        self.popped = [False] * letters
        self.hover = 0.0
        self.inside = False
        self.mouse = None
        self.wave_t0, self.wave_i0 = -9.0, 0
        self.acc = self.hacc = 0.0

    def hit(self, x, y):
        return (self.x0 - 1 <= x <= self.x0 + self.nw and
                self.y0 - 1 <= y <= self.y0 + self.nh)

    def letter_near(self, x):
        col = x - self.x0
        return min(range(len(NAME)), key=lambda k: abs(self.letter_cx[k] - col))

    def spawn(self, t, near=None, letter=None):
        pool = self.solid
        if not pool:
            return
        cand = None
        if letter is not None:
            cand = [k for k in pool if self.cells[k][3] == letter]
        elif near is not None:
            col = near - self.x0
            cand = [k for k in pool if abs(self.cells[k][0] - col) <= 7]
        k = random.choice(cand or pool)
        old = self.twinkles.get(k)
        if old is None or old[0] + old[1] < t:
            self.twinkles[k] = (t, random.uniform(0.45, 0.8), random.choice(STAR_INKS))

    def click(self, x, y, t):
        """Star blinks rippling out from the click, inside the letters."""
        self.ripples.append((x, y, t))
        self.flash[self.letter_near(x)] = t
        pool = self.solid
        for k in random.sample(pool, min(len(pool), max(16, len(pool) // 3))):
            c, r = self.cells[k][0], self.cells[k][1]
            d = math.hypot(self.x0 + c - x, (self.y0 + r - y) * ASPECT)
            self.twinkles[k] = (t + d / 45.0 + random.uniform(0.0, 0.08),
                                random.uniform(0.45, 0.8), random.choice(STAR_INKS))

    def update(self, t, dt, mouse, rate=3.0, intro_t0=None, hover_ok=True):
        inside = hover_ok and mouse is not None and self.hit(mouse[0], mouse[1])
        if inside and not self.inside:
            self.wave_t0, self.wave_i0 = t, self.letter_near(mouse[0])
        self.inside, self.mouse = inside, mouse
        self.hover += ((1.0 if inside else 0.0) - self.hover) * min(1.0, dt * 8.0)
        if intro_t0 is not None:
            for k in range(len(NAME)):
                if not self.popped[k] and t >= intro_t0 + k * 0.07:
                    self.popped[k] = True
                    self.flash[k] = t
                    for _ in range(3):
                        self.spawn(t, letter=k)
        else:
            self.popped = [True] * len(NAME)
        self.acc += dt * rate
        while self.acc >= 1.0:
            self.acc -= 1.0
            self.spawn(t)
        if inside:
            self.hacc += dt * 20.0
            while self.hacc >= 1.0:
                self.hacc -= 1.0
                self.spawn(t, near=mouse[0])
        if len(self.twinkles) > 8:
            for k in [k for k, tw in self.twinkles.items() if t > tw[0] + tw[1]]:
                del self.twinkles[k]
        self.ripples = [r for r in self.ripples if t - r[2] < 1.6]

    def draw(self, scr, t, beat, mood=0.0, rainbow=0.0, alpha=1.0, wave=False, glow=1.0):
        letters = len(NAME)
        x0, y0, nw = self.x0, self.y0, self.nw
        hov = self.hover
        amt = (0.10 + 0.07 * beat) * (1.0 + 1.4 * hov) * alpha * glow
        if amt > 0.01:
            hc = mix((255, 70, 150), hsv(t * 0.3, 0.6, 1.0), rainbow)
            if mood > 0.0:
                hc = mix(hc, grey(hc), mood)
            for i, g in self.halo:
                scr.tint(i, hc, g * amt)
        lift = [0] * letters
        if wave:
            for k in range(letters):
                if math.sin(t * 6.0 - k * 0.7) > 0.6:
                    lift[k] = 1
        else:
            if self.inside:
                col = self.mouse[0] - x0
                reach = {"big": 5.0, "small": 2.5}.get(self.style, 0.6)
                for k in range(letters):
                    if abs(self.letter_cx[k] - col) <= reach:
                        lift[k] = 1
            rp = (t - self.wave_t0) * 14.0
            if 0.0 <= rp < letters + 1:
                for k in range(letters):
                    if abs(abs(k - self.wave_i0) - rp) < 0.75:
                        lift[k] = 1
        inv = 1.0 / max(1, nw - 1)
        cols = []
        for c in range(nw):
            hue = 0.95 - 0.15 * c * inv + 0.03 * math.sin(c * 0.15 - t * 0.9)
            val = min(1.0, 0.8 + 0.2 * math.sin(c * 0.3 - t * 4.0) + 0.18 * hov)
            col = hsv(hue, 0.6, val)
            if hov > 0.01:
                col = mix(col, hsv(0.96 + 0.12 * math.sin(c * 0.11 - t * 3.2), 0.7, 1.0),
                          0.75 * hov)
            if rainbow > 0.0:
                col = mix(col, hsv(c * 0.02 - t * 0.5, 0.65, 1.0), rainbow)
            cols.append(col)
        period = 3.5 / (1.0 + hov)
        gpos = (t % period) / period * (nw + 2 * self.nh + 24) - 12
        plain = self.style == "plain"
        ripples = self.ripples
        glint = {}
        at = self.at
        for k, tw in self.twinkles.items():
            if tw[0] <= t < tw[0] + tw[1]:
                e = math.sin(math.pi * (t - tw[0]) / tw[1])
                c, r = self.cells[k][0], self.cells[k][1]
                for (dc, dr, f) in GLINT:
                    kk = at.get((c + dc, r + dr))
                    if kk is not None and glint.get(kk, 0.0) < e * f:
                        glint[kk] = e * f
        for k, (c, r, g, li, solid) in enumerate(self.cells):
            if li >= 0 and not self.popped[li]:
                continue
            x = x0 + c
            y = y0 + r - (lift[li] if li >= 0 else 0)
            base = cols[c]
            boost = glint.get(k, 0.0)
            gl = 1.0 - abs(c + 2 * r - gpos) / 3.0
            if gl * 0.7 > boost:
                boost = gl * 0.7
            if li >= 0:
                fa = 1.0 - (t - self.flash[li]) / 0.45
                if fa > boost:
                    boost = fa
            for (rx, ry, rt) in ripples:
                age = t - rt
                ring = 1.0 - abs(math.hypot(x - rx, (y - ry) * ASPECT) - age * 45.0) / 3.0
                if ring > 0.0:
                    boost = max(boost, ring * 0.8 * (1.0 - age / 1.6))
            if solid:
                col = mix(base, WHITE, min(1.0, boost)) if boost > 0.0 else base
            elif plain:
                col = mix(GOLD, WHITE, 0.5 + 0.5 * math.sin(t * 3.0 + c))
            else:
                col = mix(mul(base, 0.45), (90, 30, 120), 0.35)
                if boost > 0.0:
                    col = mix(col, base, min(1.0, boost) * 0.6)
            tw = self.twinkles.get(k)
            if tw is not None and tw[0] <= t < tw[0] + tw[1]:
                p = (t - tw[0]) / tw[1]
                e = math.sin(math.pi * p)
                fgc = mix(col, tw[2], 0.45 + 0.55 * e)
                bgc = mix(col, WHITE, 0.88 * e)
                if mood > 0.0:
                    fgc, bgc = mix(fgc, grey(fgc), mood), mix(bgc, grey(bgc), mood)
                if 0 <= x < scr.w and 0 <= y < scr.h:
                    i = y * scr.w + x
                    if alpha < 1.0:
                        under = unpack(scr.bg[i])
                        fgc, bgc = mix(under, fgc, alpha), mix(under, bgc, alpha)
                    scr.put(x, y, g if plain else TWINKLE[min(6, int(p * 7))],
                            pack(fgc) | BOLD, pack(bgc))
                continue
            if mood > 0.0:
                col = mix(col, grey(col), mood)
            scr.blend(x, y, g, col, alpha, bold=plain)


# --------------------------------------------------------------------------
# layout + every buffer that depends on the terminal size
# --------------------------------------------------------------------------
class Stage:
    def __init__(self, w, h):
        self.w, self.h, self.n = w, h, w * h
        self._layout()
        self._background()
        self.heart = Heart(self)
        self.heart_set = set(c[0] for c in self.heart.cells(1.0) if c[8] >= 0.5)
        d = chamfer(w, h, self.heart_set)
        reach = max(6.0, self.hw * 0.42)
        self.glow_cells = [(i, (1.0 - v / reach) ** 2) for i, v in enumerate(d) if 0.0 < v < reach]
        cx, cy = self.cx, self.cy
        self.dist = [math.hypot(i % w + 0.5 - cx, (i // w + 0.5 - cy) * ASPECT)
                     for i in range(self.n)]
        self.dorder = sorted(range(self.n), key=self.dist.__getitem__)
        self.dsorted = [self.dist[i] for i in self.dorder]
        self.maxdist = self.dsorted[-1] if self.dsorted else 1.0
        self.angles = None
        self.name = NameArt(self)
        self._stars()
        self.glow_cache = {}
        self.dark_cache = {}

    def _layout(self):
        w, h = self.w, self.h
        chosen = None
        for style, nh, min_hh in (("big", 6, 12), ("small", 2, 8), ("plain", 1, 4)):
            if style != "plain" and not UNICODE:
                continue
            rows, owner = name_layout(style)
            if len(rows[0]) > w - 4:
                continue
            hh = min(28, h - nh - 11)
            if hh >= min_hh:
                chosen = (style, rows, owner, nh, hh)
                break
        if chosen is None:
            rows, owner = name_layout("plain")
            chosen = ("plain", rows, owner, 1, max(3, h - 12))
        style, rows, owner, nh, hh = chosen
        hw = int(round(hh * ASPECT))
        if hw > w - 6:
            hh = max(3, int((w - 6) / ASPECT))
            hw = int(round(hh * ASPECT))
        top = max(1, 1 + (h - 3 - (nh + hh + 8)) // 2)
        self.style, self.name_rows, self.name_owner = style, rows, owner
        self.nh, self.nw = nh, len(rows[0])
        self.hh, self.hw = hh, hw
        self.ny, self.nx = top, (w - self.nw) // 2
        self.heart_top = top + nh + 1
        self.cx, self.cy = w / 2.0, self.heart_top + hh / 2.0
        self.qy = self.heart_top + hh + 1
        self.bty = self.qy + 3
        self.yes_x, self.no_x = w // 2 - 17, w // 2 + 4

    def _background(self):
        w, h = self.w, self.h
        top, mid, bot = (5, 3, 17), (19, 6, 35), (32, 7, 34)
        rgb = []
        for y in range(h):
            f = y / max(1, h - 1)
            base = mix(top, mid, f * 2.0) if f < 0.5 else mix(mid, bot, f * 2.0 - 1.0)
            dy = (y + 0.5 - h / 2.0) / (h / 2.0)
            gy = (y + 0.5 - self.cy) * ASPECT
            for x in range(w):
                dx = (x + 0.5 - w / 2.0) / (w / 2.0)
                vig = 1.0 - 0.45 * min(1.0, (dx * dx + dy * dy) * 0.5)
                d = math.hypot(x + 0.5 - self.cx, gy) / (self.hw * 0.9)
                rgb.append(mix(mul(base, vig), (62, 9, 46), 0.55 * math.exp(-d * d * 1.5)))
        self.bg_rgb = rgb
        self.bg_base = [pack(c, 0xFF) for c in rgb]

    def _stars(self):
        w, h = self.w, self.h
        zone = set(c[0] for c in self.heart.cells(1.15))
        nm = self.name
        count = max(12, w * h // 40)
        self.stars = []
        for _ in range(count * 6):
            if len(self.stars) >= count:
                break
            x, y = random.randrange(w), random.randrange(h - 1)
            if y * w + x in zone:
                continue
            if nm.x0 - 3 <= x <= nm.x0 + nm.nw + 2 and nm.y0 - 2 <= y <= nm.y0 + nm.nh + 1:
                continue
            if self.qy - 1 <= y <= self.qy + 6 and abs(x + 0.5 - w / 2.0) < 39:
                continue
            self.stars.append((x, y, random.uniform(0, 6.3), random.uniform(0.6, 2.4),
                               random.choice(STAR_COLS)))

    def draw_stars(self, scr, t, alpha=1.0):
        top = len(STARS) - 1
        for (x, y, ph, sp, col) in self.stars:
            b = 0.5 + 0.5 * math.sin(t * sp + ph)
            b *= b
            scr.blend(x, y, STARS[int(b * top + 0.5)], col, (0.22 + 0.78 * b) * alpha)

    def base(self, amount):
        """Background with the heart halo at a (quantised) glow amount."""
        k = int(round(clamp(amount / 1.6) * 23))
        b = self.glow_cache.get(k)
        if b is None:
            a = k / 23.0 * 1.6
            b = self.bg_base[:]
            rgb = self.bg_rgb
            for i, g in self.glow_cells:
                b[i] = pack(mix(rgb[i], GLOW, min(0.8, g * a * 0.42)), 0xFF)
            self.glow_cache[k] = b
        return b

    def dark(self, level):
        """Grey static background darkened by level/10 (used by the melt)."""
        b = self.dark_cache.get(level)
        if b is None:
            k = 1.0 - level / 10.0
            b = [pack(mul(grey(c), k), 0xFF) for c in self.bg_rgb]
            self.dark_cache[level] = b
        return b

    def ring(self, r0, r1):
        return self.dorder[bisect_left(self.dsorted, r0):bisect_right(self.dsorted, r1)]


# --------------------------------------------------------------------------
# UI pieces: question, "yes or no?", buttons, hints, banner, orbit, rays
# --------------------------------------------------------------------------
YES_PAL = ((110, 255, 160), (12, 52, 30), (32, 135, 72), (225, 255, 232))
NO_PAL = ((255, 105, 125), (58, 11, 24), (138, 30, 52), (255, 222, 228))
BTN_W = 13
QUIT_KEYS = ("q", "Q", "esc", "ctrl-c")
HEARTS_G = HEART * 4 + DOT * 2
ROCKET_TRAIL = "|:" + DOT
PUDDLE = "._-~≈" if UNICODE else "._-~="
DRIP = "\u2502" if UNICODE else "|"
DROP = "\u2022" if UNICODE else "."
LOVE_COLS = ((255, 70, 140), (255, 120, 190), (255, 170, 210), (255, 205, 110), (255, 60, 90))


def put_cell(scr, x, y, c, fgc, bgc=None, a=1.0, bold=False):
    """Write one cell with explicit colours, faded in by a over what is there."""
    if a <= 0.02 or not (0 <= x < scr.w and 0 <= y < scr.h):
        return
    i = y * scr.w + x
    if a < 1.0:
        under = unpack(scr.bg[i])
        fgc = mix(under, fgc, a)
        if bgc is not None:
            bgc = mix(under, bgc, a)
    scr.ch[i] = c
    scr.fg[i] = pack(fgc) | (BOLD if bold else 0)
    if bgc is not None:
        scr.bg[i] = pack(bgc)


def draw_question(scr, st, t, el, alpha=1.0, beat=0.0):
    """Typewriter question in a pastel rainbow with a travelling highlight."""
    if el <= 0.0 or alpha <= 0.02:
        return
    s, n = QUESTION, len(QUESTION)
    shown = min(n, int(el * 30.0) + 1)
    x0, y = (st.w - n) // 2, st.qy
    hl = (t * 16.0) % (n + 40) - 20
    for k in range(shown):
        c = s[k]
        if c == " ":
            continue
        col = hsv(0.80 + k * 0.024 - t * 0.15, 0.38, 1.0)
        d = abs(k - hl)
        if d < 3.0:
            col = mix(col, WHITE, (1.0 - d / 3.0) * 0.85)
        if shown < n and k == shown - 1:
            col = mix(col, WHITE, 0.7)
        scr.blend(x0 + k, y, c, col, alpha, True)
    if shown < n:
        if int(t * 5.0) % 2 == 0:
            scr.blend(x0 + shown, y, CURSOR, PINK, alpha)
    else:
        a = alpha * smooth((el - n / 30.0) / 0.5)
        col = mix((210, 40, 105), (255, 160, 205), beat)
        scr.blend(x0 - 3, y, HEART, col, a, True)
        scr.blend(x0 + n + 2, y, HEART, col, a, True)


def draw_yesno(scr, st, t, el, hy=0.0, hn=0.0, alpha=1.0, jitter=0):
    """The literal 'yes or no?' line (an inside joke - it must stay explicit)."""
    if el <= 0.0 or alpha <= 0.02:
        return
    s, n = YESNO, len(YESNO)
    shown = min(n, int(el * 20.0) + 1)
    x0, y, w = (st.w - n) // 2, st.qy + 1, scr.w
    if 0 <= y < scr.h:
        if hy > 0.02:
            for x in range(x0 - 1, x0 + 4):
                if 0 <= x < w:
                    scr.tint(y * w + x, (30, 150, 80), 0.5 * hy * alpha)
        if hn > 0.02 and shown >= 8:
            for x in range(x0 + 6 + jitter, x0 + 11 + jitter):
                if 0 <= x < w:
                    scr.tint(y * w + x, (160, 30, 60), 0.45 * hn * alpha)
    for k in range(shown):
        c = s[k]
        if c == " ":
            continue
        x, bold = x0 + k, True
        if k <= 2:
            sh = 0.5 + 0.5 * math.sin(t * 9.0 - k * 1.3)
            col = mix((95, 235, 140), (225, 255, 235), 0.25 + 0.75 * sh * hy)
        elif k <= 5:
            col, bold = (255, 222, 236), False
        elif k <= 8:
            col = mix((255, 95, 125), (255, 200, 210), 0.3 * hn)
            x += jitter
        else:
            col = GOLD
            x += jitter
        scr.blend(x, y, c, col, alpha, bold)


def draw_button(scr, st, x, label, pal, t, hover=0.0, pop=1.0, flash=0.0, dx=0, alpha=1.0):
    """Rounded 13x3 button: marquee glints, hover glow and a springy pop-in."""
    if pop <= 0.0 or alpha <= 0.02:
        return
    bright, dark, mid, light = pal
    bw = max(3, min(BTN_W + 2, int(round(3 + (BTN_W - 3) * ease_out_back(pop))) | 1))
    a = alpha * clamp(pop * 3.0)
    left, top = x + BTN_W // 2 + dx - bw // 2, st.bty
    w, h = scr.w, scr.h
    if hover > 0.02:
        for yy in range(top - 1, top + 4):
            if 0 <= yy < h:
                ddy = max(top - yy, 0, yy - top - 2) * ASPECT
                for xx in range(left - 3, left + bw + 3):
                    if 0 <= xx < w:
                        d = math.hypot(max(left - xx, 0, xx - left - bw + 1), ddy)
                        if 0.0 < d < 3.5:
                            scr.tint(yy * w + xx, bright, 0.4 * (1.0 - d / 3.5) * hover * a)
    per = 2 * bw + 2
    g1 = (t * 14.0) % per
    g2 = (g1 + per / 2.0) % per
    fill = mix(dark, mid, 0.25 + 0.12 * math.sin(t * 3.0) + 0.45 * hover)
    edge = mix(mid, bright, 0.55 + 0.45 * hover)
    text = label
    if hover > 0.5 and bw >= len(label) + 6:
        text = HEART + " " + label + " " + HEART
    tx = left + (bw - len(text)) // 2
    for r in range(3):
        yy = top + r
        rf = mix(fill, light, 0.08) if r == 0 else (mul(fill, 0.8) if r == 2 else fill)
        for c in range(bw):
            xx = left + c
            if r == 0:
                p = c
            elif r == 2:
                p = 2 * bw - c
            elif c == bw - 1:
                p = bw
            elif c == 0:
                p = per - 1
            else:
                p = -1
            if p >= 0:
                d1, d2 = abs(p - g1), abs(p - g2)
                d = min(d1, per - d1, d2, per - d2)
                col = mix(edge, WHITE, max(0.0, 1.0 - d / 2.5) * 0.85)
                if r != 1 and (c == 0 or c == bw - 1):
                    g, bgc = BOX[(0 if c == 0 else 1) + (2 if r == 2 else 0)], None
                else:
                    g, bgc = (BOX[5] if r == 1 else BOX[4]), rf
                bold = False
            else:
                j = xx - tx
                g = text[j] if 0 <= j < len(text) else " "
                col = light if g != HEART else mix(bright, WHITE, 0.3)
                bgc, bold = rf, True
            if flash > 0.0:
                col = mix(col, WHITE, flash)
                if bgc is not None:
                    bgc = mix(bgc, WHITE, flash * 0.6)
            put_cell(scr, xx, yy, g, col, bgc, a, bold)


def draw_hint(scr, st, t, alpha=1.0, text=None):
    if alpha <= 0.02:
        return
    s = text or (HINT if len(HINT) <= st.w - 2 else HINT_SHORT)
    x0 = max(0, (st.w - len(s)) // 2)
    for k, c in enumerate(s):
        if c != " ":
            v = 0.5 + 0.5 * math.sin(k * 0.22 - t * 3.0)
            scr.blend(x0 + k, st.h - 1, c, mix((115, 95, 155), (225, 195, 255), v * v), alpha)


def draw_banner(scr, st, t, s):
    """Big rainbow 'YES, CHEF!' that drops in and bounces."""
    p = (s - 0.35) / 0.9
    if p <= 0.0:
        return
    y0 = int(round(st.qy - 8 + 8 * ease_out_bounce(p)))
    bw = len(BANNER[0])
    x0 = (st.w - bw) // 2
    a = clamp(p * 5.0)
    gpos = (t * 40.0) % (bw + 60) - 30
    for r, row in enumerate(BANNER):
        for c, g in enumerate(row):
            if g == " ":
                continue
            col = hsv(c * 0.018 - t * 0.6, 0.6, 1.0)
            if g in SOLID:
                gl = 1.0 - abs(c + 2 * r - gpos) / 4.0
                if gl > 0.0:
                    col = mix(col, WHITE, gl * 0.8)
                scr.blend(x0 + c, y0 + r, g, col, a, True)
            else:
                scr.blend(x0 + c, y0 + r, g, mix(mul(col, 0.42), (70, 20, 95), 0.4), a)


def draw_banner_plain(scr, st, t, s):
    txt = HEART_TXT + " YES, CHEF! " + HEART_TXT
    n = len(txt)
    x0, mid = (st.w - n) // 2, (n - 1) / 2.0
    for k, c in enumerate(txt):
        if c == " ":
            continue
        p = (s - 0.35 - abs(k - mid) * 0.03) / 0.25
        if p > 0.0:
            col = mix(hsv(k * 0.06 - t * 0.6, 0.6, 1.0), WHITE, max(0.0, 1.0 - p))
            scr.blend(x0 + k, st.qy + 1, c, col, clamp(p * 2.0), True)


def draw_subtitle(scr, st, t, el, y):
    """Typed love note (wrapped onto two lines on narrow terminals)."""
    if el <= 0.0:
        return
    lines = [SUBTITLE]
    if len(SUBTITLE) > st.w - 2:
        cut = SUBTITLE.index("! ") + 1
        lines = [SUBTITLE[:cut], SUBTITLE[cut + 1:]]
    budget = int(el * 25.0) + 1
    for row, s in enumerate(lines):
        x0 = (st.w - len(s)) // 2
        last = row == len(lines) - 1
        for k, c in enumerate(s[:budget]):
            if c == " ":
                continue
            if last and k >= len(s) - len(HEART_TXT):
                col = (255, 75, 125)
            else:
                col = mix((255, 175, 215), GOLD, 0.5 + 0.5 * math.sin(k * 0.3 - t * 2.5))
            scr.blend(x0 + k, y + row, c, col, 1.0, True)
        budget -= len(s) + 1
        if budget <= 0:
            break


def draw_orbit(scr, st, ang, front, alpha=1.0, mood=0.0):
    """Three comets circling the heart on a tilted ring (back half goes behind)."""
    if alpha <= 0.02:
        return
    big, small = st.hw * 0.62, st.hw * 0.15
    ct, sn = math.cos(-0.22), math.sin(-0.22)
    nm, n = st.name, len(TRAIL)
    for k in range(3):
        hue = 0.12 + k * 0.3
        for j in range(9, -1, -1):
            th = ang + k * 2.0944 - j * 0.06
            ex, ey = big * math.cos(th), small * math.sin(th)
            if (ey > 0.0) != front:
                continue
            x = st.cx + ex * ct - ey * sn
            y = st.cy + (ex * sn + ey * ct) / ASPECT
            if nm.hit(int(x + 0.5), int(y + 0.5)):
                continue
            col = hsv(hue, 0.25 + 0.06 * j, 1.0)
            if mood > 0.0:
                col = mix(col, grey(col), mood)
            scr.blend(x, y, TRAIL[min(n - 1, j * n // 10)], col,
                      alpha * (1.0 - j / 10.0) ** 1.3, j == 0)


def draw_rays(scr, st, t, amount):
    """Slowly turning golden sun rays behind the heart."""
    if amount <= 0.01:
        return
    if st.angles is None:
        w, cx, cy = st.w, st.cx, st.cy
        st.angles = [math.atan2((i // w + 0.5 - cy) * ASPECT, i % w + 0.5 - cx)
                     for i in range(st.n)]
    rot, k, inv, dist = t * 0.35, 0.16 * amount, 1.0 / st.maxdist, st.dist
    for i, a in enumerate(st.angles):
        v = math.cos(9.0 * (a - rot))
        if v > 0.55:
            f = (v - 0.55) / 0.45 * k * (1.0 - dist[i] * inv)
            if f > 0.01:
                scr.tint(i, GOLD, f)


def shockwave(scr, st, age, speed, color, dur, strength=0.35, width=3.0):
    if age < 0.0 or age >= dur:
        return
    r = age * speed
    k = (1.0 - age / dur) * strength
    dist = st.dist
    for i in st.ring(r - width, r + width):
        a = k * (1.0 - abs(dist[i] - r) / width)
        if a > 0.01:
            scr.tint(i, color, a)


# --------------------------------------------------------------------------
# particles: sparks, rising hearts, confetti, fireworks, meteors
# --------------------------------------------------------------------------
class World:
    def __init__(self, st):
        self.st = st
        self.front, self.back = [], []
        self.floaters, self.confetti, self.rockets = [], [], []
        self.meteors, self.flashes = [], []
        self.facc = self.cacc = self.racc = 0.0
        self.next_meteor = random.uniform(2.5, 6.0)

    def spark(self, x, y, vx, vy, life, color, glyphs=SPARKS, grav=0.0, drag=1.5, back=False):
        (self.back if back else self.front).append(
            [x, y, vx, vy, life, life, color, glyphs, grav, drag])

    def trail(self, x, y, t):
        for _ in range(2):
            a = random.uniform(0.0, 2.0 * math.pi)
            sp = random.uniform(1.5, 6.0)
            self.spark(x, y, math.cos(a) * sp, math.sin(a) * sp / ASPECT - 1.5,
                       random.uniform(0.35, 0.75),
                       hsv(t * 0.2 + random.uniform(0.0, 0.25), 0.45, 1.0), TRAIL, 1.5, 2.5)

    def burst(self, x, y, n, speed, colors, glyphs=SPARKS, life=(0.6, 1.3), grav=4.0,
              back=False, drag=1.4):
        for _ in range(n):
            a = random.uniform(0.0, 2.0 * math.pi)
            sp = speed * random.uniform(0.3, 1.0)
            self.spark(x, y, math.cos(a) * sp, math.sin(a) * sp / ASPECT,
                       random.uniform(life[0], life[1]), random.choice(colors),
                       glyphs, grav, drag, back)

    def launch(self):
        st = self.st
        side = st.hw * 0.55
        if random.random() < 0.8 and st.cx - side > st.w * 0.1:
            if random.random() < 0.5:
                x = random.uniform(st.w * 0.05, st.cx - side)
            else:
                x = random.uniform(st.cx + side, st.w * 0.95)
        else:
            x = random.uniform(st.w * 0.1, st.w * 0.9)
        self.rockets.append([x, st.h - 1.0, random.uniform(-2.0, 2.0),
                             -random.uniform(0.9, 1.25) * st.h,
                             random.uniform(1.0, st.h * 0.42)])

    def explode(self, x, y, t, back=True):
        kind, n = random.randrange(3), random.randint(28, 40)
        hue = random.random()
        c1, c2 = hsv(hue, 0.55, 1.0), hsv(hue + 0.45, 0.55, 1.0)
        speed = random.uniform(16.0, 26.0)
        for k in range(n):
            if kind == 0:
                a, sp = 2.0 * math.pi * k / n, speed
                col, gl, life = c1, SPARKS, random.uniform(0.9, 1.3)
            elif kind == 1:
                a, sp = random.uniform(0.0, 2.0 * math.pi), speed * random.uniform(0.45, 1.0)
                col, gl, life = (c1 if k % 2 else c2), SPARKS, random.uniform(0.8, 1.4)
            else:
                a, sp = random.uniform(0.0, 2.0 * math.pi), speed * random.uniform(0.15, 1.0)
                col = random.choice((WHITE, GOLD, (255, 228, 170)))
                gl, life = TWINKLE, random.uniform(1.1, 1.9)
            self.spark(x, y, math.cos(a) * sp, math.sin(a) * sp / ASPECT, life, col, gl,
                       5.0, 1.6, back)
        self.flashes.append((x, y, t))

    def update(self, dt, t, floaters=0.0, confetti=0.0, fireworks=0.0, meteors=False):
        w, h = self.st.w, self.st.h
        for lst in (self.front, self.back):
            keep = []
            for p in lst:
                p[4] -= dt
                if p[4] <= 0.0:
                    continue
                k = math.exp(-p[9] * dt)
                p[2] *= k
                p[3] = p[3] * k + p[8] * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                if -3.0 < p[0] < w + 3.0 and -3.0 < p[1] < h + 3.0:
                    keep.append(p)
            if len(keep) > 1500:
                del keep[:len(keep) - 1500]
            lst[:] = keep
        self.facc += dt * floaters
        while self.facc >= 1.0:
            self.facc -= 1.0
            self.floaters.append([random.uniform(1.0, w - 2.0), h + 0.5, random.uniform(2.0, 4.5),
                                  random.uniform(0.0, 6.3), random.uniform(0.6, 2.0),
                                  random.uniform(0.92, 1.02)])
        for f in self.floaters:
            f[1] -= f[2] * dt
        self.floaters = [f for f in self.floaters if f[1] > -1.0]
        self.cacc += dt * confetti
        while self.cacc >= 1.0:
            self.cacc -= 1.0
            self.confetti.append([random.uniform(0.0, w - 1.0), -1.0, random.uniform(-2.0, 2.0),
                                  random.uniform(5.0, 10.0), random.uniform(6.0, 14.0),
                                  random.uniform(0.0, 4.0), hsv(random.random(), 0.7, 1.0),
                                  random.random() < 0.15, random.uniform(0.0, 6.3)])
        for c in self.confetti:
            c[0] += (c[2] + 3.0 * math.sin(t * 2.0 + c[8])) * dt
            c[1] += c[3] * dt
        self.confetti = [c for c in self.confetti if c[1] < h + 1.0]
        self.racc += dt * fireworks
        while self.racc >= 1.0:
            self.racc -= 1.0
            self.launch()
        alive = []
        for r in self.rockets:
            r[3] += 9.0 * dt
            r[0] += r[2] * dt
            r[1] += r[3] * dt
            self.spark(r[0] + random.uniform(-0.3, 0.3), r[1] + 0.5, random.uniform(-0.8, 0.8),
                       3.0, random.uniform(0.25, 0.5), (255, 200, 140), ROCKET_TRAIL, 2.0, 1.0, True)
            if r[1] <= r[4] or r[3] > -3.0:
                self.explode(r[0], r[1], t)
            else:
                alive.append(r)
        self.rockets = alive
        if meteors:
            self.next_meteor -= dt
            if self.next_meteor <= 0.0:
                self.next_meteor = random.uniform(4.0, 9.0)
                self.meteors.append([random.uniform(w * 0.2, w * 0.8), random.uniform(0.0, h * 0.3),
                                     random.choice((-1.0, 1.0)) * random.uniform(45.0, 70.0),
                                     random.uniform(9.0, 15.0), random.uniform(0.6, 1.0)])
        for m in self.meteors:
            m[0] += m[2] * dt
            m[1] += m[3] * dt
            m[4] -= dt
        self.meteors = [m for m in self.meteors if m[4] > 0.0]
        self.flashes = [f for f in self.flashes if t - f[2] < 0.3]

    @staticmethod
    def _sparks(scr, lst, mood):
        for p in lst:
            frac = p[4] / p[5]
            gl = p[7]
            col = p[6]
            if mood > 0.0:
                col = mix(col, grey(col), mood)
            scr.blend(p[0], p[1], gl[min(len(gl) - 1, int((1.0 - frac) * len(gl)))], col,
                      min(1.0, frac * 1.6), frac > 0.5)

    def draw_back(self, scr, t, mood=0.0):
        w, h = scr.w, scr.h
        for (fx, fy, ft) in self.flashes:
            a0 = 0.45 * (1.0 - (t - ft) / 0.3)
            if a0 <= 0.0:
                continue
            for yy in range(int(fy) - 3, int(fy) + 4):
                if 0 <= yy < h:
                    for xx in range(int(fx) - 7, int(fx) + 8):
                        if 0 <= xx < w:
                            d = math.hypot(xx - fx, (yy - fy) * ASPECT) / 7.0
                            if d < 1.0:
                                scr.tint(yy * w + xx, (255, 240, 220), a0 * (1.0 - d) ** 2)
        n = len(TRAIL)
        for (x, y, vx, vy, life) in self.meteors:
            fade = min(1.0, life * 3.0)
            for k in range(8, -1, -1):
                f = k / 8.0
                scr.blend(x - vx * 0.014 * k, y - vy * 0.014 * k, TRAIL[min(n - 1, k * n // 9)],
                          mix(WHITE, (150, 170, 255), f), (1.0 - f) * fade * 0.9, k == 0)
        self._sparks(scr, self.back, mood)
        for r in self.rockets:
            scr.blend(r[0], r[1], SPARKS[0], (255, 240, 200), 1.0, True)
        for (x0, y, vy, ph, amp, hue) in self.floaters:
            col = hsv(hue, 0.55, 1.0)
            if mood > 0.0:
                col = mix(col, grey(col), mood)
            a = 0.55 * clamp((h - y) / 3.0) * clamp((y + 1.0) / 4.0)
            scr.blend(x0 + amp * math.sin(t * 1.6 + ph), y, HEART, col, a)

    def draw_front(self, scr, t, mood=0.0):
        self._sparks(scr, self.front, mood)
        for (x, y, vx, vy, spin, ph, col, is_heart, sw) in self.confetti:
            if mood > 0.0:
                col = mix(col, grey(col), mood)
            scr.blend(x, y, HEART if is_heart else CONFETTI[int(t * spin + ph) % 4], col, 1.0, True)


# --------------------------------------------------------------------------
# colour drain used by the NO scene
# --------------------------------------------------------------------------
_GREY_CACHE = {}


def _grey_packed(p):
    g = _GREY_CACHE.get(p)
    if g is None:
        v = (299 * ((p >> 16) & 255) + 587 * ((p >> 8) & 255) + 114 * (p & 255)) // 1000
        g = (p & BOLD) | (v << 16) | (v << 8) | v
        if len(_GREY_CACHE) > 200000:
            _GREY_CACHE.clear()
        _GREY_CACHE[p] = g
    return g


def _desat(p, a):
    r, g, b = (p >> 16) & 255, (p >> 8) & 255, p & 255
    v = 0.299 * r + 0.587 * g + 0.114 * b
    return (p & BOLD) | pack((r + (v - r) * a, g + (v - g) * a, b + (v - b) * a))


def gray_pass(scr, st, R, band=10.0):
    """Drain the colour out of every cell closer than R to the heart centre."""
    if R <= 0.0:
        return
    fg, bg, order, dist = scr.fg, scr.bg, st.dorder, st.dist
    full = bisect_right(st.dsorted, R - band)
    end = bisect_right(st.dsorted, R)
    for j in range(full):
        i = order[j]
        fg[i] = _grey_packed(fg[i])
        bg[i] = _grey_packed(bg[i])
    for j in range(full, end):
        i = order[j]
        a = (R - dist[i]) / band
        fg[i] = _desat(fg[i], a)
        bg[i] = _desat(bg[i], a)


# --------------------------------------------------------------------------
# NO scene helpers: the crack, the broken halves and the final melt
# --------------------------------------------------------------------------
def make_crack(st):
    """Zig-zag crack from the cleft to the tip: (top row, bottom row, path)."""
    r0 = int(st.cy - 0.885 * st.hh / 2.4)
    r1 = int(st.cy + 1.115 * st.hh / 2.4)
    lim = max(2, st.hw // 12)
    xs, x = [], 0
    for r in range(r0, r1 + 1):
        xs.append(x)
        if abs(x) + 1 >= r1 - r:          # converge on the tip
            x -= (x > 0) - (x < 0)
        elif random.random() > 0.3:
            step = random.choice((-1, 1))
            if abs(x + step) > lim:
                step = -step
            x += step
    cxi = int(st.cx)
    path = []
    for k, cur in enumerate(xs):
        nxt = xs[k + 1] if k + 1 < len(xs) else cur
        path.append((cxi + cur, r0 + k, "\\" if nxt > cur else ("/" if nxt < cur else "|")))
    return r0, r1, path


def draw_broken(scr, st, frozen, fmap, crack, s, shake):
    """The frozen heart cracking, splitting into two halves and sagging."""
    r0, r1, path = crack
    cut = dict((r, x) for (x, r, g) in path)
    cxi, span, half = int(st.cx), max(1, r1 - r0), st.hw / 2.0
    split = ease_out_cubic((s - 0.8) / 0.6) if s > 0.8 else 0.0
    sep = max(1, st.hw // 20) * split
    w, h = scr.w, scr.h
    chs, fgs, bgs = scr.ch, scr.fg, scr.bg

    def offset(r, side):
        return shake + side * int(round(sep * (1.0 - 0.75 * clamp((r - r0) / span))))

    for (c, r, g, f, b) in frozen:
        k = cut.get(r, cxi)
        if split > 0.0 and c == k and r0 <= r <= r1:
            continue
        dy = 0
        if s > 1.1:
            out = abs(c + 0.5 - st.cx) / half
            if out > 0.45 and s > 1.1 + (1.0 - out) * 0.6:
                dy = 1
        x, y = c + offset(r, -1 if c < k else 1), r + dy
        if 0 <= x < w and 0 <= y < h:
            i = y * w + x
            chs[i], fgs[i], bgs[i] = g, f, b
    if s < 0.2:
        return
    heat = clamp((s - 0.8) / 0.9)
    if heat < 0.6:
        hot = mix((255, 250, 235), (255, 90, 60), heat / 0.6)
    else:
        hot = mix((255, 90, 60), (70, 60, 60), (heat - 0.6) / 0.4)
    sides = (-1, 1) if split > 0.0 else (0,)
    for (x, r, g) in path[:int(len(path) * smooth((s - 0.2) / 0.6)) + 1]:
        cell = fmap.get((x, r))
        bgc = mul(unpack(cell[2]), 0.45) if cell else None
        for side in sides:
            put_cell(scr, x + offset(r, side), r, g, hot, bgc, 1.0, True)


class Melt:
    """The grey picture sags and stretches down the screen column by column
    like hot wax, dripping into a puddle that evaporates into the dark."""

    def __init__(self, st, snap, t0):
        self.st, self.t0 = st, t0
        w, h = st.w, st.h
        ch, fg, bg = snap
        base = st.dark(0)
        cols = [[] for _ in range(w)]
        for i in range(w * h):
            b, d = bg[i], base[i]
            coloured = (abs(((b >> 16) & 255) - ((d >> 16) & 255)) > 6 or
                        abs(((b >> 8) & 255) - ((d >> 8) & 255)) > 6 or
                        abs((b & 255) - (d & 255)) > 6)
            if coloured or ch[i] != " ":
                cols[i % w].append((i // w, ch[i], unpack(fg[i] & 0xFFFFFF),
                                    unpack(b) if coloured else None))
        self.cols = cols
        self.rows = [[cell[0] for cell in col] for col in cols]

        def wobble(passes):
            raw = [random.random() for _ in range(w)]
            for _ in range(passes):
                raw = [(raw[max(0, x - 1)] + 2.0 * raw[x] + raw[min(w - 1, x + 1)]) * 0.25
                       for x in range(w)]
            lo, hi = min(raw), max(raw)
            return [(v - lo) / max(1e-6, hi - lo) for v in raw]

        n1, n2 = wobble(4), wobble(2)
        self.delay, self.grav = [], []
        for x in range(w):
            d, g = 0.05 + 0.9 * n1[x] + random.uniform(0.0, 0.15), 15.0 + 12.0 * n2[x]
            if random.random() < 0.12:              # a few runaway drips
                d, g = max(0.0, d - 0.3), g * 1.35
            self.delay.append(d)
            self.grav.append(g)
        self.vmax = max(18.0, h * 0.9)
        self.passed = [0] * w
        self.puddle = [0.0] * w
        self.drops = []
        self.dacc = 0.0

    def offset(self, x, el):
        """How far column x has slid: gravity first, then a viscous top speed."""
        tau = el - self.delay[x]
        if tau <= 0.0:
            return 0.0, 0.0
        g, v = self.grav[x], self.vmax
        tv = v / g
        if tau < tv:
            return 0.5 * g * tau * tau, g * tau
        return 0.5 * v * tv + v * (tau - tv), v

    def step(self, scr, s, dt):
        """Draw one melt frame; returns True once everything is gone."""
        st = self.st
        el = s - self.t0
        w, h = st.w, st.h
        level = min(10, int(el / 2.2 * 10.0))
        scr.begin(st.dark(level))
        chs, fgs, bgs = scr.ch, scr.fg, scr.bg
        left, edges = 0, []
        for x in range(w):
            col = self.cols[x]
            if not col:
                continue
            o, vel = self.offset(x, el)
            a, b = 0.55 * o, 1.0 + 0.45 * o / h
            fade = 1.0 - o / (2.2 * h)
            gone = len(col) - bisect_left(self.rows[x], (h - a) / b)
            if gone > self.passed[x]:
                self.puddle[x] += (gone - self.passed[x]) * 0.16 * max(0.0, fade)
                self.passed[x] = gone
            if gone >= len(col) or fade <= 0.0:
                continue
            left += 1
            fk = fade ** 1.3
            edge = None
            for (sy, c, f, bc) in col:
                top = int(a + b * sy + 0.5)
                if top >= h:
                    break
                bot = min(h - 1, max(top, int(a + b * (sy + 1) + 0.5) - 1))
                fc = pack((f[0] * fk, f[1] * fk, f[2] * fk))
                bcc = pack((bc[0] * fk, bc[1] * fk, bc[2] * fk)) if bc is not None else -1
                if bot > top:                       # stretched: leave a gooey streak
                    if c in SOLID:
                        tg, tf = "\u2588" if UNICODE else c, fc
                    elif c != " ":
                        tg, tf = DRIP, pack((f[0] * fk * 0.55, f[1] * fk * 0.55, f[2] * fk * 0.55))
                    else:
                        tg, tf = " ", fc
                    for y in range(top, bot):
                        i = y * w + x
                        chs[i], fgs[i] = tg, tf
                        if bcc >= 0:
                            bgs[i] = bcc
                i = bot * w + x
                chs[i], fgs[i] = c, fc
                if bcc >= 0:
                    bgs[i] = bcc
                edge = (bot, (bc if bc is not None and c == " " else f), fk)
            if edge is not None and vel > 0.0 and edge[0] < h - 2:
                edges.append((x, edge[0], edge[1], edge[2], vel))
        self.dacc += dt * len(edges) * 0.2
        while self.dacc >= 1.0 and edges:
            self.dacc -= 1.0
            x, y, c, fk, vel = random.choice(edges)
            self.drops.append([x, y + 1.0, vel + random.uniform(4.0, 12.0), mul(c, fk)])
        alive = []
        for d in self.drops:
            d[2] += 30.0 * dt
            d[1] += d[2] * dt
            if d[1] >= h - 1:
                self.puddle[d[0]] += 0.1 + 0.25 * d[3][0] / 255.0
                continue
            alive.append(d)
            y = int(d[1])
            for j in (2, 1):
                scr.blend(d[0], y - j, DRIP, mul(d[3], 0.3 * (3 - j)), 1.0)
            scr.blend(d[0], y, DROP, d[3], 1.0, True)
        self.drops = alive
        p, decay = self.puddle, math.exp(-dt * 1.4)
        p = [(p[max(0, x - 1)] + 2.0 * p[x] + p[min(w - 1, x + 1)]) * 0.25 * decay
             for x in range(w)]
        self.puddle = p
        pt = len(PUDDLE) - 1
        for x in range(w):
            if p[x] > 0.03:
                lv = min(1.0, p[x])
                v = 35 + 150 * lv
                scr.blend(x, h - 1, PUDDLE[int(lv * pt + 0.5)], (v, v, v), 1.0)
        return el > 7.5 or (left == 0 and not alive and level >= 10 and max(p) < 0.04)


# --------------------------------------------------------------------------
# the app: frame pacing, resizing and the three scenes
# --------------------------------------------------------------------------
class App:
    def __init__(self, term):
        self.term = term
        self.inp = Input(term)
        self.size = None
        self.st = self.scr = self.world = None
        self.last = time.monotonic()
        self.t = self.phase = self.orbit = self.hn = 0.0

    def check_size(self):
        size = self.term.size()
        if size == self.size:
            return False
        self.size = size
        self.term.write("\x1b[0m\x1b[2J")
        w, h = size
        if w < MIN_W or h < MIN_H:
            self.st = self.scr = None
        else:
            self.st, self.scr = Stage(w, h), Screen(w, h)
        return True

    def tick(self):
        """Pace to FPS while collecting input; returns (dt, events)."""
        events = []
        deadline = self.last + FRAME
        while True:
            left = deadline - time.monotonic()
            events.extend(self.inp.poll(left if left > 0.0 else 0.0))
            if left <= 0.0 or time.monotonic() >= deadline:
                break
        now = time.monotonic()
        dt = min(0.1, max(0.0, now - self.last))
        self.last = now
        self.check_size()
        return dt, events

    def wait_size(self):
        """Polite note while the terminal is too small. False = the user quit."""
        shown = None
        while self.st is None:
            if shown != self.size:
                shown = self.size
                w, h = shown
                out = ["\x1b[0m\x1b[2J", _sgr(pack(PINK), 0)]
                for k, s in enumerate(("make the terminal bigger " + HEART_TXT,
                                       "(now %dx%d, need %dx%d)" % (w, h, MIN_W, MIN_H))):
                    out.append("\x1b[%d;%dH%s" % (max(1, h // 2 + k), max(1, (w - len(s)) // 2 + 1), s))
                out.append("\x1b[0m")
                self.term.write("".join(out))
            dt, events = self.tick()
            if any(e[0] == "key" and e[1] in QUIT_KEYS for e in events):
                return False
        return True

    def present(self):
        self.term.write(self.scr.render())

    def hit_button(self, x, y):
        st = self.st
        if st.bty <= y <= st.bty + 2:
            if st.yes_x <= x < st.yes_x + BTN_W:
                return "yes"
            if st.no_x <= x < st.no_x + BTN_W:
                return "no"
        return None

    def stage_world(self):
        if self.world is None or self.world.st is not self.st:
            self.world = World(self.st)
        return self.world

    # ---------------------------------------------------------------- idle
    def idle(self):
        """Intro + the question. Returns 'yes', 'no' or None when quitting."""
        t = hy = hn = 0.0
        shock_t0 = T_HEART
        while True:
            dt, events = self.tick()
            if self.st is None:
                if not self.wait_size():
                    return None
                continue
            st, scr = self.st, self.scr
            world, nm = self.stage_world(), st.name
            if getattr(st, "intro", None) is None:
                st.intro = HeartIntro(st)
            t += dt
            answer = None
            for e in events:
                kind = e[0]
                if kind == "key" and e[1] in QUIT_KEYS:
                    return None
                if kind in ("key", "click") and t < T_BUTTONS:
                    if t < T_HEART:
                        shock_t0 = T_HINT
                    t = T_HINT
                elif kind == "key":
                    answer = {"y": "yes", "Y": "yes", "n": "no", "N": "no"}.get(e[1])
                elif kind == "click":
                    x, y = e[1], e[2]
                    answer = self.hit_button(x, y)
                    if answer is None:
                        if nm.hit(x, y):
                            nm.click(x, y, t)
                            world.burst(x, y, 18, 22.0, STAR_COLS, TWINKLE, (0.5, 1.0), 2.5)
                        else:
                            world.burst(x, y, 26, 24.0, [hsv(random.random(), 0.5, 1.0)
                                                         for _ in range(4)], life=(0.5, 1.1), grav=3.0)
                elif kind == "move" and t > T_HEART:
                    world.trail(e[1], e[2], t)
                if answer:
                    self.t, self.hn = t, hn
                    return answer
            mouse = self.inp.mouse
            over = self.hit_button(mouse[0], mouse[1]) if (mouse and t >= T_BUTTONS) else None
            k = min(1.0, dt * 10.0)
            hy += ((1.0 if over == "yes" else 0.0) - hy) * k
            hn += ((1.0 if over == "no" else 0.0) - hn) * k
            self.phase += dt * (80.0 + 50.0 * hy - 22.0 * hn) / 60.0
            self.orbit += dt * 1.1
            beat = heartbeat(self.phase % 1.0)
            mood = 0.55 * hn
            appear = smooth((t - T_HEART) / 0.6)
            nm.update(t, dt, mouse, 3.0, T_NAME, t >= T_NAME)
            world.update(dt, t, floaters=(1.2 + 4.0 * hy) * (1.0 - hn) * appear, meteors=True)

            scr.begin(st.base((0.55 + 0.45 * beat) * (1.0 + 0.6 * hy - 0.5 * hn) * appear))
            st.draw_stars(scr, t, smooth(t / 1.2))
            world.draw_back(scr, t, mood)
            draw_orbit(scr, st, self.orbit, False, appear, mood)
            if t < T_HEART:
                st.intro.draw(scr, t)
            else:
                age = t - shock_t0
                st.heart.draw(scr, 1.0 + 0.06 * beat, t, beat, mood=mood,
                              flash=0.85 * max(0.0, 1.0 - age / 0.5))
                shockwave(scr, st, age, 70.0, (255, 160, 210), 1.2)
            draw_orbit(scr, st, self.orbit, True, appear, mood)
            if t >= T_NAME:
                nm.draw(scr, t, beat, mood=mood * 0.6)
            draw_question(scr, st, t, t - T_TEXT, 1.0, beat)
            draw_yesno(scr, st, t, t - T_YESNO, hy, hn, 1.0,
                       1 if hn > 0.5 and random.random() < 0.35 else 0)
            draw_button(scr, st, st.yes_x, "YES", YES_PAL, t, hy, (t - T_BUTTONS) / 0.5)
            draw_button(scr, st, st.no_x, "NO", NO_PAL, t, hn, (t - T_BUTTONS - 0.12) / 0.5,
                        dx=random.choice((-1, 0, 1)) if hn > 0.5 else 0)
            world.draw_front(scr, t, mood)
            draw_hint(scr, st, t, smooth((t - T_HINT) / 0.8))
            self.present()

    # ----------------------------------------------------------------- YES
    def yes_scene(self):
        s, first = 0.0, True
        while True:
            dt, events = self.tick()
            if self.st is None:
                if not self.wait_size():
                    return
                continue
            st, scr = self.st, self.scr
            world, nm = self.stage_world(), st.name
            if first:
                first = False
                nm.flash = [self.t] * len(NAME)
                world.burst(st.cx, st.cy, 60, 32.0, LOVE_COLS, HEARTS_G, (1.2, 2.4), 7.0)
            s += dt
            self.t += dt
            t = self.t
            for e in events:
                if e[0] == "key":
                    if e[1] in QUIT_KEYS or s > 1.5:
                        return
                elif e[0] == "click":
                    if nm.hit(e[1], e[2]):
                        nm.click(e[1], e[2], t)
                        world.burst(e[1], e[2], 18, 22.0, STAR_COLS, TWINKLE, (0.5, 1.0), 2.5)
                    else:
                        world.explode(e[1], e[2], t, back=False)
                elif e[0] == "move":
                    world.trail(e[1], e[2], t)
            self.phase += dt * 2.0
            self.orbit += dt * 1.8
            beat = heartbeat(self.phase % 1.0)
            nm.update(t, dt, self.inp.mouse, 18.0)
            world.update(dt, t, floaters=3.0, confetti=40.0 if s < 4.0 else 12.0,
                         fireworks=1.6 if s > 0.3 else 0.0)

            scr.begin(st.base((0.75 + 0.55 * beat) * 1.15))
            draw_rays(scr, st, t, smooth((s - 0.2) / 1.0))
            st.draw_stars(scr, t)
            world.draw_back(scr, t)
            draw_orbit(scr, st, self.orbit, False)
            st.heart.draw(scr, 1.0 + 0.08 * ease_out_elastic(s / 1.4) + 0.05 * beat, t, beat,
                          rainbow=smooth(s / 0.6), flash=max(0.0, 1.0 - s / 0.35))
            shockwave(scr, st, s, 60.0, GOLD, 1.5, 0.45)
            draw_orbit(scr, st, self.orbit, True)
            nm.draw(scr, t, beat, rainbow=smooth(s / 0.8), wave=True, glow=1.3)
            fade = 1.0 - s / 0.4
            if fade > 0.0:
                draw_question(scr, st, t, 99.0, fade, beat)
                draw_yesno(scr, st, t, 99.0, 1.0, 0.0, fade)
                draw_button(scr, st, st.yes_x, "YES", YES_PAL, t, 1.0, flash=fade, alpha=fade)
                draw_button(scr, st, st.no_x, "NO", NO_PAL, t, alpha=fade)
            if UNICODE and len(BANNER[0]) <= st.w - 4 and st.qy + 6 <= st.h - 2:
                draw_banner(scr, st, t, s)
                draw_subtitle(scr, st, t, s - 1.3, st.qy + 6)
            else:
                draw_banner_plain(scr, st, t, s)
                draw_subtitle(scr, st, t, s - 1.3, st.qy + 2)
            world.draw_front(scr, t)
            draw_hint(scr, st, t, smooth((s - 3.0) / 0.8), "press any key to exit " + HEART_TXT)
            self.present()

    # ------------------------------------------------------------------ NO
    def no_scene(self):
        s, melt, black, debris = 0.0, None, None, False
        frozen_st = frozen = fmap = crack = None
        mood = 0.55 * self.hn
        while True:
            dt, events = self.tick()
            if any(e[0] == "key" and e[1] in QUIT_KEYS for e in events):
                return
            st, scr = self.st, self.scr
            if melt is not None and st is not melt.st:
                return                      # a resize during the melt just ends it
            if st is None:
                if not self.wait_size():
                    return
                continue
            s += dt
            if s >= 3.6 and (melt is not None or scr.prev is not None):
                if melt is None:
                    melt = Melt(st, scr.prev, s)
                if black is None:
                    if melt.step(scr, s, dt):
                        black = s
                else:
                    scr.begin(st.dark(10))
                    if s - black > 1.3:
                        return
                self.present()
                continue
            world, nm = self.stage_world(), st.name
            slow = 1.0 - 0.85 * smooth((s - 1.2) / 1.8)
            self.t += dt * slow
            t = self.t
            fade = 1.0 - smooth(s / 0.8)
            self.phase += dt * 1.2 * fade
            self.orbit += dt * 1.1 * fade
            beat = heartbeat(self.phase % 1.0) * fade
            nm.update(t, dt * slow, None, 3.0 * slow, hover_ok=False)
            world.update(dt * slow, t)

            scr.begin(st.base((0.55 + 0.45 * beat) * (1.0 - smooth(s / 1.0))))
            st.draw_stars(scr, t, 1.0 - 0.7 * smooth(s / 2.0))
            world.draw_back(scr, t)
            draw_orbit(scr, st, self.orbit, False, fade)
            if frozen_st is not st:
                frozen_st = st
                st.heart.draw(scr, 1.0, t, 0.0, mood=mood)
                frozen, fmap = [], {}
                for cell in st.heart.cells(1.0):
                    i = cell[0]
                    item = (scr.ch[i], scr.fg[i], scr.bg[i])
                    frozen.append((cell[1], cell[2]) + item)
                    fmap[(cell[1], cell[2])] = item
                crack = make_crack(st)
            else:
                draw_broken(scr, st, frozen, fmap, crack, s,
                            random.choice((-1, 0, 1)) if 0.2 <= s < 0.8 else 0)
            if s >= 0.8 and not debris:
                debris = True
                for _ in range(25):
                    x, r, g = random.choice(crack[2])
                    a = random.uniform(0.0, 2.0 * math.pi)
                    sp = random.uniform(6.0, 16.0)
                    world.spark(x, r, math.cos(a) * sp, math.sin(a) * sp / ASPECT - 3.0,
                                random.uniform(0.8, 1.6),
                                random.choice(((235, 230, 225), (200, 195, 195), (255, 150, 120))),
                                "*+:" + DOT + DOT, 14.0, 0.8)
            draw_orbit(scr, st, self.orbit, True, fade)
            nm.draw(scr, t, beat, glow=1.0 - smooth(s / 1.0))
            draw_question(scr, st, t, 99.0)
            draw_yesno(scr, st, t, 99.0, 0.0, max(0.0, 1.0 - s / 0.6))
            draw_button(scr, st, st.yes_x, "YES", YES_PAL, t)
            draw_button(scr, st, st.no_x, "NO", NO_PAL, t, flash=max(0.0, 1.0 - s / 0.3))
            world.draw_front(scr, t)
            draw_hint(scr, st, t, 1.0 - smooth(s / 1.0))
            if s >= 1.2:
                gray_pass(scr, st, smooth((s - 1.2) / 1.8) * (st.maxdist + 10.0))
            self.present()

    def run(self):
        self.term.start()
        try:
            self.check_size()
            answer = self.idle()
            if answer == "yes":
                self.yes_scene()
            elif answer == "no":
                self.no_scene()
            return answer
        finally:
            self.term.stop()


def main():
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Please run me in a real terminal (VS Code: Terminal > New Terminal):\n"
              "    python3 heart_masterchef.py")
        return
    term = WinTerm() if os.name == "nt" else PosixTerm()
    try:
        answer = App(term).run()
    except KeyboardInterrupt:
        answer = None
    if answer == "yes":
        print("\x1b[1m" + _sgr(pack(PINK), 0) + HEART_TXT + " Yes, Chef! It's a date, Karolainy! "
              + HEART_TXT + "\x1b[0m")


if __name__ == "__main__":
    main()
