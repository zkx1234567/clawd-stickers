# Clawd 日常表情包生成器（像素版）
# 用法: python make_stickers.py  -> out/gif (240 动图), out/png (480 静图), sheet.png, frames.png
#
# 一切都画在 80x80 的逻辑像素网格上，再按整数倍最近邻放大（GIF x3，PNG x6），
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
    " ": ["..", "..", "..", "..", "..", "..", "..", "..", ".."],
}
for _k, _g in FONT.items():
    assert len(_g) == 9 and len(set(map(len, _g))) == 1, _k


def text_w(s):
    return sum(len(FONT[ch][0]) + 1 for ch in s) - 1


# ───────── 像素精灵 ─────────
def outlined(rows, ch="k"):
    """给图案自动加 1 像素描边"""
    h, w = len(rows), len(rows[0])
    g = [["."] * (w + 2) for _ in range(h + 2)]
    for y in range(h):
        for x in range(w):
            if rows[y][x] != ".":
                g[y + 1][x + 1] = rows[y][x]
    out = [r[:] for r in g]
    for y in range(h + 2):
        for x in range(w + 2):
            if g[y][x] == ".":
                for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + ax, y + ay
                    if 0 <= xx < w + 2 and 0 <= yy < h + 2 and g[yy][xx] != ".":
                        out[y][x] = ch
                        break
    return ["".join(r) for r in out]


def flipx(rows):
    return [r[::-1] for r in rows]


SUN = ["......y......", ".y....y....y.", "..y.......y..", "....ooooo....", "...oOOoooo...", "...oOooooo...",
       "yy.ooooooo.yy", "...ooooooo...", "...ooooooo...", "....ooooo....", "..y.......y..", ".y....y....y.", "......y......"]
MOON = ["..MMM..", ".MMM...", "MMM....", "MMM....", "MMM....", "MMMM...", ".MMMMM.", "..MMM.."]
TWINKLE = [".s.", "sws", ".s."]
ZZ = ["ZZZZZ", "ZZZZZ", "...ZZ", "..ZZ.", ".ZZ..", "ZZZZZ", "ZZZZZ"]
ZZ_S = ["ZZZZ", "..Z.", ".Z..", "ZZZZ"]
CHECK = outlined(["........G", ".......GG", "G.....GG.", "GG...GG..", ".GG.GG...", "..GGG....", "...G....."], "d")
HEART = outlined([".RR.RR.", "RWRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."])
HEART_B = outlined([".RRR.RRR.", "RWWRRRRRR", "RWRRRRRRR", "RRRRRRRRR", ".RRRRRRR.", "..RRRRR..", "...RRR...", "....R...."])
HEART_S = [".P.P.", "PPPPP", ".PPP.", "..P.."]
SPARK = ["..Y..", "..Y..", "YYWYY", "..Y..", "..Y.."]
SPARK_S = [".Y.", "YWY", ".Y."]
DROP = [".B.", "BBB", "BWB", ".B."]
STEAM = outlined([".ww.", "wwww", "wwww", ".ww."], "g")
VEIN = [".R.R.", "RR.RR", ".....", "RR.RR", ".R.R."]
NOTE = ["..NNN", "..N.N", "..N..", "..N..", "NNN..", "NNN.."]
QMARK = [".QQQQ.", "QQ..QQ", "....QQ", "...QQ.", "..QQ..", "..QQ..", "......", "..QQ..", "..QQ.."]
EXCL = outlined(["RR", "RR", "RR", "RR", "RR", "..", "RR"])
FISH_A = outlined(["....BBBB....", "..BBBBBBB..T", ".BeBBBBBBBTT", "BBBBBBBBBBTT", ".BLLLLLBB.TT", "..LLLLLB...T"])
FISH_B = outlined(["....BBBB..T.", "..BBBBBBB.TT", ".BeBBBBBBBT.", "BBBBBBBBBBT.", ".BLLLLLBB.TT", "..LLLLLB..T."])
BOWL = outlined(["..wwwwwwww..", ".wwwwwwwwww.", "bbbbbbbbbbbb", "bLLLbbbbbbbb", ".bbbbbbbbbb.", "..bbbbbbbb..", "....bbbb...."])
CUP = outlined(["ccccccc", "ttttttt", "ttttttt", "tpttpt.", "tpttptt", ".tptpt.", ".ttttt."])
BATT = ["kkkkkkkkkkkk.", "k..........kk", "k..........kk", "k..........kk", "k..........kk", "kkkkkkkkkkkk."]
CLOUD = outlined(["...wwww.....", ".wwwwwwwww..", "wwwwwwwwwwww", "wwwwwwwwwwww", ".wwwwwwwwww.", "...wwwwww..."])
PUFF = [".g.", "ggg", ".g."]

# Claude Code 思考转圈符 · ✢ ✳ ✶ ✻ ✽
SPIN = [
    [".......", ".......", "...#...", "..###..", "...#...", ".......", "......."],
    ["...#...", "...#...", ".......", "##.#.##", ".......", "...#...", "...#..."],
    ["#..#..#", ".#.#.#.", "..###..", "###.###", "..###..", ".#.#.#.", "#..#..#"],
    ["...#...", "#..#..#", ".#####.", "..###..", ".#####.", "#..#..#", "...#..."],
    ["#..#..#", ".#.#.#.", "..#.#..", "###.###", "..#.#..", ".#.#.#.", "#..#..#"],
    [".#.#.#.", "#.###.#", ".#####.", "###.###", ".#####.", "#.###.#", ".#.#.#."],
]

PAL = {"k": INK, "d": GREEN_D, "y": YEL2, "o": YEL, "O": WHITE, "M": (0xF2, 0xD2, 0x7A),
       "s": YEL2, "Z": PURPLE, "G": GREEN, "R": RED, "W": WHITE, "P": PINK, "Y": YEL, "B": BLUE,
       "w": WHITE, "g": GREY, "N": C_FN, "Q": (0x3F, 0x80, 0xD8), "T": (0x3F, 0x80, 0xC0), "e": INK,
       "L": BLUE_L, "b": (0x4E, 0x7C, 0xC2), "c": CREAM, "t": TEA, "p": PEARL, "#": BODY}
FISH_PAL = dict(PAL, B=(0x6F, 0xA8, 0xDC), L=(0xD8, 0xEC, 0xFF))
BOWL_PAL = dict(PAL, L=(0x8F, 0xB4, 0xE8))


