# Clawd 日常表情包生成器（大像素版）
# 用法: python make_stickers.py  -> out/gif (240 动图), out/png (480 静图), sheet.png, frames.png
#
# 场景画在 26x22 的大格子上（一格 = Clawd 的一个身体单位），字幕在 80x80 细网格上；
# 旧说明：一切都画在 80x80 的逻辑像素网格上，再按整数倍最近邻放大（GIF x3，PNG x6），
# 所以 Clawd、道具、文字的像素大小完全一致。
# 只用官方竖条眼睛、无腮红，靠身体动作和少量道具表达情绪。
# Clawd 沿用 ClawdPet 桌宠的比例（14x10 单位，每单位 = 3 像素）：身体 30x24、手 6x6、腿 3x6、眼 3x6。
# 动作参考：Codrops《Reverse-Engineering Claude AI's Mascot Animations》（下蹲预备→起跳拉伸→落地挤压、
# 挥旗摆动序列、撒彩纸），clawd-pet 的状态清单，以及 Claude Code 的 ✻ 思考转圈符。
import math
import os
import random
import re

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pack")
N = 80

# ───────── 调色板 ─────────
BODY = (0xD9, 0x77, 0x57)
BODY_D = (0xB8, 0x5C, 0x40)
ANGRY = (0xE8, 0x4A, 0x3A)
INK = (0x1F, 0x1E, 0x1D)
WHITE = (0xFF, 0xFF, 0xFF)
CREAM = (0xF0, 0xEE, 0xE6)
BLUSH = (0xF4, 0xA6, 0x95)
RED = (0xE5, 0x48, 0x4D)
PINK = (0xF4, 0x7C, 0x9A)
YEL = (0xF5, 0xB8, 0x3D)
YEL2 = (0xFF, 0xE0, 0x7A)
BLUE = (0x4F, 0xA8, 0xEE)
BLUE_L = (0xA8, 0xD8, 0xFF)
GREEN = (0x46, 0xB0, 0x52)
GREEN_D = (0x2A, 0x7A, 0x36)
GREY = (0x8E, 0x8E, 0x98)
GREY_D = (0x5A, 0x5A, 0x64)
LGREY = (0xD6, 0xD6, 0xDE)
BROWN = (0x8A, 0x5A, 0x3C)
TEA = (0xC9, 0x9C, 0x6E)
PEARL = (0x3A, 0x2A, 0x22)
CYAN = (0x4F, 0xD8, 0xE0)
MAGENTA = (0xE0, 0x4F, 0xC8)
PURPLE = (0x7A, 0x6A, 0xD8)
TERM = (0x26, 0x25, 0x23)
C_STR = (0x9E, 0xCE, 0x6A)
C_NUM = (0xE5, 0xC0, 0x7B)
C_KW = (0xC6, 0x8A, 0xE8)
C_FN = (0x7A, 0xB8, 0xF5)