class Canvas:
    def __init__(self, t=0):
        self.img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        self.px = self.img.load()
        self.t = t  # 本帧起始毫秒，用于光标闪烁

    def dot(self, x, y, c):
        if 0 <= x < N and 0 <= y < N:
            self.px[x, y] = c + (255,)

    def rect(self, x, y, w, h, c):
        x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
        for yy in range(max(0, y), min(N, y + h)):
            for xx in range(max(0, x), min(N, x + w)):
                self.px[xx, yy] = c + (255,)

    def sprite(self, rows, x, y, pal=PAL, override=None):
        x, y = int(round(x)), int(round(y))
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    col = override if (override and ch != "k") else pal[ch]
                    self.dot(x + i, y + j, col)

    def text(self, s, x, y, col, outline=None):
        x, y = int(round(x)), int(round(y))
        if outline:
            cx = x
            for ch in s:
                g = FONT[ch]
                for j, row in enumerate(g):
                    for i, v in enumerate(row):
                        if v == "#":
                            for ax in (-1, 0, 1):
                                for ay in (-1, 0, 1):
                                    self.dot(cx + i + ax, y + j + ay, outline)
                cx += len(g[0]) + 1
        cx = x
        for ch in s:
            g = FONT[ch]
            for j, row in enumerate(g):
                for i, v in enumerate(row):
                    if v == "#":
                        self.dot(cx + i, y + j, col)
            cx += len(g[0]) + 1
        return cx

    def ctext(self, s, cx, y, col, outline=WHITE):
        return self.text(s, cx - text_w(s) // 2, y, col, outline)

    def caption(self, code):
        """Claude Code 输入框：深色底 + 橙色边 + 橙色 > + 语法高亮 + 闪烁光标"""
        w = text_w("> " + code) + 4  # 末尾留光标
        assert w <= 70, (code, w)
        bw = w + 8
        x0 = (N - bw) // 2
        self.rect(x0 + 1, 66, bw - 2, 13, TERM)
        self.rect(x0 + 1, 66, bw - 2, 1, BODY)
        self.rect(x0 + 1, 78, bw - 2, 1, BODY)
        self.rect(x0, 67, 1, 11, BODY)
        self.rect(x0 + bw - 1, 67, 1, 11, BODY)
        x = self.text(">", x0 + 3, 68, BODY) + 2
        for tok, col in tokens(code):
            x = self.text(tok, x, 68, col)
        if (self.t // 400) % 2 == 0:
            self.rect(x, 70, 3, 5, CREAM)

    def glitch(self, seed):
        rnd = random.Random(seed)
        src = self.img.copy()
        for _ in range(5):
            y0 = rnd.randint(28, 60)
            h = rnd.randint(2, 5)
            sh = rnd.choice((-4, -3, -2, 2, 3, 4))
            band = src.crop((0, y0, N, y0 + h))
            self.img.paste((0, 0, 0, 0), (0, y0, N, y0 + h))
            self.img.paste(band, (sh, y0))
            tint = rnd.choice((CYAN, MAGENTA))
            px = self.img.load()
            for yy in range(y0, min(N, y0 + h)):
                for xx in range(N):
                    if px[xx, yy][:3] == BODY and rnd.random() < 0.5:
                        px[xx, yy] = tint + (255,)
        self.px = self.img.load()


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


# ───────── Clawd ─────────
GROUND = 64


def clawd(c, dx=0, dy=0, sq=0, la=0, ra=0, lx=0, rx=0, eyes="open", ex=0, ey=0, eyl=0, eyr=0,
          lift=(0, 0, 0, 0), air=False, col=BODY, blush=False, hug=False, legs=True, arms=True):
    bw, bh = 30 + sq, 24 - sq
    bl = 25 - sq // 2 + dx
    bb = 58 + dy
    bt = bb - bh
    if legs:
        for i, rel in enumerate((0, 6, bw - 9, bw - 3)):
            bot = bb + 6 - lift[i] if air else GROUND - lift[i]
            if bot > bb:
                c.rect(bl + rel, bb, 3, bot - bb, col)
    ay = bb - 12
    if arms and not hug:
        c.rect(bl - 6 - lx, ay + la, 6 + lx, 6, col)
        c.rect(bl + bw, ay + ra, 6 + rx, 6, col)
    c.rect(bl, bt, bw, bh, col)
    if hug:
        c.rect(bl - 2, ay + la, 8, 6, BODY_D)
        c.rect(bl + bw - 6, ay + ra, 8, 6, BODY_D)
    e0 = 6 if bh >= 20 else max(2, bh * 6 // 24)
    for side, x in ((0, bl + 6 + ex), (1, bl + bw - 9 + ex)):
        y = bt + e0 + ey + (eyl if side == 0 else eyr)
        c.rect(x, y, 3, 6, INK)  # 官方眼睛：两条竖条（eyes/blush 参数不再使用）
    return bl, bt, bw, bh


def draw_eye(c, kind, side, x, y):
    R = c.rect
    if kind == "open":
        R(x, y, 3, 6, INK)
    elif kind == "blink":
        R(x - 1, y + 3, 5, 2, INK)
    elif kind == "happy":
        c.sprite([".kkk.", "kk.kk", "k...k"], x - 1, y + 1)
    elif kind == "sleep":
        R(x - 1, y + 4, 5, 1, INK)
    elif kind == "wide":
        R(x, y - 2, 3, 9, INK)
        R(x, y - 1, 1, 2, WHITE)
    elif kind == "angry":
        p = ["k..", "kk.", "kkk", "kkk", "kkk", "kkk"]
        c.sprite(p if side == 0 else flipx(p), x, y)
    elif kind == "gt":
        p = ["kk..", ".kk.", "..kk", ".kk.", "kk.."]
        c.sprite(p if side == 0 else flipx(p), x - (0 if side == 0 else 1), y + 1)
    elif kind == "heart":
        c.sprite([".R.R.", "RRRRR", "RRRRR", ".RRR.", "..R.."], x - 1, y)
    elif kind == "dot":
        R(x, y + 2, 3, 3, INK)
    elif kind == "droop":
        R(x - 1, y + 2, 5, 1, INK)
        R(x, y + 3, 3, 3, INK)
    elif kind == "x":
        c.sprite(["k...k", ".k.k.", "..k..", ".k.k.", "k...k"], x - 1, y + 1)
    elif kind == "star":
        c.sprite(outlined(["..Y..", ".YYY.", "YYYYY", ".YWY.", "Y...Y"]), x - 2, y - 1)
    elif kind == "squeeze":
        p = ["kkk.", "...k", "kkk."]
        c.sprite(p if side == 0 else flipx(p), x - (0 if side == 0 else 1), y + 2)


def upside_down(c, **kw):
    layer = Canvas(c.t)
    clawd(layer, **kw)
    flipped = layer.img.transpose(Image.FLIP_TOP_BOTTOM)
    # 翻转后身体底边在 79-34=45，移到地面 64
    c.img.alpha_composite(flipped, (0, 19))
    c.px = c.img.load()


# ───────── 24 张表情 ─────────
def s_morning(c, f):
    c.sprite(SUN, 2, [28, 25, 21, 16, 12, 9, 7, 6, 6, 6][f], dict(PAL, y=YEL2 if f % 2 else YEL))
    if f < 2:
        clawd(c, dy=3, sq=2, la=2, ra=2, eyes="sleep")
        c.sprite(ZZ_S, 58 + f, 26 - 2 * f, PAL)
    elif f == 2:
        clawd(c, eyes="wide", la=-4, ra=-4)
        c.sprite(EXCL, 38, 18)
    elif f == 3:
        clawd(c, dy=-1, sq=-3, la=-14, ra=-14, eyes="squeeze")
    elif f == 4:
        clawd(c, dy=1, sq=1, la=1, ra=1, eyes="happy", blush=True)
    else:
        clawd(c, ra=[-13, -7, -13, -7, -13][f - 5], eyes="happy", blush=True)
        for k, (x, y) in enumerate(((66, 28), (70, 40))):
            if (f + k) % 2:
                pass
    c.caption("wake_up()")


def s_night(c, f):
    c.sprite(MOON, 60, 4, PAL)
    for k, (x, y) in enumerate(((50, 8), (72, 18), (44, 18))):
        if (f + k) % 3:
            c.sprite(TWINKLE if (f + k) % 3 == 1 else ["s"], x, y, PAL)
    breath = [0, 1, 2, 2, 1, 0, 0, 0][f]
    clawd(c, dy=3, sq=breath, la=2, ra=2, eyes="sleep", blush=True)
    for k in range(3):
        p = (f + k * 3) % 8
        if p < 6:
            c.sprite(ZZ if k != 1 else ZZ_S, 52 + p, 30 - p * 3, PAL)
    c.caption("sleep(8h)")


def s_got(c, f):
    P = [
        dict(eyes="open"),
        dict(dy=3, sq=3, la=2, ra=2, eyes="blink"),
        dict(dy=-6, sq=-2, la=-6, ra=-6, air=True, lift=(0, 1, 1, 0), eyes="happy"),
        dict(dy=-10, la=-2, ra=-14, air=True, lift=(2, 2, 2, 2), eyes="happy"),
        dict(dy=-8, la=-2, ra=-14, air=True, lift=(1, 1, 1, 1), eyes="happy"),
        dict(dy=3, sq=3, la=3, ra=-10, eyes="squeeze"),
        dict(ra=-13, eyes="happy", blush=True),
        dict(ra=-13, eyes="happy", blush=True),
        dict(ra=-13, eyes="happy", blush=True),
    ][f]
    clawd(c, **P)
    if f >= 5:
        c.sprite(CHECK, 35, 15 + (2 if f == 5 else 0))
        if f in (5, 6):
            for (x, y) in ((30, 14), (47, 12), (28, 22), (49, 23)):
                c.rect(x, y, 2, 2, YEL)
        if f >= 7:
            pass
    c.caption("return 'ok'")


def s_thanks(c, f):
    P = [
        dict(eyes="happy", blush=True),
        dict(dy=1, sq=1, la=2, ra=2, eyes="blink", blush=True),
        dict(dy=3, sq=3, la=4, ra=4, ey=2, eyes="sleep", blush=True),
        dict(dy=3, sq=3, la=4, ra=4, ey=2, eyes="sleep", blush=True),
        dict(dy=1, sq=1, la=1, ra=1, eyes="blink", blush=True),
        dict(dy=-3, la=-6, ra=-6, air=True, eyes="happy", blush=True),
        dict(la=-3, ra=-3, eyes="happy", blush=True),
        dict(eyes="happy", blush=True),
        dict(eyes="happy", blush=True),
        dict(eyes="happy", blush=True),
    ][f]
    clawd(c, **P)
    if f >= 5:
        k = f - 5
        c.text("++", 50, 24 - k * 2, GREEN, WHITE)
        c.sprite(HEART_S, 14, 26 - k * 3, PAL)
        if k >= 2:
            c.sprite(HEART_S, 60, 18 - (k - 2) * 3, PAL)
    c.caption("thanks++")


def s_haha(c, f):
    ph = f % 2
    clawd(c, dx=[-1, 1][ph], dy=-ph, la=[-9, 0][ph], ra=[0, -9][ph], eyes="gt",
          lift=(2, 0, 0, 2) if ph else (0, 2, 2, 0))
    words = [("ha", 4, 22, 0), ("HA", 58, 14, 2), ("ha", 12, 8, 4), ("HA", 46, 26, 6), ("ha", 30, 4, 5)]
    for s, x, y, start in words:
        age = (f - start) % 8
        if age < 4:
            c.text(s, x, y - age, RED, WHITE)
    c.caption("'ha'*999")


def s_fight(c, f):
    sway = [0, 0, -1, -1, 0, 1, 1, 1, 0, 0, -1, -1][f]
    hand = [0, -1, -2, -2, -1, 0, 0, 0, -1, -2, -2, -1][f]
    step = (f // 3) % 2
    bl, bt, bw, bh = clawd(c, dx=sway, ra=-12 + hand, la=[-8, -2][step], eyes="angry",
                           lift=(2, 0, 2, 0) if step else (0, 2, 0, 2))
    # 头带
    c.rect(bl, bt + 2, bw, 2, WHITE)
    c.rect(bl + bw // 2 - 1, bt + 1, 3, 4, RED)
    c.rect(bl - 3, bt + 2 + (f % 2), 3, 1, WHITE)
    c.rect(bl - 6, bt + 3 - (f % 2), 3, 1, WHITE)
    # 旗子：竿 + 波浪布
    hx = bl + bw + 3
    top = bt - 14 + hand
    c.rect(hx, top, 1, 22, BROWN)
    c.rect(hx - 1, top - 1, 3, 1, YEL)
    for i in range(12):
        off = round(1.5 * math.sin(i * 0.7 - f * 0.9))
        for j in range(8):
            c.dot(hx + 1 + i, top + j + off, RED if j < 2 or j > 5 else WHITE)
    c.caption("go(go(go))")


def s_there(c, f):
    dxs = [40, 28, 16, 6, -1, 0, 0, 0, 0, 0, 0, 0]
    knock = f in (6, 8)
    walk = f < 4
    clawd(c, dx=dxs[f], sq=1 if f == 4 else 0, ex=-1 if f < 5 else 1,
          ra=-8 if knock else 0, rx=2 if knock else 0,
          lift=((0, 2, 0, 2) if f % 2 else (2, 0, 2, 0)) if walk else (0, 0, 0, 0),
          eyes="open" if f < 10 else "wide")
    if knock:
        c.text("tap", 63, 30, INK, WHITE)
    if f >= 10:
        c.sprite(QMARK, 37, 18 - (1 if f == 10 else 0))
    c.caption("ping @you")


def s_eat(c, f):
    if f < 5:
        clawd(c, eyes="open", ey=-1, ex=(f % 2) * 2 - 1, lift=(0, 0, 0, 2 if f % 2 else 0))
        for k in range(8):
            a = k / 8 * math.tau
            col = BODY if k == f % 8 else LGREY
            c.rect(39 + round(6 * math.cos(a)), 18 + round(6 * math.sin(a)), 2, 2, col)
    elif f == 5:
        clawd(c, eyes="wide", la=-6, ra=-6)
        c.sprite(BOWL, 33, 20, BOWL_PAL)
    else:
        up = f % 2 == 1
        bl, bt, bw, bh = clawd(c, eyes="star" if f == 6 else "happy", blush=True, ra=-6 if up else 0)
        c.sprite(BOWL, 33, 48 if f > 6 else 46, BOWL_PAL)
        sx, sy = bl + bw + 3, (bt + 6) if up else (bt + 14)
        c.rect(sx, sy, 1, 14, BROWN)
        c.rect(sx + 2, sy + 1, 1, 13, BROWN)
        if up:
            c.rect(sx, sy - 1, 3, 2, WHITE)
            c.text("nom", 54, 20 - (f % 4), INK, WHITE)
        if f == 6:
            for (x, y) in ((26, 42), (56, 40), (40, 36)):
                pass
    c.caption("await lunch")


def s_tea(c, f):
    sip = f % 5 in (2, 3, 4)
    bl, bt, bw, bh = clawd(c, la=2, ra=2, eyes="sleep" if sip else "happy", blush=True,
                           dy=1 if sip else 0)
    cx, cy = bl + 10, bt + 13
    for i in range(5):
        c.dot(cx + 5 + i // 2, cy - 1 - i, PINK)
    c.sprite(CUP, cx, cy, PAL)
    if sip:
        k = f % 5 - 2
        c.dot(cx + 5 + k, cy - 1 - k * 2, PEARL)
    if f >= 4:
        k = f - 4
        if k < 5:
            c.text("+1", 60, 26 - k * 2, GREEN, WHITE)
            c.text("HP", 59, 36 - k * 2, GREEN, WHITE)
    c.caption("import boba")


def s_fish(c, f):
    if f < 4:
        clawd(c, la=-13, ra=-13, eyes="happy", blush=True, dy=-(f % 2))
        c.sprite(FISH_A if f % 2 else FISH_B, 33, 17 - (f % 2), FISH_PAL)
    elif f < 6:
        clawd(c, la=-13, ra=-13, eyes="open" if f == 4 else "wide", ex=-2)
        c.sprite(FISH_A, 33, 17, FISH_PAL)
        if f == 5:
            c.sprite(EXCL, 16, 18)
    else:
        if f == 6:
            c.sprite(FISH_B, 36, 28, FISH_PAL)
        else:
            c.sprite(FISH_A if f == 10 else FISH_B, 46, 38, FISH_PAL)  # 尾巴从身后露出来
        clawd(c, la=0 if f > 6 else -6, ra=0 if f > 6 else -6,
              eyes="blink" if f == 9 else "open", ex=1, ey=-1)
        if f >= 8:
            c.sprite(NOTE, 58, 22 - (f % 2) * 2, PAL)
            c.sprite(DROP, 16, 34 + (f - 8), PAL)
    c.caption("git stash")


def s_off(c, f):
    ph = f % 4
    lift = [(4, 0, 4, 0), (1, 1, 1, 1), (0, 4, 0, 4), (1, 1, 1, 1)][ph]
    clawd(c, dx=2, dy=[0, -2, 0, -2][ph], la=[-5, 0, 2, 0][ph], ra=[2, 0, -5, 0][ph],
          lift=lift, eyes="happy", ex=1)
    for k, (y, w) in enumerate(((38, 10), (46, 14), (54, 8), (30, 6))):
        x = (12 - (f * 6 + k * 9)) % 24 - 8
        c.rect(x, y, w, 1, LGREY)
    for k in range(2):
        a = (f + k * 2) % 4
        c.sprite(PUFF if a < 2 else ["g"], 16 - a * 3, 60 - a, PAL)
    c.sprite(NOTE, 66, 16 - [0, 2, 0, 2][ph], PAL)
    c.caption("exit(0)")


def s_oom(c, f):
    sq = [0, 0, 1, 2, 3, 4, 6, 8, 10, 12, 12, 12][f]
    eyes = "open" if f < 3 else "droop" if f < 9 else "x"
    bl, bt, bw, bh = clawd(c, sq=sq, la=min(4, sq // 2), ra=min(4, sq // 2), eyes=eyes)
    c.sprite(BATT, 33, 14, PAL)
    cells = max(0, 4 - f // 2)
    cc = GREEN if cells >= 3 else YEL if cells == 2 else RED
    for i in range(cells):
        c.rect(35 + i * 2 + i, 16, 2, 2, cc)
    if cells == 0 and f % 2 == 0:
        c.sprite(BATT, 33, 14, PAL, RED)
        c.sprite(BATT, 33, 14, {"k": RED})
    if 3 <= f <= 8:
        c.sprite(DROP, bl + bw + 1, bt - 2 + (f - 3), PAL)
    if f >= 9:
        for k in range(3):
            a = f * 0.9 + k * math.tau / 3
            pass
    c.caption("OOMKilled")


def s_angry(c, f):
    ph = f % 2
    bl, bt, bw, bh = clawd(c, dx=[-1, 1][ph], la=[-10, -6][ph], ra=[-6, -10][ph], eyes="angry",
                           col=ANGRY if ph else BODY, lift=(3, 0, 0, 0) if f % 4 < 2 else (0, 0, 0, 3),
                           dy=ph)
    c.sprite(VEIN, bl + bw - 4, bt - 3 - ph, PAL)
    for k, x in enumerate((bl - 4, bl + bw - 1)):
        p = (f + k * 2) % 4
        c.sprite(STEAM, x + (-p if k == 0 else p), bt - 6 - p * 2, PAL)
    c.caption("rm -rf calm")


def s_cry(c, f):
    bl, bt, bw, bh = clawd(c, dy=f % 2, la=2 + f % 2, ra=3 - f % 2, eyes="gt")
    ey = bt + 8
    for side, x0 in ((0, bl + 5), (1, bl + bw - 6)):
        for k in range(5):
            t = ((k + f * 0.5) % 5) / 5
            x = x0 + (-1 if side == 0 else 1) * round(t * 14)
            y = ey - round(6 * t * (1 - t) * 4) + round(t * t * 16)
            c.rect(x, y, 2, 2, BLUE)
    pw = min(44, 16 + f * 4)
    c.rect(40 - pw // 2, GROUND, pw, 1, BLUE)
    c.rect(40 - pw // 2 + 3, GROUND + 1, pw - 6, 1, BLUE_L)
    c.caption("throw tears")


def s_shock(c, f):
    if f == 0:
        clawd(c, eyes="open")
    elif f in (1, 2):
        clawd(c, dy=-6, sq=-2, la=-14, ra=-14, air=True, lift=(-2, -2, -2, -2), eyes="wide")
        c.sprite(EXCL, 38, 4)
        if f == 2:
            c.glitch(f)
    elif f in (3, 4):
        clawd(c, dy=-3, la=-12, ra=-12, air=True, eyes="wide")
        c.sprite(EXCL, 38, 8)
        if f == 4:
            c.glitch(f)
    elif f == 5:
        clawd(c, dy=2, sq=3, la=-8, ra=-8, eyes="wide")
        c.glitch(f)
    else:
        clawd(c, dx=[-1, 1][f % 2], la=-12, ra=-12, eyes="wide")
        c.sprite(EXCL, 34, 14)
        c.sprite(QMARK, 41, 14)
        for x in (16, 62):
            c.rect(x, 28 + (f % 2), 1, 4, INK)
            c.rect(x + (2 if x < 40 else -2), 30 + (f % 2), 1, 3, INK)
    c.caption("SIGSEGV?!")


def s_think(c, f):
    seq = [0, 1, 2, 3, 4, 5, 5, 4, 3, 2, 1, 0]
    look = [(-1, -1)] * 4 + [(1, -1)] * 4 + [(0, -2)] * 4
    ex, ey = look[f]
    clawd(c, ex=ex, ey=ey, ra=[-4, -3][f % 2], dy=(f // 3) % 2, eyes="blink" if f == 7 else "open")
    c.sprite(SPIN[seq[f]], 36, 18, PAL, BODY)
    for k in range((f // 3) % 4):
        c.rect(46 + k * 3, 23, 2, 2, BODY)
    c.caption("thinking...")


def s_love(c, f):
    sway = [0, 1, 1, 0, 0, -1, -1, 0][f]
    clawd(c, dx=sway, la=[-8, -4][f % 2], ra=[-4, -8][f % 2], eyes="heart", blush=True)
    if f % 2 == 0:
        c.sprite(HEART_B, 35 + sway, 14, PAL)
    else:
        c.sprite(HEART, 36 + sway, 16, PAL)
    for k, x in enumerate((10, 64, 20, 56)):
        p = (f + k * 2) % 8
        if p < 6:
            c.sprite(HEART_S, x + (p % 2), 38 - p * 4, PAL)
    c.caption("love=true")


def s_hug(c, f):
    P = [
        dict(eyes="happy", blush=True),
        dict(la=-5, ra=-5, lx=1, rx=1, eyes="happy", blush=True),
        dict(la=-9, ra=-9, lx=3, rx=3, eyes="happy", blush=True),
        dict(la=-9, ra=-9, lx=3, rx=3, eyes="happy", blush=True, dy=-1),
        dict(hug=True, sq=2, eyes="squeeze", blush=True),
        dict(hug=True, sq=2, dx=-1, eyes="squeeze", blush=True),
        dict(hug=True, sq=2, dx=1, eyes="squeeze", blush=True),
        dict(la=-9, ra=-9, lx=3, rx=3, eyes="happy", blush=True),
        dict(la=-4, ra=-4, eyes="happy", blush=True),
        dict(eyes="happy", blush=True),
    ][f]
    clawd(c, **P)
    if 4 <= f <= 7:
        k = f - 4
        c.sprite(HEART, 36, 18 - k, PAL)
        c.sprite(HEART_S, 18 - k, 28 - k * 2, PAL)
        c.sprite(HEART_S, 58 + k, 26 - k * 2, PAL)
    c.caption("hug(you)")


CONF_COL = [RED, YEL, GREEN, BLUE, PINK, PURPLE, CYAN, BODY]


def s_great(c, f):
    prog = [0, 3, 6, 9, 12, 15, 18, 21, 24]
    if f < 9:
        clawd(c, eyes="open", ey=-1, la=-2 + (f % 2), ra=-1 - (f % 2))
        p = prog[f]
    else:
        P = [dict(dy=-7, sq=-2, la=-14, ra=-14, air=True, eyes="star"),
             dict(dy=-5, la=-14, ra=-14, air=True, eyes="star"),
             dict(dy=2, sq=3, la=-6, ra=-6, eyes="star"),
             dict(la=-14, ra=-6, eyes="happy", blush=True),
             dict(la=-6, ra=-14, eyes="happy", blush=True)][f - 9]
        clawd(c, **P)
        p = 24
    c.rect(27, 22, 26, 1, INK); c.rect(27, 28, 26, 1, INK)
    c.rect(27, 22, 1, 7, INK); c.rect(52, 22, 1, 7, INK)
    c.rect(28, 23, 24, 5, GREY_D)
    c.rect(28, 23, p, 5, WHITE if f == 9 else GREEN)
    if f >= 9:
        c.ctext("LGTM", 40, 10, GREEN_D, WHITE)
        t = f - 8
        rnd = random.Random(7)
        for k in range(12):
            a = k / 12 * math.tau + rnd.random() * 0.3
            sp = 4 + rnd.random() * 3
            x = 40 + math.cos(a) * sp * t
            y = 25 + math.sin(a) * sp * t * 0.8 + t * t * 0.9
            c.rect(x, y, 2 if k % 2 else 1, 1 if k % 2 else 2, CONF_COL[k % 8])
    else:
        c.ctext(f"{p * 100 // 24}%", 40, 11, INK, WHITE)
    c.caption("100% pass")


def s_work(c, f):
    bl, bt, bw, bh = clawd(c, la=[-3, -1][f % 2], ra=[-1, -3][f % 2],
                           eyes="blink" if f == 7 else "open", ey=2)
    lx, ly = bl + 3, bt + 12
    c.rect(lx, ly, 24, 12, GREY_D)
    c.rect(lx + 1, ly + 1, 22, 10, GREY)
    c.sprite(SPIN[4], lx + 9, ly + 3, PAL, BODY)
    c.rect(lx - 3, ly + 12, 30, 2, GREY_D)
    for k in range(4):
        p = (f + k * 2) % 8
        x = [14, 62, 22, 56][k]
        col = GREEN if k % 2 == 0 else RED
        if p < 6:
            c.text("+" if k % 2 == 0 else "-", x + (p % 2), 32 - p * 3, col, WHITE)
    c.text("tk", 6, 44 + (f % 2), INK, WHITE)
    c.text("tk", 66, 44 + 1 - (f % 2), INK, WHITE)
    c.caption("git commit")


def s_hungry(c, f):
    rumble = f % 4 == 1
    bl, bt, bw, bh = clawd(c, dx=1 if rumble else 0, dy=1, la=3, ra=3, eyes="droop",
                           sq=1 if f % 4 == 2 else 0)
    c.rect(bl + 12, bt + 14, 2, 1 + (f % 4) * 2, BLUE)
    c.rect(55, 38, 2, 2, LGREY)
    c.rect(58, 33, 3, 3, LGREY)
    c.sprite(CLOUD, 50, 14, PAL)
    c.sprite(BOWL, 51, 15 + (f % 2), BOWL_PAL)
    if rumble or f % 4 == 2:
        c.text("grr", 4, 44 - (f % 4), BROWN, WHITE)
    c.caption("fetch(food)")


def s_bye(c, f):
    if f < 6:
        clawd(c, la=[-13, -7][f % 2], ra=[-7, -13][f % 2], eyes="happy", blush=True)
        for x in (10, 69):
            c.rect(x, 32 + (f % 2) * 2, 1, 3, INK)
    else:
        k = f - 6
        dx = [0, 5, 10, 16, 23, 31][k]
        clawd(c, dx=dx, eyes="happy", ex=2, la=[-8, 0][k % 2], ra=[0, -8][k % 2],
              lift=(3, 0, 3, 0) if k % 2 else (0, 3, 0, 3), dy=-(k % 2))
        if k >= 2:
            c.sprite(PUFF, 12 + dx, 60, PAL)
    c.caption("logout")


def s_what(c, f):
    tilt = [0, 1, 2, 2, 2, 2, 2, 2, 1, 0][f]
    clawd(c, eyes="dot", ex=[0, 0, -1, -1, 1, 1, 0, 0, 0, 0][f], eyl=-tilt, eyr=tilt // 2,
          ra=-12, rx=f % 2, la=1)
    for k, (x, y, start) in enumerate(((18, 20, 2), (37, 12, 4), (56, 20, 6))):
        if f >= start and not (f >= 8 and (f + k) % 2):
            c.sprite(QMARK, x, y - (1 if f == start else 0))
    c.caption("undefined?")


def s_nap(c, f):
    pad = [(0, 2, 0, 2), (1, 1, 1, 1), (2, 0, 2, 0), (1, 1, 1, 1)][f % 4]
    upside_down(c, eyes="sleep", air=True, lift=pad, la=2, ra=2, sq=[0, 1][f // 4 % 2], blush=True)
    for k in range(3):
        p = (f + k * 3) % 8
        if p < 6:
            c.sprite(ZZ if k != 1 else ZZ_S, 58 + p, 34 - p * 3, PAL)
    c.caption("sudo nap")


# ───────── 第二批：Telegram 常见反应贴纸 ─────────
XMARK = outlined(["RR...RR", ".RR.RR.", "..RRR..", ".RR.RR.", "RR...RR"])
REVERT = ["...NNNN..", "..N....N.", "NNN.....N", ".N......N", "........N", "N.......N", ".N.....N.", "..NNNNN.."]
PARTY_HAT = outlined(["....W....", "...WWW...", "....P....", "...PPY...", "...YPP...", "..PPYPP..",
                      "..YPPYP..", ".PPYPPYP.", ".YPPYPPY.", "PPYPPYPPP"])
POPCORN = outlined(["..c..cc.c...", ".ccccccccc..", "cccccYcccccc", "RRwwRRwwRRww", "RRwwRRwwRRww",
                    ".RwwRRwwRRw.", ".RwwRRwwRRw.", ".RwwRRwwRRw.", "..wwRRwwRR.."])
MUG = outlined(["CCCCCCC..", "wwwwwwwww", "wwwwwww.w", "www#www.w", "wwwwwwwww", "wwwwwww..", ".wwwww..."])
BUG_A = [".k...k.", "..k.k..", ".GGGGG.", "kGdGdGk", ".GGGGG.", "k.k.k.."]
BUG_B = [".k...k.", "..k.k..", ".GGGGG.", "kGdGdGk", ".GGGGG.", ".k.k.k."]
BUG_FLAT = ["k.d.k.d.k", "GGGGGGGGG"]
FLAME_A = ["...R...", "..RR...", "..RYR..", ".RYYR..", ".RYYYR.", "RYYyYYR", "RYyyyYR", ".RYyYR.", "..RRR.."]
FLAME_B = flipx(FLAME_A)
JET = [["RYR", "RyR", ".R.", ".R."], ["RYR", "RyR", "RYR", ".R.", ".R.", "..."]]
PAL.update({"C": (0x6B, 0x45, 0x2E)})


def bubble(c, x, y, s):
    """像素对话气泡"""
    w = text_w(s) + 6
    c.rect(x + 1, y, w - 2, 13, INK)
    c.rect(x, y + 1, w, 11, INK)
    c.rect(x + 1, y + 1, w - 2, 11, WHITE)
    c.rect(x + 2, y + 13, 3, 1, INK)
    c.rect(x + 2, y + 14, 1, 1, INK)
    c.rect(x + 3, y + 12, 1, 1, WHITE)
    c.text(s, x + 3, y + 2, INK)


def hands_front(c, bl, bt, y, gap=0):
    """身体前面合在一起的两只手（深一号的橙色，和抱抱同一套）"""
    cx = bl + 15
    c.rect(cx - 6 - gap, y, 6, 6, BODY_D)
    c.rect(cx + gap, y, 6, 6, BODY_D)


def s_hi(c, f):
    dys = [26, 18, 10, 3, -3, 2, 0, 0, 0, 0, 0, 0]
    up = f in (3, 4)
    clawd(c, dy=dys[f], air=f == 4, sq=2 if f == 5 else 0, la=-6 if up else 0,
          ra=-6 if up else ([-13, -8][f % 2] if f >= 6 else 0), ex=1 if f >= 6 else 0)
    if f >= 6:
        bubble(c, 54, 14 - (1 if f == 6 else 0), "hi!")
    c.caption("print('hi')")


def s_yes(c, f):
    nod = [0, 2, 3, 1, 0, 2, 3, 1, 0, 0][f]
    clawd(c, dy=nod, ey=min(2, nod), la=1 + nod // 2, ra=1 + nod // 2)
    if f >= 2:
        c.sprite(CHECK, 35, 14 - (1 if f in (2, 6) else 0))
    c.caption("return true")


def s_no(c, f):
    sh = [0, -3, 3, -3, 3, -2, 2, 0, 0, 0][f]
    clawd(c, dx=sh, ex=(sh > 0) - (sh < 0), la=2, ra=2)
    if f >= 1:
        c.sprite(XMARK, 35 + sh // 2, 16)
    c.caption("return false")


def s_sorry(c, f):
    P = [dict(), dict(dy=1, sq=1, la=2, ra=2), dict(dy=3, sq=3, la=4, ra=4, ey=2),
         dict(dy=3, sq=3, la=4, ra=4, ey=2), dict(dy=3, sq=3, la=4, ra=4, ey=2),
         dict(dy=3, sq=3, la=4, ra=4, ey=2), dict(dy=1, sq=1, la=1, ra=1), dict(), dict(), dict()][f]
    bl, bt, bw, bh = clawd(c, **P)
    if 2 <= f <= 7:
        c.sprite(DROP, bl + bw + 1, bt - 3 + (f - 2), PAL)
    c.sprite(REVERT, 35, 16 - (f % 2), PAL)
    c.caption("git revert")


def s_please(c, f):
    dy = [0, -1, 0, -1, 0, -1, 0, -1][f]
    wig = [-3, -5][f % 2]
    clawd(c, dy=dy, ey=-2, la=wig, ra=[-5, -3][f % 2], dx=[0, 0, -1, -1, 0, 0, 1, 1][f])
    if f >= 2:
        bubble(c, 54, 12, "pls")
    c.caption("please()")


def s_clap(c, f):
    closed = f % 2 == 1
    bl, bt, bw, bh = clawd(c, arms=False, dy=0 if closed else -1)
    if closed:
        # 手臂斜着举过头顶，两只手合上
        for k in range(3):
            c.rect(bl + k * 3, bt - 3 - k * 3, 4, 3, BODY)
            c.rect(bl + bw - 4 - k * 3, bt - 3 - k * 3, 4, 3, BODY)
        c.rect(bl + 9, bt - 14, 6, 6, BODY)
        c.rect(bl + 15, bt - 14, 6, 6, BODY)
        cx, cy = bl + 15, bt - 14
        for (x, y, w, h) in ((cx - 1, cy - 6, 2, 3), (cx - 9, cy - 3, 3, 1), (cx + 7, cy - 3, 3, 1),
                             (cx - 7, cy - 6, 1, 2), (cx + 6, cy - 6, 1, 2)):
            c.rect(x, y, w, h, YEL)
    else:
        c.rect(bl - 7, bt - 4, 6, 6, BODY)
        c.rect(bl + bw + 1, bt - 4, 6, 6, BODY)
        c.rect(bl - 3, bt + 1, 4, 6, BODY)
        c.rect(bl + bw - 1, bt + 1, 4, 6, BODY)
    c.caption("clap(clap)")


def s_party(c, f):
    sway = [-1, 0, 1, 0][f % 4]
    bl, bt, bw, bh = clawd(c, dx=sway, la=[-12, -4][f % 2], ra=[-4, -12][f % 2], dy=-(f % 2),
                           lift=(2, 0, 0, 2) if f % 2 else (0, 2, 2, 0))
    c.sprite(PARTY_HAT, bl + 10 + (1 if f % 4 == 1 else 0), bt - 12, PAL)
    rnd = random.Random(3)
    for k in range(16):
        x0, y0 = rnd.randint(2, 76), rnd.randint(0, 60)
        y = (y0 + f * 4) % 62
        x = x0 + round(math.sin(f * 0.8 + k))
        c.rect(x, y, 2 if (k + f) % 2 else 1, 1 if (k + f) % 2 else 2, CONF_COL[k % 8])
    c.caption("party()")


def s_popcorn(c, f):
    eat = f % 4 in (1, 2)
    bl, bt, bw, bh = clawd(c, la=2, ra=-8 if eat else 1, ey=-1, dy=f % 2 if f >= 8 else 0)
    c.sprite(POPCORN, bl + 9, bt + 12, PAL)
    if eat:
        c.rect(bl + bw + 2, bt + 2 - (f % 2), 2, 2, CREAM)
    p = f % 5
    if p < 3:
        c.rect(bl + 12 + p * 2, bt + 9 - p * 2, 2, 2, CREAM)
    c.caption("watch drama")


def s_shrug(c, f):
    ph = f % 4
    up = ph in (1, 2)
    clawd(c, la=-9 if up else 1, ra=-9 if up else 1, lx=1 if up else 0, rx=1 if up else 0,
          dy=-1 if up else 0, sq=-1 if up else 0, ex=[0, -1, 1, 0][ph] if f < 4 else [0, 1, -1, 0][ph])
    c.caption("// idk")


def s_facepalm(c, f):
    if f < 2:
        clawd(c)
    elif f == 2:
        clawd(c, ra=-8)
    else:
        bl, bt, bw, bh = clawd(c, dy=1, sq=1, la=3, arms=False)
        c.rect(bl - 6, bt + bh - 12 + 3, 6, 6, BODY)
        c.rect(bl + bw - 13, bt + 4, 12, 8, BODY_D)
        c.rect(bl + bw - 1, bt + 10, 4, 4, BODY_D)
        for k in range(min(4, f - 2)):
            c.rect(bl + 4 + k * 6, bt - 9 + (k % 2) * 2, 1, 5, PURPLE)
        if f >= 6:
            c.sprite(STEAM, bl - 10 - (f - 6), bt + 2 - (f - 6), PAL)
    c.caption("facepalm()")


def box(c):
    c.rect(18, 50, 44, 14, (0xC8, 0x96, 0x5A))
    c.rect(18, 50, 44, 1, (0x9A, 0x6E, 0x3E))
    c.rect(18, 50, 1, 14, (0x9A, 0x6E, 0x3E))
    c.rect(61, 50, 1, 14, (0x9A, 0x6E, 0x3E))
    c.rect(36, 50, 8, 7, (0xE8, 0xD8, 0xB0))
    for i in range(7):
        c.rect(18 - i, 49 - i // 2, 2, 1, (0xB0, 0x80, 0x48))
        c.rect(60 + i, 49 - i // 2, 2, 1, (0xB0, 0x80, 0x48))


def s_peek(c, f):
    dys = [16, 16, 11, 5, 5, 5, 5, 5, 11, 16]
    exs = [0, 0, 0, -2, -2, 2, 2, 0, 0, 0]
    clawd(c, dy=dys[f], ex=exs[f], legs=False)
    box(c)
    if f == 7:
        c.sprite(EXCL, 39, 24)
    c.caption("peek()")


def table(c, x, y, mode):
    tc, td = BROWN, (0x5E, 0x3C, 0x26)
    if mode == 0:
        c.rect(x, y, 24, 3, tc); c.rect(x, y + 2, 24, 1, td)
        c.rect(x + 1, y + 3, 2, 8, td); c.rect(x + 21, y + 3, 2, 8, td)
    elif mode == 1:
        c.rect(x, y, 3, 24, tc); c.rect(x + 2, y, 1, 24, td)
        c.rect(x + 3, y + 1, 8, 2, td); c.rect(x + 3, y + 21, 8, 2, td)
    else:
        c.rect(x, y + 8, 24, 3, tc); c.rect(x, y + 8, 24, 1, td)
        c.rect(x + 1, y, 2, 8, td); c.rect(x + 21, y, 2, 8, td)


def s_table(c, f):
    angry = 3 <= f <= 8
    P = [dict(), dict(ex=-1), dict(dy=2, la=4, ra=4, ey=1), dict(dy=-2, sq=-1, la=-8, ra=-8),
         dict(dy=-1, la=-14, ra=-14), dict(la=-14, ra=-14), dict(la=-14, ra=-14), dict(la=-12, ra=-12),
         dict(la=-10, ra=-10, dx=1), dict(la=-4, ra=-4), dict(la=0, ra=0), dict()][f]
    bl, bt, bw, bh = clawd(c, col=ANGRY if angry and f % 2 else BODY, **P)
    T = {0: (28, 53, 0), 1: (28, 53, 0), 2: (28, 54, 0), 3: (28, 44, 0), 4: (48, 18, 1), 5: (58, 4, 2), 6: (72, -4, 1)}
    if f in T:
        table(c, *T[f])
        if f in (4, 5):
            for k in range(3):
                c.rect(T[f][0] - 8 - k * 2, T[f][1] + 6 + k * 5, 5, 1, LGREY)
    if 7 <= f <= 9:
        for k, x in enumerate((bl - 4, bl + bw - 1)):
            p = (f + k) % 3
            c.sprite(STEAM, x + (-p if k == 0 else p), bt - 6 - p * 2, PAL)
    c.caption("DROP TABLE")


def s_rocket(c, f):
    bob = [-8, -9, -10, -9][f % 4]
    bl, bt, bw, bh = clawd(c, dy=bob, air=True, lift=(2, 2, 2, 2), la=2, ra=2, ey=-1)
    for rel in (0, 6, bw - 9, bw - 3):
        c.sprite(JET[(f + rel) % 2], bl + rel, bt + bh + 4, PAL)
    for k, x in enumerate((8, 16, 64, 72, 4, 70)):
        y = (k * 13 + f * 7) % 60
        c.rect(x, y, 1, 5 + (k % 3), LGREY)
    for k in range(3):
        a = (f + k * 3) % 8
        c.sprite(PUFF, 30 + k * 8 - a + (k * a) % 3, 58 + a // 2, PAL)
    c.caption("git push")


def s_coffee(c, f):
    sip = f in (4, 5, 6)
    bl, bt, bw, bh = clawd(c, dy=1 if sip else 0, la=2, ra=2, ey=-1 if sip else 0)
    mx, my = bl + 10, bt + 11 - (3 if sip else 0)
    if not sip:
        for col in (0, 1):
            for k in range(7):
                if (k + f + col * 2) % 4 == 3:
                    continue
                c.dot(mx + 2 + col * 4 + round(math.sin((k + f) * 0.9 + col)), my - 2 - k, LGREY)
    c.sprite(MUG, mx, my, PAL)
    c.caption("brew coffee")


def s_bug(c, f):
    stomp = f >= 7
    dx = 0 if f < 9 else 10
    P = dict(ex=[-3, -3, -2, -2, -1, -1][f] if f < 6 else 0, ey=1 if f < 6 else 0)
    if f == 6:
        P = dict(dy=-7, sq=-2, la=-12, ra=-12, air=True)
    elif f == 7:
        P = dict(dy=3, sq=3, la=-2, ra=-2)
    elif f == 8:
        P = dict(dy=1, sq=1)
    elif f >= 9:
        P = dict(dx=dx, ex=-2, ey=1)
    clawd(c, **P)
    if f < 6:
        c.sprite(BUG_A if f % 2 else BUG_B, 4 + f * 4, 58, PAL)
    elif f == 6:
        c.sprite(BUG_A, 23, 58, PAL)
    else:
        c.sprite(BUG_FLAT, 22, 62, PAL)
    if f == 7:
        for (x, y, w, h) in ((16, 60, 3, 1), (16, 56, 2, 1), (34, 57, 2, 1), (35, 61, 3, 1)):
            c.rect(x, y, w, h, YEL)
    if f >= 9:
        c.sprite(CHECK, 20, 30 - (1 if f == 9 else 0))
    c.caption("fix(bug)")


def s_fine(c, f):
    bl, bt, bw, bh = clawd(c, dy=3, la=2, ra=2)
    c.sprite(MUG, bl + 10, bt + 12, PAL)
    for k, (x, y) in enumerate(((1, 50), (70, 48), (8, 36), (64, 32), (60, 54))):
        c.sprite(FLAME_A if (f + k) % 2 else FLAME_B, x, y - (f + k) % 2, PAL)
    for k in range(3):
        a = (f + k * 3) % 9
        c.sprite(PUFF, 14 + k * 24 + (a % 2), 26 - a * 3, dict(PAL, g=GREY_D))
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
    return c.img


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


FFMPEG = r"E:\LAMMPS 30Sep2026\bin\ffmpeg.exe"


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