# ───────── 像素字体（9 行：0-1 上伸、2-6 x 高、7-8 下伸）─────────
FONT = {
    "a": ["....", "....", ".##.", "...#", ".###", "#..#", ".###", "....", "...."],
    "b": ["#...", "#...", "###.", "#..#", "#..#", "#..#", "###.", "....", "...."],
    "c": ["....", "....", ".###", "#...", "#...", "#...", ".###", "....", "...."],
    "d": ["...#", "...#", ".###", "#..#", "#..#", "#..#", ".###", "....", "...."],
    "e": ["....", "....", ".##.", "#..#", "####", "#...", ".###", "....", "...."],
    "f": ["..##", ".#..", "###.", ".#..", ".#..", ".#..", ".#..", "....", "...."],
    "g": ["....", "....", ".###", "#..#", "#..#", "#..#", ".###", "...#", ".##."],
    "h": ["#...", "#...", "###.", "#..#", "#..#", "#..#", "#..#", "....", "...."],
    "i": ["#", ".", "#", "#", "#", "#", "#", ".", "."],
    "j": [".#", "..", "##", ".#", ".#", ".#", ".#", ".#", "#."],
    "k": ["#...", "#...", "#..#", "#.#.", "##..", "#.#.", "#..#", "....", "...."],
    "l": ["#.", "#.", "#.", "#.", "#.", "#.", ".#", "..", ".."],
    "m": [".....", ".....", "####.", "#.#.#", "#.#.#", "#.#.#", "#.#.#", ".....", "....."],
    "n": ["....", "....", "###.", "#..#", "#..#", "#..#", "#..#", "....", "...."],
    "o": ["....", "....", ".##.", "#..#", "#..#", "#..#", ".##.", "....", "...."],
    "p": ["....", "....", "###.", "#..#", "#..#", "#..#", "###.", "#...", "#..."],
    "q": ["....", "....", ".###", "#..#", "#..#", "#..#", ".###", "...#", "...#"],
    "r": ["...", "...", "#.#", "##.", "#..", "#..", "#..", "...", "..."],
    "s": ["....", "....", ".###", "#...", ".##.", "...#", "###.", "....", "...."],
    "t": [".#.", ".#.", "###", ".#.", ".#.", ".#.", "..#", "...", "..."],
    "u": ["....", "....", "#..#", "#..#", "#..#", "#..#", ".###", "....", "...."],
    "v": ["...", "...", "#.#", "#.#", "#.#", "#.#", ".#.", "...", "..."],
    "w": [".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#.", ".....", "....."],
    "x": ["...", "...", "#.#", "#.#", ".#.", "#.#", "#.#", "...", "..."],
    "y": ["....", "....", "#..#", "#..#", "#..#", "#..#", ".###", "...#", ".##."],
    "z": ["....", "....", "####", "...#", ".##.", "#...", "####", "....", "...."],
    "A": [".##.", "#..#", "#..#", "####", "#..#", "#..#", "#..#", "....", "...."],
    "E": ["####", "#...", "#...", "###.", "#...", "#...", "####", "....", "...."],
    "G": [".###", "#...", "#...", "#.##", "#..#", "#..#", ".###", "....", "...."],
    "H": ["#..#", "#..#", "#..#", "####", "#..#", "#..#", "#..#", "....", "...."],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
    "K": ["#..#", "#..#", "#.#.", "##..", "#.#.", "#..#", "#..#", "....", "...."],
    "L": ["#...", "#...", "#...", "#...", "#...", "#...", "####", "....", "...."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#", ".....", "....."],
    "O": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", ".##.", "....", "...."],
    "P": ["###.", "#..#", "#..#", "###.", "#...", "#...", "#...", "....", "...."],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###.", "....", "...."],
    "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "...", "..."],
    "V": ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#..", ".....", "....."],
    "0": [".##.", "#..#", "#.##", "##.#", "#..#", "#..#", ".##.", "....", "...."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
    "2": [".##.", "#..#", "...#", "..#.", ".#..", "#...", "####", "....", "...."],
    "3": ["###.", "...#", "...#", ".##.", "...#", "...#", "###.", "....", "...."],
    "4": ["#..#", "#..#", "#..#", "####", "...#", "...#", "...#", "....", "...."],
    "5": ["####", "#...", "###.", "...#", "...#", "#..#", ".##.", "....", "...."],
    "6": [".##.", "#...", "#...", "###.", "#..#", "#..#", ".##.", "....", "...."],
    "7": ["####", "...#", "..#.", ".#..", ".#..", ".#..", ".#..", "....", "...."],
    "8": [".##.", "#..#", "#..#", ".##.", "#..#", "#..#", ".##.", "....", "...."],
    "9": [".##.", "#..#", "#..#", ".###", "...#", "...#", ".##.", "....", "...."],
    "_": ["....", "....", "....", "....", "....", "....", "....", "####", "...."],
    "(": [".#", "#.", "#.", "#.", "#.", "#.", "#.", "#.", ".#"],
    ")": ["#.", ".#", ".#", ".#", ".#", ".#", ".#", ".#", "#."],
    "'": ["#", "#", ".", ".", ".", ".", ".", ".", "."],
    "*": ["...", "...", "#.#", ".#.", "#.#", "...", "...", "...", "..."],
    "+": ["...", "...", "...", ".#.", "###", ".#.", "...", "...", "..."],
    "-": ["...", "...", "...", "...", "###", "...", "...", "...", "..."],
    "=": ["...", "...", "...", "###", "...", "###", "...", "...", "..."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###.", ".....", "....."],
    "%": ["##...", "##..#", "...#.", "..#..", ".#...", "#..##", "...##", ".....", "....."],
    "?": [".##.", "#..#", "...#", "..#.", ".#..", "....", ".#..", "....", "...."],
    "!": ["#", "#", "#", "#", "#", ".", "#", ".", "."],
    ".": [".", ".", ".", ".", ".", ".", "#", ".", "."],
    ">": ["...", "...", "#..", ".#.", "..#", ".#.", "#..", "...", "..."],
    "/": ["..#", "..#", ".#.", ".#.", ".#.", "#..", "#..", "...", "..."],
    "B": ["###.", "#..#", "#..#", "###.", "#..#", "#..#", "###.", "....", "...."],
    "D": ["###.", "#..#", "#..#", "#..#", "#..#", "#..#", "###.", "....", "...."],
    "R": ["###.", "#..#", "#..#", "###.", "#.#.", "#..#", "#..#", "....", "...."],
    "Z": ["####", "...#", "..#.", ".#..", "#...", "#...", "####", "....", "...."],
    " ": ["..", "..", "..", "..", "..", "..", "..", "..", ".."],
}
for _k, _g in FONT.items():
    assert len(_g) == 9 and len(set(map(len, _g))) == 1, _k


def text_w(s):
    return sum(len(FONT[ch][0]) + 1 for ch in s) - 1



KEYWORDS = {"return", "await", "import", "throw", "true", "false", "sudo", "git", "rm", "let", "DROP", "TABLE"}


def tokens(code):
    out = []
    for m in re.finditer(r"//.*|'[^']*'|\d+%?|[A-Za-z_@][\w@]*|\s+|.", code):
        t = m.group(0)
        rest = code[m.end():]
        if t.startswith("//"):
            col = GREY
        elif t[0] == "'":
            col = C_STR
        elif t[0].isdigit():
            col = C_NUM
        elif t in KEYWORDS:
            col = C_KW
        elif rest.startswith("("):
            col = C_FN
        elif t[0] == "@" or (t.isupper() and len(t) > 1):
            col = C_NUM
        else:
            col = CREAM
        out.append((t, col))
    return out




# ═════════ 大像素绘制层 ═════════
# 场景画在 26x22 的粗网格上（一格 = Clawd 身体的一个单位），整体放大 3 倍贴到 80x80 的 (1,0)；
# 字幕、气泡、小字画在 80x80 的细网格上。
CW, CH, CS = 26, 22, 3
G = 22  # 地面行（场景底边外）

PAL = {"k": INK, "R": RED, "P": PINK, "W": WHITE, "w": WHITE, "Y": YEL, "y": YEL2, "o": YEL,
       "O": (0xFF, 0xF4, 0xC8), "M": (0xF2, 0xD2, 0x7A), "G": GREEN, "d": GREEN_D, "B": BLUE,
       "L": BLUE_L, "e": INK, "T": (0x3F, 0x80, 0xC0), "b": (0x4E, 0x7C, 0xC2), "c": CREAM,
       "t": TEA, "p": PEARL, "C": (0x6B, 0x45, 0x2E), "N": C_FN, "Q": (0x3F, 0x80, 0xD8),
       "l": LGREY, "g": GREY, "#": BODY, "Z": PURPLE}
FISH_PAL = dict(PAL, B=(0x6F, 0xA8, 0xDC))


class Canvas:
    def __init__(self, t=0):
        self.g = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        self.gp = self.g.load()
        self.fine = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        self.fp = self.fine.load()
        self.t = t

    # ── 粗网格 ──
    def dot(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < CW and 0 <= y < CH:
            self.gp[x, y] = c + (255,)

    def rect(self, x, y, w, h, c):
        x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
        for yy in range(max(0, y), min(CH, y + h)):
            for xx in range(max(0, x), min(CW, x + w)):
                self.gp[xx, yy] = c + (255,)

    def sprite(self, rows, x, y, pal=PAL, override=None):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.dot(x + i, y + j, override or pal[ch])

    # ── 细网格（文字、气泡）──
    def fdot(self, x, y, c):
        if 0 <= x < N and 0 <= y < N:
            self.fp[x, y] = c + (255,)

    def frect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(N, y + h)):
            for xx in range(max(0, x), min(N, x + w)):
                self.fp[xx, yy] = c + (255,)

    def text(self, s, x, y, col, outline=None):
        x, y = int(round(x)), int(round(y))
        for pass_ in ((0,) if not outline else (1, 0)):
            cx = x
            for ch in s:
                g = FONT[ch]
                for j, row in enumerate(g):
                    for i, v in enumerate(row):
                        if v == "#":
                            if pass_:
                                for ax in (-1, 0, 1):
                                    for ay in (-1, 0, 1):
                                        self.fdot(cx + i + ax, y + j + ay, outline)
                            else:
                                self.fdot(cx + i, y + j, col)
                cx += len(g[0]) + 1
        return cx

    def gtext(self, s, gx, gy, col, outline=WHITE):
        """按粗网格坐标放细字（左上角）"""
        return self.text(s, 1 + gx * CS, gy * CS, col, outline)

    def bubble(self, gx, gy, s):
        x, y = int(round(1 + gx * CS)), int(round(gy * CS))
        w = text_w(s) + 6
        self.frect(x + 1, y, w - 2, 13, INK)
        self.frect(x, y + 1, w, 11, INK)
        self.frect(x + 1, y + 1, w - 2, 11, WHITE)
        self.frect(x + 2, y + 13, 3, 1, INK)
        self.frect(x + 2, y + 14, 1, 1, INK)
        self.frect(x + 3, y + 12, 1, 1, WHITE)
        self.text(s, x + 3, y + 2, INK)

    def caption(self, code):
        """Claude Code 输入框：深色底 + 橙色边 + 橙色 > + 语法高亮 + 闪烁光标"""
        w = text_w("> " + code) + 4
        assert w <= 70, (code, w)
        bw = w + 8
        x0 = (N - bw) // 2
        self.frect(x0 + 1, 66, bw - 2, 13, TERM)
        self.frect(x0 + 1, 66, bw - 2, 1, BODY)
        self.frect(x0 + 1, 78, bw - 2, 1, BODY)
        self.frect(x0, 67, 1, 11, BODY)
        self.frect(x0 + bw - 1, 67, 1, 11, BODY)
        x = self.text(">", x0 + 3, 68, BODY) + 2
        for tok, col in tokens(code):
            x = self.text(tok, x, 68, col)
        if (self.t // 400) % 2 == 0:
            self.frect(x, 70, 3, 5, CREAM)

    def glitch(self, seed):
        rnd = random.Random(seed)
        src = self.g.copy()
        for _ in range(3):
            y0 = rnd.randint(9, 19)
            h = rnd.randint(1, 2)
            sh = rnd.choice((-2, -1, 1, 2))
            band = src.crop((0, y0, CW, y0 + h))
            self.g.paste((0, 0, 0, 0), (0, y0, CW, y0 + h))
            self.g.paste(band, (sh, y0))
            tint = rnd.choice((CYAN, MAGENTA))
            px = self.g.load()
            for yy in range(y0, min(CH, y0 + h)):
                for xx in range(CW):
                    if px[xx, yy][:3] == BODY and rnd.random() < 0.6:
                        px[xx, yy] = tint + (255,)
        self.gp = self.g.load()

    def compose(self):
        out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        out.alpha_composite(self.g.resize((CW * CS, CH * CS), Image.NEAREST), (1, 0))
        out.alpha_composite(self.fine)
        return out


# ── Clawd：14x10 格（身体 10x8、手 2x2、腿 1x2、眼 1x2）──
def clawd(c, dx=0, dy=0, sq=0, la=0, ra=0, lx=0, rx=0, eyes="open", ex=0, ey=0, eyl=0, eyr=0,
          lift=(0, 0, 0, 0), air=False, col=BODY, blush=False, hug=False, legs=True, arms=True):
    bw, bh = 10 + sq, 8 - sq
    bl = 8 - sq // 2 + dx
    bb = 20 + dy
    bt = bb - bh
    if legs:
        for i, rel in enumerate((0, 2, bw - 3, bw - 1)):
            bot = bb + 2 - lift[i] if air else G - lift[i]
            if bot > bb:
                c.rect(bl + rel, bb, 1, bot - bb, col)
    ay = bb - 4
    if arms and not hug:
        c.rect(bl - 2 - lx, ay + la, 2 + lx, 2, col)
        c.rect(bl + bw, ay + ra, 2 + rx, 2, col)
    c.rect(bl, bt, bw, bh, col)
    if hug:
        c.rect(bl - 1, ay + la, 3, 2, BODY_D)
        c.rect(bl + bw - 2, ay + ra, 3, 2, BODY_D)
    e0 = 2 if bh >= 7 else 1 if bh >= 5 else 0
    for side, x in ((0, bl + 2 + ex), (1, bl + bw - 3 + ex)):
        y = bt + e0 + ey + (eyl if side == 0 else eyr)
        if blush:
            c.rect(x - 1 if side == 0 else x, y + 2, 2, 1, BLUSH)
        eye(c, eyes, side, x, y)
    return bl, bt, bw, bh


def eye(c, kind, side, x, y):
    D = lambda a, b: c.dot(a, b, INK)
    s = -1 if side == 0 else 1  # 朝外的方向
    if kind == "open":
        c.rect(x, y, 1, 2, INK)
    elif kind == "happy":      # ^
        D(x - 1, y + 1); D(x, y); D(x + 1, y + 1)
    elif kind == "closed":     # —
        c.rect(x - 1, y + 1, 3, 1, INK)
    elif kind == "gt":         # > <
        D(x + s, y); D(x, y + 1); D(x + s, y + 2)
    elif kind == "wide":
        c.rect(x, y - 1, 1, 3, INK)
    elif kind == "angry":
        D(x + s, y); D(x + s, y + 1); D(x, y + 1)
    elif kind == "dot":
        D(x, y + 1)
    elif kind == "x":
        D(x - 1, y); D(x + 1, y); D(x, y + 1); D(x - 1, y + 2); D(x + 1, y + 2)
    elif kind == "droop":
        c.rect(x - 1, y + 1, 3, 1, INK); D(x, y + 2)
    elif kind == "puppy":      # 2x2 大眼 + 高光
        xx = x if side == 0 else x - 1
        c.rect(xx, y, 2, 2, INK); c.dot(xx, y, WHITE)
    elif kind == "sad":        # 八字眉 + 眼
        c.rect(x, y + 1, 1, 1, INK); D(x - s, y)
    elif kind == "heart":
        c.dot(x - 1, y, RED); c.dot(x + 1, y, RED); c.rect(x - 1, y + 1, 3, 1, RED); c.dot(x, y + 2, RED)


def upside_down(c, **kw):
    layer = Canvas(c.t)
    clawd(layer, **kw)
    flipped = layer.g.transpose(Image.FLIP_TOP_BOTTOM)
    shifted = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    shifted.alpha_composite(flipped.crop((0, 0, CW, CH - 10)), (0, 10))
    c.g.alpha_composite(shifted)
    c.gp = c.g.load()


# ── 大格子道具 ──
HEART = [".#.#.", "#W###", "#####", ".###.", "..#.."]
HEART_B = [".##.##.", "#W#####", "#######", ".#####.", "..###..", "...#..."]
HEART_S = ["#.#", "###", ".#."]
SUN_A = ["...y...", ".......", "..ooo..", "y.oOo.y", "..ooo..", ".......", "...y..."]
SUN_B = [".y...y.", ".......", "..ooo..", "..oOo..", "..ooo..", ".......", ".y...y."]
MOON = [".MM", "MM.", "MM.", ".MM"]
CHECK = ["....G", "...GG", "G.GG.", "GGG..", ".G..."]
XMARK = ["R...R", ".R.R.", "..R..", ".R.R.", "R...R"]
EXCL = ["R", "R", "R", ".", "R"]
QMARK = ["QQQ", "..Q", ".QQ", "...", ".Q."]
DROP = [".B", "BB"]
NOTE = [".N", ".N", "NN"]
FISH_A = [".BBB.T", "BeBBBT", ".BBB.T"]
FISH_B = [".BBB..", "BeBBTT", ".BBB.."]
BOWL = [".www.", "bbbbb", ".bbb."]
CUP = ["ccc", "ttt", "tpt"]
HAT = ["..W..", "..P..", ".PYP.", "PYPYP"]
POPCORN = ["c.cc", "cccc", "RwRw", "RwRw", ".wR."]
MUG = ["CCC.", "WWWW", "WWW."]
BUG_A = ["GGG", "k.k"]
BUG_B = ["GGG", ".k."]
FLAME_A = ["R.", "RR", "YR"]
FLAME_B = [".R", "RR", "RY"]
SPIN = [
    [".....", ".....", "..#..", ".....", "....."],
    ["..#..", "..#..", "##.##", "..#..", "..#.."],
    ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    ["#.#.#", ".###.", "##.##", ".###.", "#.#.#"],
]
CONF_COL = [RED, YEL, GREEN, BLUE, PINK, PURPLE, CYAN, BODY]
GLOOM = (0x9A, 0x8A, 0xE8)


def puff(c, x, y, big=True):
    if big:
        c.rect(x, y, 2, 2, LGREY)
    else:
        c.dot(x, y, LGREY)


# ═════════ 40 张表情（粗网格坐标）═════════
def s_morning(c, f):
    c.sprite(SUN_A if f % 2 else SUN_B, 0, [10, 9, 8, 6, 4, 3, 2, 1, 1, 1][f])
    if f < 2:
        clawd(c, dy=1, sq=1, la=1, ra=1, eyes="closed")
        c.gtext("z", 20, 9 - f, PURPLE)
    elif f == 2:
        clawd(c, eyes="wide", la=-1, ra=-1)
        c.sprite(EXCL, 12, 5)
    elif f == 3:
        clawd(c, dy=-1, sq=-1, la=-5, ra=-5, eyes="gt")
    elif f == 4:
        clawd(c, dy=1, sq=1, eyes="happy")
    else:
        clawd(c, ra=[-5, -3][f % 2], eyes="happy")
    c.caption("wake_up()")


def s_night(c, f):
    c.sprite(MOON, 21, 1)
    for k, (x, y) in enumerate(((16, 3), (24, 7), (13, 1))):
        if (f + k) % 3:
            c.dot(x, y, YEL2)
    clawd(c, dy=1, sq=[0, 0, 1, 1, 1, 0, 0, 0][f], la=1, ra=1, eyes="closed")
    for k in range(3):
        p = (f + k * 3) % 8
        if p < 6:
            c.gtext("Z" if k != 1 else "z", 19 + p * 0.4, 10 - p, PURPLE)
    c.caption("sleep(8h)")


def s_got(c, f):
    P = [dict(), dict(dy=1, sq=1, la=1, ra=1, eyes="closed"),
         dict(dy=-2, sq=-1, la=-2, ra=-2, air=True, eyes="happy"),
         dict(dy=-3, ra=-5, air=True, lift=(1, 1, 1, 1), eyes="happy"),
         dict(dy=-2, ra=-5, air=True, eyes="happy"),
         dict(dy=1, sq=1, ra=-3, eyes="gt"),
         dict(ra=-5, eyes="happy"), dict(ra=-5, eyes="happy"), dict(ra=-5, eyes="happy")][f]
    clawd(c, **P)
    if f >= 5:
        c.sprite(CHECK, 10, 4 + (1 if f == 5 else 0))
        if f in (5, 6):
            for (x, y) in ((8, 4), (16, 3), (8, 8), (17, 8)):
                c.dot(x, y, YEL)
    c.caption("return 'ok'")


def s_thanks(c, f):
    P = [dict(eyes="happy"), dict(dy=1, sq=1, la=1, ra=1, eyes="closed"),
         dict(dy=2, sq=2, la=2, ra=2, ey=1, eyes="closed"), dict(dy=2, sq=2, la=2, ra=2, ey=1, eyes="closed"),
         dict(dy=1, sq=1, eyes="closed"), dict(dy=-1, la=-2, ra=-2, air=True, eyes="happy"),
         dict(eyes="happy", blush=True), dict(eyes="happy", blush=True),
         dict(eyes="happy", blush=True), dict(eyes="happy", blush=True)][f]
    clawd(c, **P)
    if f >= 5:
        k = f - 5
        c.sprite(HEART_S, 3, 9 - k, PAL, PINK)
        if k >= 1:
            c.sprite(HEART_S, 20, 8 - (k - 1), PAL, PINK)
        c.gtext("++", 17, 4 - k * 0.6, GREEN)
    c.caption("thanks++")


def s_haha(c, f):
    ph = f % 2
    clawd(c, dx=ph, dy=-ph, la=[-3, 0][ph], ra=[0, -3][ph], eyes="gt",
          lift=(1, 0, 0, 1) if ph else (0, 1, 1, 0))
    c.dot(6 + ph - (f % 4) // 2, 12 + (f % 4) // 2, BLUE)
    c.dot(21 + ph + (f % 4) // 2, 12 + (f % 4) // 2, BLUE)
    words = [("ha", 1, 7, 0), ("HA", 19, 4, 2), ("ha", 4, 2, 4), ("HA", 16, 9, 6), ("ha", 10, 1, 5)]
    for s, x, y, start in words:
        age = (f - start) % 8
        if age < 4:
            c.gtext(s, x, y - age * 0.4, RED)
    c.caption("'ha'*999")


def s_fight(c, f):
    sway = [0, 0, -1, -1, 0, 0, 1, 1, 0, 0, -1, -1][f]
    hand = [0, 0, -1, -1, 0, 0, 0, 0, -1, -1, 0, 0][f]
    step = (f // 3) % 2
    bl, bt, bw, bh = clawd(c, dx=sway, ra=-4 + hand, la=[-3, -1][step], eyes="angry",
                           lift=(1, 0, 1, 0) if step else (0, 1, 0, 1))
    c.rect(bl, bt + 1, bw, 1, WHITE)
    c.dot(bl + 4, bt + 1, RED); c.dot(bl + 5, bt + 1, RED)
    c.dot(bl - 1, bt + 1 + (f % 2), WHITE); c.dot(bl - 2, bt + 2 - (f % 2), WHITE)
    px = bl + bw + 2
    top = bt - 6 + hand
    c.rect(px, top, 1, 9, BROWN)
    c.dot(px, top - 1, YEL)
    for i in range(5):
        off = round(0.8 * math.sin(i * 1.3 - f * 1.0))
        for j in range(3):
            c.dot(px + 1 + i, top + j + off, RED if j != 1 else WHITE)
    c.caption("go(go(go))")


def s_there(c, f):
    dxs = [13, 10, 7, 3, -1, 0, 0, 0, 0, 0, 0, 0]
    knock = f in (6, 8)
    walk = f < 4
    clawd(c, dx=dxs[f], sq=1 if f == 4 else 0, ex=-1 if f < 5 else 1,
          ra=-2 if knock else 0, rx=1 if knock else 0,
          lift=((0, 1, 0, 1) if f % 2 else (1, 0, 1, 0)) if walk else (0, 0, 0, 0),
          eyes="open" if f < 10 else "wide")
    if knock:
        c.gtext("tap", 21, 9, INK)
    if f >= 10:
        c.sprite(QMARK, 12, 5 - (1 if f == 10 else 0))
    c.caption("ping @you")


def s_eat(c, f):
    if f < 5:
        clawd(c, ex=(f % 2) * 2 - 1, ey=-1, lift=(0, 0, 0, 1 if f % 2 else 0))
        ring = [(2, 0), (1, 1), (0, 2), (-1, 1), (-2, 0), (-1, -1), (0, -2), (1, -1)]
        for k, (ax, ay) in enumerate(ring):
            c.dot(13 + ax, 6 + ay, BODY if k == (f * 2) % 8 else LGREY)
    elif f == 5:
        clawd(c, eyes="wide", la=-2, ra=-2)
        c.sprite(BOWL, 11, 6)
    else:
        up = f % 2 == 1
        bl, bt, bw, bh = clawd(c, eyes="happy", blush=f > 6, ra=-3 if up else 0)
        c.sprite(BOWL, 11, 17)
        sx, sy = bl + bw + 1, (bt - 1) if up else (bt + 2)
        c.rect(sx, sy, 1, 4, BROWN)
        if up:
            c.dot(sx, sy - 1, WHITE)
            c.gtext("nom", 19, 6 - (f % 4) * 0.3, INK)
        if f == 6:
            for (x, y) in ((8, 9), (18, 9), (13, 10)):
                c.dot(x, y, YEL)
    c.caption("await lunch")


def s_tea(c, f):
    sip = f % 5 in (2, 3, 4)
    bl, bt, bw, bh = clawd(c, la=1, ra=1, eyes="closed" if sip else "happy", dy=1 if sip else 0)
    cx, cy = bl + 4, bt + 5
    c.rect(cx + 2, cy - 2, 1, 2, PINK)
    c.sprite(CUP, cx, cy)
    if sip:
        c.dot(cx + 2, cy - 1 - (f % 5 - 2) % 2, PEARL)
    if f >= 4 and f - 4 < 5:
        k = f - 4
        c.gtext("+1", 20, 8 - k * 0.6, GREEN)
        c.gtext("HP", 20, 11 - k * 0.6, GREEN)
    c.caption("import boba")


def s_fish(c, f):
    if f < 4:
        clawd(c, la=-5, ra=-5, eyes="happy", dy=-(f % 2))
        c.sprite(FISH_A if f % 2 else FISH_B, 10, 7 - (f % 2), FISH_PAL)
    elif f < 6:
        clawd(c, la=-5, ra=-5, eyes="open" if f == 4 else "wide", ex=-1)
        c.sprite(FISH_A, 10, 7, FISH_PAL)
        if f == 5:
            c.sprite(EXCL, 4, 6)
    else:
        if f == 6:
            c.sprite(FISH_B, 11, 11, FISH_PAL)
        else:
            c.sprite(FISH_A if f == 10 else FISH_B, 16, 14, FISH_PAL)
        clawd(c, la=0 if f > 6 else -2, ra=0 if f > 6 else -2,
              eyes="closed" if f == 9 else "open", ex=1, ey=-1)
        if f >= 8:
            c.sprite(NOTE, 21, 7 - (f % 2), PAL)
            c.sprite(DROP, 5, 11 + (f - 8) // 2, PAL)
    c.caption("git stash")


def s_off(c, f):
    ph = f % 4
    lift = [(1, 0, 1, 0), (0, 0, 0, 0), (0, 1, 0, 1), (0, 0, 0, 0)][ph]
    clawd(c, dx=1, dy=[0, -1, 0, -1][ph], la=[-2, 0, 1, 0][ph], ra=[1, 0, -2, 0][ph],
          lift=lift, eyes="happy", ex=1)
    for k, y in enumerate((13, 16, 19)):
        x = (6 - (f * 2 + k * 3)) % 8 - 2
        c.rect(x, y, 3, 1, LGREY)
    a = f % 4
    puff(c, 5 - a, 20 - a // 2, a < 2)
    c.sprite(NOTE, 22, 5 - [0, 1, 0, 1][ph])
    c.caption("exit(0)")


def s_oom(c, f):
    sq = [0, 0, 1, 1, 2, 2, 3, 4, 5, 5, 5, 5][f]
    eyes = "open" if f < 3 else "droop" if f < 9 else "x"
    bl, bt, bw, bh = clawd(c, sq=sq, la=min(2, sq // 2), ra=min(2, sq // 2), eyes=eyes)
    bx, by = 10, 5
    cells = max(0, 4 - f // 2)
    edge = RED if cells == 0 and f % 2 == 0 else INK
    c.rect(bx, by, 6, 1, edge); c.rect(bx, by + 2, 6, 1, edge)
    c.dot(bx, by + 1, edge); c.dot(bx + 5, by + 1, edge); c.dot(bx + 6, by + 1, edge)
    cc = GREEN if cells >= 3 else YEL if cells == 2 else RED
    for i in range(cells):
        c.dot(bx + 1 + i, by + 1, cc)
    if 3 <= f <= 8:
        c.sprite(DROP, bl + bw, bt - 1 + (f - 3) // 2)
    if f >= 9:
        for k in range(3):
            a = f * 1.2 + k * math.tau / 3
            c.dot(13 + round(4 * math.cos(a)), bt - 2 + round(1 * math.sin(a)), YEL)
    c.caption("OOMKilled")


def s_angry(c, f):
    ph = f % 2
    bl, bt, bw, bh = clawd(c, dx=ph, la=[-4, -2][ph], ra=[-2, -4][ph], eyes="angry",
                           col=ANGRY if ph else BODY, lift=(1, 0, 0, 0) if f % 4 < 2 else (0, 0, 0, 1))
    for k, x in enumerate((bl - 2, bl + bw)):
        p = (f + k * 2) % 4
        puff(c, x + (-p // 2 if k == 0 else p // 2), bt - 2 - p, p < 3)
    c.caption("rm -rf calm")


def s_cry(c, f):
    bl, bt, bw, bh = clawd(c, dy=f % 2, la=1 + f % 2, ra=2 - f % 2, eyes="closed")
    ey = bt + 2
    for x in (bl + 2, bl + bw - 3):
        for yy in range(ey + 2, 22):
            if (yy + f) % 3 != 0:
                c.dot(x, yy, BLUE)
    pw = min(16, 4 + f * 2)
    c.rect(13 - pw // 2, 21, pw, 1, BLUE_L)
    c.caption("throw tears")


def s_shock(c, f):
    if f == 0:
        clawd(c)
    elif f in (1, 2):
        clawd(c, dy=-2, sq=-1, la=-5, ra=-5, air=True, lift=(-1, -1, -1, -1), eyes="wide")
        c.sprite(EXCL, 12, 2)
        if f == 2:
            c.glitch(f)
    elif f in (3, 4):
        clawd(c, dy=-1, la=-4, ra=-4, air=True, eyes="wide")
        c.sprite(EXCL, 12, 3)
        if f == 4:
            c.glitch(f)
    elif f == 5:
        clawd(c, dy=1, sq=1, la=-3, ra=-3, eyes="wide")
        c.glitch(f)
    else:
        clawd(c, dx=f % 2, la=-4, ra=-4, eyes="wide")
        c.sprite(EXCL, 11, 5)
        c.sprite(QMARK, 13, 5)
        for x in (4, 22):
            c.rect(x, 9 + (f % 2), 1, 2, INK)
    c.caption("SIGSEGV?!")


def s_think(c, f):
    seq = [0, 1, 2, 3, 3, 2, 1, 0, 1, 2, 3, 2]
    ex = [-1] * 4 + [1] * 4 + [0] * 4
    clawd(c, ex=ex[f], ey=-1, ra=[-2, -1][f % 2], dy=(f // 3) % 2,
          eyes="closed" if f == 7 else "open")
    c.sprite(SPIN[seq[f]], 11, 4, PAL, BODY)
    for k in range((f // 3) % 4):
        c.dot(17 + k * 2, 8, BODY)
    c.caption("thinking...")


def s_love(c, f):
    sway = [0, 1, 1, 0, 0, -1, -1, 0][f]
    clawd(c, dx=sway, la=[-3, -1][f % 2], ra=[-1, -3][f % 2], eyes="heart", blush=True)
    if f % 2 == 0:
        c.sprite(HEART_B, 10 + sway, 3, PAL, RED)
        c.dot(11 + sway, 4, WHITE)
    else:
        c.sprite(HEART, 11 + sway, 4, PAL, RED)
        c.dot(12 + sway, 5, WHITE)
    for k, x in enumerate((2, 22, 5, 19)):
        p = (f + k * 2) % 8
        if p < 6:
            c.sprite(HEART_S, x, 12 - p * 2, PAL, PINK)
    c.caption("love=true")


def s_hug(c, f):
    P = [dict(eyes="happy"), dict(la=-2, ra=-2, lx=1, rx=1, eyes="happy"),
         dict(la=-3, ra=-3, lx=2, rx=2, eyes="happy"), dict(la=-3, ra=-3, lx=2, rx=2, dy=-1, eyes="happy"),
         dict(hug=True, sq=1, eyes="closed", blush=True), dict(hug=True, sq=1, dx=-1, eyes="closed", blush=True),
         dict(hug=True, sq=1, dx=1, eyes="closed", blush=True), dict(la=-3, ra=-3, lx=2, rx=2, eyes="happy", blush=True),
         dict(la=-1, ra=-1, eyes="happy", blush=True), dict(eyes="happy", blush=True)][f]
    clawd(c, **P)
    if 4 <= f <= 7:
        k = f - 4
        c.sprite(HEART, 11, 5 - k // 2, PAL, PINK)
        c.dot(12, 6 - k // 2, WHITE)
        c.sprite(HEART_S, 4 - k // 2, 9 - k, PAL, PINK)
        c.sprite(HEART_S, 20 + k // 2, 8 - k, PAL, PINK)
    c.caption("hug(you)")


def s_great(c, f):
    prog = [0, 1, 2, 4, 5, 6, 7, 9, 10][f] if f < 9 else 10
    if f < 9:
        clawd(c, ey=-1, la=-1 + (f % 2), ra=-1 - (f % 2) + 1)
    else:
        P = [dict(dy=-2, sq=-1, la=-5, ra=-5, air=True, eyes="happy"),
             dict(dy=-2, la=-5, ra=-5, air=True, eyes="happy"),
             dict(dy=1, sq=1, la=-2, ra=-2, eyes="gt"),
             dict(la=-5, ra=-2, eyes="happy"), dict(la=-2, ra=-5, eyes="happy")][f - 9]
        clawd(c, **P)
    bx, by = 7, 7
    c.rect(bx, by, 12, 1, INK); c.rect(bx, by + 3, 12, 1, INK)
    c.rect(bx, by, 1, 4, INK); c.rect(bx + 11, by, 1, 4, INK)
    c.rect(bx + 1, by + 1, 10, 2, GREY_D)
    c.rect(bx + 1, by + 1, prog, 2, WHITE if f == 9 else GREEN)
    if f >= 9:
        c.gtext("LGTM", 9.5, 2.5, GREEN_D)
        t = f - 8
        rnd = random.Random(7)
        for k in range(12):
            a = k / 12 * math.tau + rnd.random() * 0.4
            sp = 1.6 + rnd.random()
            c.dot(13 + math.cos(a) * sp * t, 8 + math.sin(a) * sp * t * 0.7 + t * t * 0.3, CONF_COL[k % 8])
    else:
        s = f"{prog * 10}%"
        c.text(s, 1 + 13 * CS - text_w(s) // 2, 9, INK, WHITE)
    c.caption("100% pass")


def s_work(c, f):
    bl, bt, bw, bh = clawd(c, la=[-1, 0][f % 2], ra=[0, -1][f % 2], eyes="closed" if f == 7 else "open", ey=0)
    c.rect(bl + 1, bt + 4, 8, 3, GREY)
    c.rect(bl + 1, bt + 4, 8, 1, GREY_D)
    c.dot(bl + 4 + (f % 2), bt + 5, BODY)
    c.rect(bl, bt + 7, 10, 1, GREY_D)
    for k in range(4):
        p = (f + k * 2) % 8
        x = [3, 21, 5, 19][k]
        if p < 6:
            c.gtext("+" if k % 2 == 0 else "-", x + (p % 2) * 0.4, 10 - p, GREEN if k % 2 == 0 else RED)
    c.gtext("tk", 1, 14 + (f % 2) * 0.4, INK)
    c.gtext("tk", 22, 14.4 - (f % 2) * 0.4, INK)
    c.caption("git commit")


def s_hungry(c, f):
    rumble = f % 4 == 1
    bl, bt, bw, bh = clawd(c, dx=1 if rumble else 0, dy=1, la=1, ra=1, eyes="droop")
    c.rect(bl + 3, bt + 5, 1, 1 + (f % 4) // 2, BLUE)
    c.dot(18, 9, LGREY); c.dot(19, 7, LGREY)
    c.rect(18, 1, 7, 5, WHITE)
    c.rect(19, 0, 5, 7, WHITE)
    c.sprite(BOWL, 19, 2 + (f % 2), PAL)
    if rumble or f % 4 == 2:
        c.gtext("grr", 0, 14 - (f % 4) * 0.3, BROWN)
    c.caption("fetch(food)")


def s_bye(c, f):
    if f < 6:
        clawd(c, la=[-5, -3][f % 2], ra=[-3, -5][f % 2], eyes="happy")
        for x in (3, 22):
            c.dot(x, 10 + (f % 2), INK)
    else:
        k = f - 6
        dx = [0, 1, 3, 5, 8, 11][k]
        clawd(c, dx=dx, eyes="happy", ex=1, la=[-2, 0][k % 2], ra=[0, -2][k % 2],
              lift=(1, 0, 1, 0) if k % 2 else (0, 1, 0, 1), dy=-(k % 2))
        if k >= 2:
            puff(c, 5 + dx, 20, True)
    c.caption("logout")


def s_what(c, f):
    tilt = [0, 1, 1, 1, 1, 1, 1, 1, 1, 0][f]
    clawd(c, eyes="dot", ex=[0, 0, -1, -1, 1, 1, 0, 0, 0, 0][f], eyl=-tilt,
          ra=-4, rx=f % 2, la=1)
    for k, (x, y, start) in enumerate(((4, 5, 2), (11, 3, 4), (18, 5, 6))):
        if f >= start and not (f >= 8 and (f + k) % 2):
            c.sprite(QMARK, x, y - (1 if f == start else 0))
    c.caption("undefined?")


def s_nap(c, f):
    pad = [(0, 1, 0, 1), (0, 0, 0, 0), (1, 0, 1, 0), (0, 0, 0, 0)][f % 4]
    upside_down(c, eyes="closed", air=True, lift=pad, la=1, ra=1, blush=True)
    for k in range(3):
        p = (f + k * 3) % 8
        if p < 6:
            c.gtext("Z" if k != 1 else "z", 19 + p * 0.4, 9 - p, PURPLE)
    c.caption("sudo nap")


def s_hi(c, f):
    dys = [9, 6, 3, 1, -1, 1, 0, 0, 0, 0, 0, 0]
    up = f in (3, 4)
    clawd(c, dy=dys[f], air=f == 4, sq=1 if f == 5 else 0, la=-2 if up else 0,
          ra=-2 if up else ([-5, -3][f % 2] if f >= 6 else 0),
          eyes="happy" if f >= 5 else "open")
    if f >= 6:
        c.bubble(18, 4 - (1 if f == 6 else 0) * 0.3, "hi!")
    c.caption("print('hi')")


def s_yes(c, f):
    nod = [0, 1, 1, 0, 0, 1, 1, 0, 0, 0][f]
    clawd(c, dy=nod, ey=nod, la=nod, ra=nod, eyes="happy" if f >= 8 else "open")
    if f >= 2:
        c.sprite(CHECK, 10, 4 - (1 if f in (2, 6) else 0))
    c.caption("return true")


def s_no(c, f):
    sh = [0, -1, 1, -1, 1, -1, 1, 0, 0, 0][f]
    clawd(c, dx=sh, ex=sh, la=1, ra=1, eyes="closed" if 1 <= f <= 6 else "open")
    if f >= 1:
        c.sprite(XMARK, 10 + sh, 5)
    c.caption("return false")


def s_sorry(c, f):
    P = [dict(), dict(dy=1, sq=1, la=1, ra=1, eyes="sad"), dict(dy=2, sq=2, la=2, ra=2, ey=1, eyes="closed"),
         dict(dy=2, sq=2, la=2, ra=2, ey=1, eyes="closed"), dict(dy=2, sq=2, la=2, ra=2, ey=1, eyes="closed"),
         dict(dy=2, sq=2, la=2, ra=2, ey=1, eyes="closed"), dict(dy=1, sq=1, la=1, ra=1, eyes="sad"),
         dict(eyes="sad"), dict(eyes="sad"), dict(eyes="sad")][f]
    bl, bt, bw, bh = clawd(c, **P)
    if 2 <= f <= 8:
        c.sprite(DROP, bl + bw, bt - 2 + (f - 2) // 2)
        c.sprite(DROP, bl - 2, bt - 1 + (f - 1) // 3)
    c.caption("git revert")


def s_please(c, f):
    dy = [0, -1, 0, -1, 0, -1, 0, -1][f]
    clawd(c, dy=dy, ey=-1, la=[-1, -2][f % 2], ra=[-2, -1][f % 2], eyes="puppy",
          dx=[0, 0, -1, -1, 0, 0, 1, 1][f] if False else 0)
    if f >= 2:
        c.bubble(18, 4, "pls")
    c.caption("please()")


def s_clap(c, f):
    closed = f % 2 == 1
    bl, bt, bw, bh = clawd(c, arms=False, dy=0 if closed else -1, eyes="happy")
    if closed:
        for k in range(3):
            c.dot(bl - 1 + k, bt - k, BODY); c.dot(bl + k, bt - k, BODY)
            c.dot(bl + bw - k, bt - k, BODY); c.dot(bl + bw - 1 - k, bt - k, BODY)
        c.rect(bl + 3, bt - 4, 2, 2, BODY)
        c.rect(bl + 5, bt - 4, 2, 2, BODY)
        for (x, y) in ((bl + 4, bt - 6), (bl + 5, bt - 6), (bl + 1, bt - 5), (bl + 8, bt - 5)):
            c.dot(x, y, YEL)
    else:
        c.rect(bl - 2, bt - 1, 2, 2, BODY)
        c.rect(bl + bw, bt - 1, 2, 2, BODY)
        c.dot(bl - 1, bt + 1, BODY); c.dot(bl + bw, bt + 1, BODY)
    c.caption("clap(clap)")


def s_party(c, f):
    sway = [-1, 0, 1, 0][f % 4]
    rnd = random.Random(3)
    for k in range(14):  # 彩纸画在 Clawd 后面
        x0, y0 = rnd.randint(0, 25), rnd.randint(0, 21)
        c.dot(x0 + round(math.sin(f * 0.8 + k)), (y0 + f * 2) % 20, CONF_COL[k % 8])
    bl, bt, bw, bh = clawd(c, dx=sway, la=[-4, -1][f % 2], ra=[-1, -4][f % 2], dy=-(f % 2),
                           eyes="happy", lift=(1, 0, 0, 1) if f % 2 else (0, 1, 1, 0))
    c.sprite(HAT, bl + 3, bt - 4)
    c.caption("party()")


def s_popcorn(c, f):
    eat = f % 4 in (1, 2)
    bl, bt, bw, bh = clawd(c, la=1, ra=-3 if eat else 1, ey=-1, dy=f % 2 if f >= 8 else 0)
    c.sprite(POPCORN, bl + 3, bt + 4)
    if eat:
        c.dot(bl + bw + 1, bt - 1, CREAM)
    p = f % 5
    if p < 3:
        c.dot(bl + 4 + p, bt + 2 - p, CREAM)
    c.caption("watch drama")


def s_shrug(c, f):
    ph = f % 4
    up = ph in (1, 2)
    clawd(c, la=-3 if up else 1, ra=-3 if up else 1, lx=1 if up else 0, rx=1 if up else 0,
          dy=-1 if up else 0, eyes="closed" if up else "open",
          ex=[0, -1, 1, 0][ph] if f < 4 else [0, 1, -1, 0][ph])
    if up:
        c.gtext("?", 12.4, 6, (0x3F, 0x80, 0xD8))
    c.caption("// idk")


def s_facepalm(c, f):
    if f < 2:
        clawd(c)
    elif f == 2:
        clawd(c, ra=-3, eyes="closed")
    else:
        bl, bt, bw, bh = clawd(c, dy=1, sq=1, la=1, arms=False, eyes="closed")
        c.rect(bl - 2, bt + 4, 2, 2, BODY)
        c.rect(bl + bw - 5, bt + 1, 4, 3, BODY_D)
        c.rect(bl + bw - 1, bt + 3, 2, 2, BODY_D)
        for k in range(min(4, f - 2)):
            c.rect(bl + 1 + k * 3, bt - 3 + (k % 2), 1, 2, GLOOM)
        if f >= 6:
            puff(c, bl - 3 - (f - 6) // 2, bt + 1 - (f - 6) // 2, True)
    c.caption("facepalm()")


def s_peek(c, f):
    dys = [6, 6, 4, 1, 1, 1, 1, 1, 4, 6]
    exs = [0, 0, 0, -1, -1, 1, 1, 0, 0, 0]
    clawd(c, dy=dys[f], ex=exs[f], legs=False, arms=False, eyes="wide" if f == 7 else "open")
    bx, by = 5, 17
    c.rect(bx, by, 16, 5, (0xC8, 0x96, 0x5A))
    c.rect(bx, by, 16, 1, (0x9A, 0x6E, 0x3E))
    c.rect(bx + 7, by, 2, 3, (0xE8, 0xD8, 0xB0))
    c.dot(bx - 1, by - 1, (0xB0, 0x80, 0x48)); c.dot(bx - 2, by - 2, (0xB0, 0x80, 0x48))
    c.dot(bx + 16, by - 1, (0xB0, 0x80, 0x48)); c.dot(bx + 17, by - 2, (0xB0, 0x80, 0x48))
    if f == 7:
        c.sprite(EXCL, 12, 9)
    c.caption("peek()")


def table(c, x, y, mode):
    tc, td = BROWN, (0x5E, 0x3C, 0x26)
    if mode == 0:
        c.rect(x, y, 9, 1, tc); c.rect(x, y + 1, 1, 3, td); c.rect(x + 8, y + 1, 1, 3, td)
    elif mode == 1:
        c.rect(x, y, 1, 9, tc); c.rect(x + 1, y, 3, 1, td); c.rect(x + 1, y + 8, 3, 1, td)
    else:
        c.rect(x, y + 3, 9, 1, tc); c.rect(x, y, 1, 3, td); c.rect(x + 8, y, 1, 3, td)


def s_table(c, f):
    angry = 3 <= f <= 8
    P = [dict(), dict(ex=-1), dict(dy=1, la=1, ra=1, ey=1), dict(dy=-1, sq=-1, la=-3, ra=-3, eyes="angry"),
         dict(la=-5, ra=-5, eyes="angry"), dict(la=-5, ra=-5, eyes="angry"), dict(la=-5, ra=-5, eyes="angry"),
         dict(la=-4, ra=-4, eyes="angry"), dict(la=-3, ra=-3, dx=1, eyes="angry"), dict(la=-1, ra=-1, eyes="closed"),
         dict(eyes="closed"), dict()][f]
    bl, bt, bw, bh = clawd(c, col=ANGRY if angry and f % 2 else BODY, **P)
    T = {0: (8, 18, 0), 1: (8, 18, 0), 2: (8, 18, 0), 3: (8, 14, 0), 4: (17, 4, 1), 5: (19, 0, 2), 6: (24, -3, 1)}
    if f in T:
        table(c, *T[f])
        if f in (4, 5):
            for k in range(3):
                c.rect(T[f][0] - 3 - k, T[f][1] + 2 + k * 2, 2, 1, LGREY)
    if 7 <= f <= 9:
        for k, x in enumerate((bl - 2, bl + bw)):
            p = (f + k) % 3
            puff(c, x + (-p // 2 if k == 0 else p // 2), bt - 2 - p, True)
    c.caption("DROP TABLE")


def s_rocket(c, f):
    bob = [-3, -3, -4, -3][f % 4]
    bl, bt, bw, bh = clawd(c, dy=bob, air=True, lift=(1, 1, 1, 1), la=1, ra=1, ey=-1)
    for i, rel in enumerate((0, 2, bw - 3, bw - 1)):
        y0 = bt + bh + 1
        c.dot(bl + rel, y0, YEL2)
        c.dot(bl + rel, y0 + 1, YEL)
        if (f + i) % 2:
            c.dot(bl + rel, y0 + 2, RED)
    for k, x in enumerate((2, 5, 21, 24, 1, 23)):
        y = (k * 5 + f * 3) % 20
        c.rect(x, y, 1, 2 + (k % 2), LGREY)
    for k in range(3):
        a = (f + k * 3) % 8
        c.dot(10 + k * 3 - a // 3 + k * (a % 2), 20 + a // 4, LGREY)
    c.caption("git push")


def s_coffee(c, f):
    sip = f in (4, 5, 6)
    bl, bt, bw, bh = clawd(c, dy=1 if sip else 0, la=1, ra=1, eyes="closed" if sip else "open", ey=-1 if sip else 0)
    mx, my = bl + 3, bt + 4 - (1 if sip else 0)
    if not sip:
        for col in (0, 1):
            for k in range(3):
                if (k + f + col) % 3 != 2:
                    c.dot(mx + col * 2 + round(math.sin((k + f) * 1.3 + col)), my - 1 - k, LGREY)
    c.sprite(MUG, mx, my)
    c.caption("brew coffee")


def s_bug(c, f):
    if f < 6:
        clawd(c, dx=3, ex=-1, ey=1)
        c.sprite(BUG_A if f % 2 else BUG_B, f, 20)
    elif f == 6:
        clawd(c, dx=3, dy=-3, sq=-1, la=-4, ra=-4, air=True, eyes="angry")
        c.sprite(BUG_A, 6, 20)
    elif f == 7:
        clawd(c, dx=-2, dy=1, sq=1, la=-1, ra=-1, eyes="gt")
        c.rect(5, 21, 4, 1, GREEN)
        for (x, y) in ((4, 19), (3, 21), (9, 19), (16, 21)):
            c.dot(x, y, YEL)
    else:
        clawd(c, dx=-2 if f == 8 else 4, eyes="happy" if f >= 9 else "open", ex=-1)
        c.rect(5, 21, 4, 1, GREEN)
        if f >= 9:
            c.sprite(CHECK, 4, 13 - (1 if f == 9 else 0))
    c.caption("fix(bug)")


def s_fine(c, f):
    bl, bt, bw, bh = clawd(c, dy=1, la=1, ra=1, eyes="open")
    c.sprite(MUG, bl + 3, bt + 4)
    for k, (x, y) in enumerate(((0, 18), (23, 17), (2, 11), (21, 9), (24, 4))):
        c.sprite(FLAME_A if (f + k) % 2 else FLAME_B, x, y - (f + k) % 2)
    for k in range(3):
        a = (f + k * 3) % 9
        c.dot(5 + k * 8 + (a % 2), 9 - a, GREY)
    c.caption("prod == fine")


def even(n, ms):
    return [ms] * n


# (文件名, 函数, 每帧毫秒, 静图用第几帧)
STICKERS = [
    ("01_wake_up", s_morning, [400, 400, 160, 260, 160, 180, 180, 180, 180, 400], 6),
    ("02_sleep", s_night, even(8, 240), 2),
    ("03_return_ok", s_got, [300, 120, 90, 110, 90, 110, 160, 200, 500], 6),
    ("04_thanks", s_thanks, [300, 120, 120, 500, 120, 110, 160, 200, 200, 300], 7),
    ("05_haha", s_haha, even(8, 90), 1),
    ("06_go", s_fight, even(12, 100), 5),
    ("07_ping", s_there, [80, 80, 80, 80, 120, 300, 130, 110, 130, 150, 250, 700], 11),
    ("08_lunch", s_eat, [140] * 5 + [140, 260] + [170] * 5, 7),
    ("09_boba", s_tea, even(10, 170), 5),
    ("10_stash", s_fish, [200, 200, 200, 200, 160, 300, 80, 80, 250, 250, 250, 400], 1),
    ("11_exit", s_off, even(8, 80), 0),
    ("12_oom", s_oom, [200] * 8 + [160, 160, 160, 800], 9),
    ("13_rage", s_angry, even(8, 90), 1),
    ("14_tears", s_cry, even(8, 120), 5),
    ("15_segv", s_shock, [400, 80, 70, 80, 70, 90, 140, 140, 140, 400], 2),
    ("16_thinking", s_think, even(12, 110), 4),
    ("17_love", s_love, even(8, 150), 0),
    ("18_hug", s_hug, [250, 120, 120, 250, 300, 160, 160, 200, 150, 300], 5),
    ("19_pass", s_great, [110] * 9 + [140, 140, 140, 180, 700], 11),
    ("20_commit", s_work, even(8, 100), 2),
    ("21_food", s_hungry, even(8, 200), 1),
    ("22_logout", s_bye, [180] * 6 + [140] * 6, 0),
    ("23_undefined", s_what, [200, 120, 160, 160, 160, 160, 200, 200, 300, 300], 7),
    ("24_nap", s_nap, even(8, 300), 1),
    ("25_hi", s_hi, [70, 70, 70, 70, 90, 110, 200, 200, 200, 200, 200, 400], 7),
    ("26_yes", s_yes, even(10, 130), 3),
    ("27_no", s_no, even(10, 100), 8),
    ("28_sorry", s_sorry, [200, 120, 120, 300, 300, 300, 120, 200, 200, 300], 4),
    ("29_please", s_please, even(8, 150), 3),
    ("30_clap", s_clap, even(8, 90), 1),
    ("31_party", s_party, even(12, 110), 2),
    ("32_popcorn", s_popcorn, even(10, 160), 1),
    ("33_shrug", s_shrug, even(8, 170), 1),
    ("34_facepalm", s_facepalm, [300, 200, 120, 200, 200, 200, 250, 250, 250, 500], 7),
    ("35_peek", s_peek, [300, 150, 90, 90, 250, 250, 250, 200, 90, 300], 4),
    ("36_drop_table", s_table, [300, 200, 150, 90, 80, 80, 80, 150, 150, 150, 200, 400], 4),
    ("37_push", s_rocket, even(8, 80), 2),
    ("38_coffee", s_coffee, even(10, 180), 1),
    ("39_bug", s_bug, [150, 150, 150, 150, 150, 150, 120, 200, 150, 250, 250, 500], 7),
    ("40_fine", s_fine, even(8, 130), 1),
]


def render(fn, f, t):
    c = Canvas(t)
    fn(c, f)
    return c.compose()


def diecut(im, shadow=False):
    """Telegram 式模切：1 像素白边（8 邻域膨胀），可选 1 像素半透明落影"""
    from PIL import ImageFilter
    a = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    grown = a.filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0x10, 0x14, 0x1A, 70))
        out.paste(sh, (0, 1), grown)
    out.paste(Image.new("RGBA", im.size, WHITE + (255,)), (0, 0), grown)
    out.alpha_composite(im)
    return out


def save_gif(frames, durs, path, scale=3):
    cols = {}
    for im in frames:
        for _, px in im.getcolors(1 << 16):
            if px[3] >= 128:
                cols[px[:3]] = 1
    cols = list(cols)
    assert len(cols) <= 255, (path, len(cols))
    pal = [0, 0, 0] + [v for c in cols for v in c]
    pal += [0] * (768 - len(pal))
    lut = {c: i + 1 for i, c in enumerate(cols)}
    outs = []
    for im in frames:
        p = Image.new("P", im.size, 0)
        p.putpalette(pal)
        p.putdata([lut[px[:3]] if px[3] >= 128 else 0 for px in im.get_flattened_data()])
        outs.append(p.resize((N * scale, N * scale), Image.NEAREST))
    outs[0].save(path, save_all=True, append_images=outs[1:], duration=durs, loop=0,
                 transparency=0, disposal=2, optimize=False)


def tg512(im):
    """80 网格 x6 = 480，四周各留 16 透明 → 512x512"""
    big = im.resize((N * 6, N * 6), Image.NEAREST)
    out = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    out.paste(big, (16, 16))
    return out


FFMPEG = os.environ.get("FFMPEG", "ffmpeg")  # 可用环境变量 FFMPEG 指定路径


def save_webm(frames, durs, path):
    """Telegram 视频贴纸：VP9 + alpha，512x512，30fps，≤3 秒，≤256 KB"""
    import shutil
    import subprocess
    import tempfile
    seq = []
    for im, d in zip(frames, durs):
        seq += [im] * max(1, round(d * 30 / 1000))
    assert len(seq) <= 90, (path, len(seq))
    tmp = tempfile.mkdtemp(prefix="tgs_")
    try:
        for i, im in enumerate(seq):
            tg512(im).save(os.path.join(tmp, "%03d.png" % i))
        for crf in (30, 36, 42, 48):
            subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", "30", "-i", os.path.join(tmp, "%03d.png"),
                            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", str(crf),
                            "-an", "-row-mt", "1", path], check=True)
            if os.path.getsize(path) <= 250 * 1024:
                break
        assert os.path.getsize(path) <= 256 * 1024, path
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(only=None):
    for sub in ("gif", "png", "telegram/webm", "telegram/png"):
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    keys, strips = [], []
    for name, fn, durs, key in STICKERS:
        assert sum(durs) <= 3000, (name, sum(durs))
        raw, t = [], 0
        for f, d in enumerate(durs):
            raw.append(render(fn, f, t))
            t += d
        cut = [diecut(im) for im in raw]
        keys.append(cut[key])
        strips.append(cut)
        if only and not any(name.startswith(o) for o in only):
            continue
        save_gif(cut, durs, os.path.join(OUT, "gif", name + ".gif"))
        cut[key].resize((N * 6, N * 6), Image.NEAREST).save(os.path.join(OUT, "png", name + ".png"))
        shad = [diecut(im, shadow=True) for im in raw]
        tg512(shad[key]).save(os.path.join(OUT, "telegram", "png", name + ".png"))
        save_webm(shad, durs, os.path.join(OUT, "telegram", "webm", name + ".webm"))
    # 总览 8x5，放在 Telegram 浅色聊天底上
    cols, s = 8, N * 3
    cell = s + 12
    rows = (len(keys) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell + 12, rows * cell + 12), (0xC9, 0xD8, 0xE6, 255))
    for i, im in enumerate(keys):
        x, y = 12 + (i % cols) * cell, 12 + (i // cols) * cell
        sheet.alpha_composite(im.resize((s, s), Image.NEAREST), (x, y))
    sheet.convert("RGB").save(os.path.join(HERE, "sheet.png"))
    # 深色底版本，检查白边
    dark = Image.new("RGBA", sheet.size, (0x17, 0x21, 0x2B, 255))
    for i, im in enumerate(keys):
        x, y = 12 + (i % cols) * cell, 12 + (i // cols) * cell
        dark.alpha_composite(im.resize((s, s), Image.NEAREST), (x, y))
    dark.convert("RGB").save(os.path.join(HERE, "sheet_dark.png"))
    mx = max(len(st) for st in strips)
    sz = N * 2 + 4
    fr = Image.new("RGBA", (mx * sz, 16 * sz), (0xC9, 0xD8, 0xE6, 255))
    for r, st in enumerate(strips[24:]):
        for j, im in enumerate(st):
            fr.alpha_composite(im.resize((N * 2, N * 2), Image.NEAREST), (j * sz, r * sz))
    fr.convert("RGB").save(os.path.join(HERE, "frames.png"))
    print("done", len(keys))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
