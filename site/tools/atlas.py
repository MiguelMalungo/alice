#!/usr/bin/env python3
"""Paints the texture atlas the rabbit hole is dressed with, and a tiling earth texture for its walls.

    python3 tools/atlas.py            (needs Pillow, numpy, scipy)

Writes  models-src/atlas.png   2048x2048 master, read by the Blender scripts
        models-src/atlas.json  name -> [u0, v0, u1, v1] in Blender UV space (v up)
        models-src/earth.png   1024x1024 seamless
        public/tex/atlas.webp, atlas-1k.webp, earth.webp, earth-512.webp   what the site ships

Everything in the hole (books, shelves, jars, clocks, pictures, cards, cups) takes its colour from one
image, so a whole stretch of the well is a single draw call on a phone. Light is baked separately,
into vertex colours (tools/blender/hole.py), and multiplied with this in the browser.
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
SRC = os.path.join(SITE, "models-src")
TEX = os.path.join(SITE, "src", "assets", "tex")       # imported by the site, so the build names each file by its content
IMG = os.path.join(SITE, "public", "img")
os.makedirs(SRC, exist_ok=True); os.makedirs(TEX, exist_ok=True)

S = 2048
atlas = Image.new("RGB", (S, S), (120, 90, 60))
used = Image.new("L", (S, S), 0)
regions = {}
rnd = random.Random(1865)            # the year the book came out
nrnd = np.random.default_rng(1865)

FONTS = "/System/Library/Fonts/Supplemental/"
def font(name, size, index=0):
    try: return ImageFont.truetype(FONTS + name, size, index=index)
    except Exception: return ImageFont.load_default()
BASK = lambda s, bold=False: font("Baskerville.ttc", s, 1 if bold else 0)
DIDOT = lambda s: font("Didot.ttc", s, 0)
COPPER = lambda s: font("Copperplate.ttc", s, 1)
SYMBOLS = lambda s: ImageFont.truetype("/System/Library/Fonts/Apple Symbols.ttf", s)

def put(name, x, y, im):
    """Paste a finished tile and remember where it is."""
    im = im.convert("RGB")
    atlas.paste(im, (x, y))
    used.paste(255, (x, y, x + im.width, y + im.height))
    regions[name] = [x / S, 1 - (y + im.height) / S, (x + im.width) / S, 1 - y / S]

def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def shade(c, k): return tuple(max(0, min(255, int(v * k))) for v in c)

def fbm(w, h, beta=1.8, seed=0, aniso=(1.0, 1.0)):
    """Seamless fractal noise in 0..1 (filtered white noise, so it wraps on both edges)."""
    g = np.random.default_rng(seed)
    f = np.fft.fft2(g.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * aniso[1]; fx = np.fft.fftfreq(w)[None, :] * aniso[0]
    k = np.sqrt(fx * fx + fy * fy); k[0, 0] = 1
    n = np.real(np.fft.ifft2(f / k ** beta))
    n = (n - n.min()) / (n.max() - n.min())
    return n

def to_img(arr): return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
def ramp(n, stops):
    """Map 0..1 noise through colour stops [(t, (r,g,b)), ...]."""
    out = np.zeros(n.shape + (3,))
    ts = [s[0] for s in stops]; cs = np.array([s[1] for s in stops], float)
    for c in range(3): out[..., c] = np.interp(n, ts, cs[:, c])
    return out

def wood(w, h, light, dark, seed, vertical=False, planks=0):
    grain = fbm(w, h, 1.6, seed, aniso=(0.06, 1.0))            # long streaks across x
    fine = fbm(w, h, 0.8, seed + 1, aniso=(0.02, 1.0))
    rings = 0.5 + 0.5 * np.sin((grain * 9 + fine * 2.5) * math.pi * 2)
    n = 0.55 * grain + 0.3 * rings + 0.15 * fine
    a = ramp(n, [(0, dark), (0.45, mix(dark, light, 0.55)), (1, light)])
    for _ in range(max(1, w * h // 60000)):                      # knots
        cx, cy, r = nrnd.integers(0, w), nrnd.integers(0, h), nrnd.integers(5, 13)
        yy, xx = np.ogrid[:h, :w]
        d = np.sqrt(((xx - cx) / (r * 2.2)) ** 2 + ((yy - cy) / r) ** 2)
        a *= (1 - 0.5 * np.exp(-d * d * 2))[..., None]
    im = to_img(a)
    if planks:
        d = ImageDraw.Draw(im); step = h / planks
        for i in range(1, planks):
            y = int(i * step); d.line([(0, y), (w, y)], fill=shade(dark, 0.45), width=3); d.line([(0, y + 3), (w, y + 3)], fill=shade(light, 1.08), width=1)
    return im.rotate(90, expand=True).resize((w, h)) if vertical else im

# ------------------------------------------------------------------ row 0: book spines (32 x 64px, 320 tall)
COVERS = ["#7A1F1B", "#8E2A22", "#5B1A2A", "#24493B", "#1F5B52", "#2F6F68", "#1F2F4F", "#2A3A63", "#6B4A1F", "#8A6A2A",
          "#4A2F1D", "#6A3F24", "#3B3B3B", "#D9C8A0", "#B3302A", "#46301F", "#7A5A7A", "#39566B", "#A85A2A", "#56602C"]
TITLES = ["ALICE", "BRUNCH", "CAFÉ", "PORTO", "CHÁ", "COELHO", "SONHOS", "RECEITAS", "MAPAS", "RAINHA", "RELÓGIOS", "POEMAS",
          "COPAS", "ESPELHO", "PANQUECAS", "MARAVILHAS", "LARANJA", "CHAPELEIRO", "ALMADA", "CHESHIRE", "XADREZ", "ROSAS"]
GOLD, GOLD_D = hexc("#D9B45A"), hexc("#9A7428")
def spine(i):
    cover = hexc(COVERS[i % len(COVERS)])
    cover = shade(cover, rnd.uniform(0.85, 1.15))
    w, h = 64, 320
    n = fbm(w, h, 1.2, 100 + i)
    a = np.array(cover, float)[None, None, :] * (0.86 + 0.28 * n[..., None])        # worn cloth / leather
    im = to_img(a); d = ImageDraw.Draw(im)
    light = sum(cover) > 420
    ink = hexc("#5A3A1A") if light else GOLD
    top = 44                                                                         # above this: plain cover (for the boards)
    style = i % 4
    for y in ([top + 14, top + 22, h - 30, h - 22] if style != 3 else [top + 18, h - 26]):
        d.line([(5, y), (w - 6, y)], fill=ink, width=2 if style < 2 else 1)
    if style == 1:
        for y in (top + 70, top + 150): d.line([(5, y), (w - 6, y)], fill=ink, width=1); d.line([(5, y + 4), (w - 6, y + 4)], fill=ink, width=1)
    if style == 2:                                                                    # a leather label
        d.rectangle([7, top + 50, w - 8, top + 190], fill=shade(cover, 0.55) if not light else hexc("#7A1F1B"), outline=ink)
    title = TITLES[i % len(TITLES)]
    f = BASK(21 if len(title) < 8 else 17, True)
    tw = int(d.textlength(title, font=f)) + 8
    t = Image.new("RGBA", (tw, 30), (0, 0, 0, 0)); ImageDraw.Draw(t).text((4, 3), title, font=f, fill=(GOLD if (style == 2 and light) else ink) + (255,))
    t = t.rotate(-90, expand=True)
    im.paste(t, ((w - t.width) // 2 + 1, top + 56 + max(0, (130 - t.height) // 2)), t)
    if style in (0, 3):                                                               # a small ornament
        d.ellipse([w // 2 - 5, h - 60, w // 2 + 5, h - 50], outline=ink, width=2)
    return im
for i in range(32): put(f"spine{i}", i * 64, 0, spine(i))

# ------------------------------------------------------------------ row 1: wood
put("wood_shelf", 0, 320, wood(512, 256, hexc("#B98A55"), hexc("#6E4826"), 11))
put("wood_dark", 512, 320, wood(512, 256, hexc("#7A5230"), hexc("#3A2414"), 12))
teal = wood(512, 256, hexc("#3F8F86"), hexc("#205A55"), 13)                          # painted, chipped at the edges
chips = fbm(512, 256, 1.1, 14) > 0.74
teal = Image.composite(wood(512, 256, hexc("#A07A4A"), hexc("#5E3F22"), 15), teal, Image.fromarray((chips * 255).astype(np.uint8)))
put("wood_teal", 1024, 320, teal)
put("wood_planks", 1536, 320, wood(512, 256, hexc("#8E6238"), hexc("#4A2E18"), 16, planks=4))

# ------------------------------------------------------------------ row 2: bark, paper, palette
bark = fbm(512, 256, 1.5, 21, aniso=(0.12, 1.0)); bark = 0.6 * bark + 0.4 * (0.5 + 0.5 * np.sin(fbm(512, 256, 1.0, 22, aniso=(0.05, 1)) * 40))
put("bark", 0, 576, to_img(ramp(bark, [(0, hexc("#2E1D10")), (0.5, hexc("#6B4A2C")), (1, hexc("#A3805A"))])))
pg = to_img(ramp(fbm(128, 128, 1.0, 23), [(0, hexc("#D8C7A0")), (1, hexc("#F3E8CF"))])); d = ImageDraw.Draw(pg)
for y in range(3, 128, 4): d.line([(0, y), (128, y)], fill=hexc("#BDA982"), width=1)
put("pages", 512, 576, pg)
put("parchment", 640, 576, to_img(ramp(fbm(256, 256, 1.6, 24), [(0, hexc("#CDAE72")), (0.5, hexc("#EBD9A8")), (1, hexc("#F7ECCB"))])))
SWATCH = {"brass": "#C9A24A", "gold": "#E0B95C", "iron": "#3A3531", "porcelain": "#F1E9DA", "teal": "#58B7A6", "jam": "#D9731F", "jam_dark": "#A8480F",
          "glass_green": "#4E7A4A", "glass_clear": "#C9D6CF", "wax": "#EFE2C4", "leather": "#5A3A22", "rope": "#B79A6A", "red": "#B3302A", "cream": "#F8ECE2",
          "black": "#1B1614", "white": "#FBF7EE", "felt": "#23201E", "flame": "#FFD98A", "glow": "#FFE9B8", "cork": "#B58C5A", "tin": "#A9B0AE", "pink": "#E7A6A0",
          "caramel": "#B4691F", "coffee": "#4A2A14", "milk": "#EAD9BE", "matcha": "#8FAE4E", "straw": "#C9A46A", "wood_board": "#9A6B3F", "silver": "#C8C8C4", "ribbon": "#7A1F1B"}
for k, (name, col) in enumerate(SWATCH.items()):
    c = hexc(col); n = fbm(64, 64, 1.2, 300 + k)
    put("c_" + name, 896 + (k % 16) * 64, 576 + (k // 16) * 64, to_img(np.array(c, float)[None, None, :] * (0.94 + 0.12 * n[..., None])))
lg = np.zeros((128, 128, 3)); yy = np.linspace(0, 1, 128)[:, None]
lg[...] = np.array(hexc("#FFF3C8"))[None, None, :] * (1 - 0.25 * yy[..., None]) + np.array(hexc("#FFB44A"))[None, None, :] * (0.25 * yy[..., None])
put("lantern_glass", 896, 704, to_img(lg))
mirror = ramp(fbm(128, 128, 2.2, 31), [(0, hexc("#7C8E92")), (1, hexc("#DDE7E4"))])
put("mirror", 1024, 704, to_img(mirror))
# checkerboard, for the café's floor and a chess-set box
cb = Image.new("RGB", (128, 128), hexc("#F3E7D6")); d = ImageDraw.Draw(cb)
for i in range(4):
    for j in range(4):
        if (i + j) % 2: d.rectangle([i * 32, j * 32, i * 32 + 31, j * 32 + 31], fill=hexc("#7A1F1B"))
put("checker", 1152, 704, cb)
# a toadstool's cap, unrolled: the top edge of the tile is the middle of the cap
mush = to_img(np.array(hexc("#B3302A"), float)[None, None, :] * (0.9 + 0.2 * fbm(256, 128, 1.4, 61)[..., None])); d = ImageDraw.Draw(mush)
mr = __import__("random").Random(7)
for _ in range(26):
    cx, cy, r = mr.randrange(256), mr.randrange(8, 120), mr.uniform(5, 13)
    for ox in (-256, 0, 256): d.ellipse([cx + ox - r, cy - r * 0.8, cx + ox + r, cy + r * 0.8], fill=hexc("#F6EEDC"))
put("band_mush", 1280, 704, mush)

# ------------------------------------------------------------------ row 3: pictures for the frames (288 x 400 each)
def fit(im, w, h, cover=True):
    r = max(w / im.width, h / im.height) if cover else min(w / im.width, h / im.height)
    im = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h)) if cover else im
def load(name): return Image.open(os.path.join(IMG, name))
PW, PH = 288, 400
def on_paper(fg, bg="#EBD9A8", scale=0.82, tint=None):
    base = to_img(ramp(fbm(PW, PH, 1.6, rnd.randrange(999)), [(0, shade(hexc(bg), 0.86)), (1, shade(hexc(bg), 1.06))]))
    fg = fit(fg.convert("RGBA"), int(PW * scale), int(PH * scale), cover=False)
    if tint:
        solid = Image.new("RGBA", fg.size, hexc(tint) + (255,)); solid.putalpha(fg.getchannel("A")); fg = solid
    base.paste(fg, ((PW - fg.width) // 2, (PH - fg.height) // 2), fg)
    return base
def sepia(im):
    g = ImageOps.grayscale(im)
    return ImageOps.colorize(g, hexc("#3A2414"), hexc("#F2E2BC"), mid=hexc("#B08A55"))
pics = []
pics.append(("pic_rabbit", on_paper(load("rabbit.webp"), "#EBD9A8", 0.9)))
pics.append(("pic_queen", on_paper(load("heart.webp"), "#F8ECE2", 0.7)))
pics.append(("pic_badge", on_paper(load("badge.webp"), "#1F4A44", 0.86, tint="#E9CF8E")))
pics.append(("pic_pancake", fit(load("pancake.webp").convert("RGB"), PW, PH)))
pics.append(("pic_door", fit(load("p-entrada.webp").convert("RGB"), PW, PH)))
m = sepia(fit(load("map.jpg").convert("RGB"), PW, PH)); d = ImageDraw.Draw(m)
d.polygon([(144, 214), (132, 196), (156, 196)], fill=hexc("#B3302A")); d.ellipse([130, 180, 146, 198], fill=hexc("#B3302A")); d.ellipse([142, 180, 158, 198], fill=hexc("#B3302A"))
d.text((20, 350), "PORTO", font=COPPER(34), fill=hexc("#5A3A1A"))
pics.append(("pic_map", m))
pics.append(("pic_menu", fit(load("menu.webp").convert("RGB"), PW, PH)))
for k, (name, im) in enumerate(pics): put(name, k * PW, 832, im)

# ------------------------------------------------------------------ row 4: clock faces, labels, cards, crockery
def clock(size, hour=6, minute=0):
    im = Image.new("RGB", (size, size), hexc("#C9A24A")); d = ImageDraw.Draw(im); c = size / 2
    d.ellipse([6, 6, size - 6, size - 6], fill=hexc("#F6EEDC"), outline=hexc("#8A6320"), width=5)
    f = BASK(int(size * 0.105), True)
    for i, num in enumerate(["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]):
        a = i / 12 * 2 * math.pi; r = c * 0.74
        t = Image.new("RGBA", (int(size * 0.3), int(size * 0.16)), (0, 0, 0, 0)); td = ImageDraw.Draw(t)
        tw = td.textlength(num, font=f); td.text(((t.width - tw) / 2, 2), num, font=f, fill=hexc("#3E2A1C") + (255,))
        t = t.rotate(-math.degrees(a), resample=Image.BICUBIC)
        im.paste(t, (int(c + math.sin(a) * r - t.width / 2), int(c - math.cos(a) * r - t.height / 2)), t)
    for i in range(60):
        a = i / 60 * 2 * math.pi; r0, r1 = c * (0.9 if i % 5 else 0.87), c * 0.94
        d.line([(c + math.sin(a) * r0, c - math.cos(a) * r0), (c + math.sin(a) * r1, c - math.cos(a) * r1)], fill=hexc("#6B4A2C"), width=3 if i % 5 == 0 else 1)
    for ang, length, wd in (((hour % 12) / 12 * 2 * math.pi + minute / 60 * math.pi / 6, 0.46, 9), (minute / 60 * 2 * math.pi, 0.68, 6)):
        d.line([(c, c), (c + math.sin(ang) * c * length, c - math.cos(ang) * c * length)], fill=hexc("#2B1D14"), width=wd)
    d.ellipse([c - 9, c - 9, c + 9, c + 9], fill=hexc("#B3302A"))
    return im
put("clock", 0, 1232, clock(384, 6, 0))                    # six o'clock: always tea-time
put("clock2", 384, 1232, clock(384, 10, 10))

def label(w, h, lines, bg="#F3E6C4", ink="#4A2A14", border=True, fnt=None, sizes=None):
    im = to_img(ramp(fbm(w, h, 1.4, rnd.randrange(999)), [(0, shade(hexc(bg), 0.9)), (1, shade(hexc(bg), 1.05))])); d = ImageDraw.Draw(im)
    if border:
        d.rectangle([5, 5, w - 6, h - 6], outline=hexc(ink), width=3); d.rectangle([11, 11, w - 12, h - 12], outline=hexc(ink), width=1)
    total = 0; fs = []
    for k, ln in enumerate(lines):
        size = (sizes[k] if sizes else int(h / (len(lines) + 1.2)))
        f = (fnt or BASK)(size) if fnt else BASK(size, True)
        while d.textlength(ln, font=f) > w - 30 and size > 8: size -= 1; f = (fnt or BASK)(size) if fnt else BASK(size, True)
        fs.append((f, size)); total += size * 1.12
    y = (h - total) / 2
    for (f, size), ln in zip(fs, lines):
        d.text(((w - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=hexc(ink)); y += size * 1.12
    return im
put("label_marmalade", 768, 1232, label(256, 192, ["MARMELADA", "de", "LARANJA"], sizes=[36, 26, 40]))
put("label_drink", 768, 1424, label(256, 128, ["BEBE-ME"], sizes=[52]))
put("label_eat", 768, 1552, label(256, 96, ["COME-ME"], bg="#F8ECE2", ink="#B3302A", sizes=[44]))
put("label_cha", 1024, 1232, label(192, 192, ["CHÁ", "das cinco"], bg="#1F5B52", ink="#E9CF8E", sizes=[70, 28]))
put("label_cafe", 1216, 1232, label(192, 192, ["CAFÉ", "100% arábica"], bg="#4A2A14", ink="#E9CF8E", sizes=[62, 22]))
put("label_acucar", 1024, 1424, label(192, 128, ["AÇÚCAR"], bg="#F8ECE2", ink="#7A1F1B", sizes=[40]))
put("label_hat", 1216, 1424, label(128, 160, ["In this", "Style", "10/6"], bg="#F6EEDC", ink="#2B1D14", border=False, sizes=[22, 26, 46]))
put("label_alice", 1024, 1552, label(192, 96, ["Alice", "in Brewland"], bg="#F0DDB3", ink="#8B5E3C", sizes=[40, 20]))

def card(suit, rank, red):
    w, h = 160, 224
    im = Image.new("RGB", (w, h), hexc("#FBF7EE")); d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, w - 4, h - 4], radius=12, outline=hexc("#C9A96A"), width=3)
    col = hexc("#B3302A") if red else hexc("#2B1D14")
    try:
        big, small = SYMBOLS(120), SYMBOLS(34)
        d.text((w / 2 - d.textlength(suit, font=big) / 2, 44), suit, font=big, fill=col)
        for (x, y) in ((12, 34), (w - 40, h - 70)): d.text((x, y), suit, font=small, fill=col)
    except Exception: pass
    f = BASK(34, True)
    d.text((14, 6), rank, font=f, fill=col); d.text((w - 14 - d.textlength(rank, font=f), h - 42), rank, font=f, fill=col)
    return im
for k, (s, r, red) in enumerate((("♥", "Q", True), ("♠", "A", False), ("♦", "K", True), ("♣", "J", False))): put(f"card{k}", 1408 + k * 160, 1232, card(s, r, red))
back = Image.new("RGB", (160, 224), hexc("#7A1F1B")); d = ImageDraw.Draw(back)
for x in range(-224, 160, 14): d.line([(x, 0), (x + 224, 224)], fill=hexc("#B3302A"), width=3); d.line([(x + 224, 0), (x, 224)], fill=hexc("#B3302A"), width=3)
d.rounded_rectangle([3, 3, 156, 220], radius=12, outline=hexc("#FBF7EE"), width=8)
put("card_back", 1408, 1456, back)

def hearts_band(w, h, bg="#F1E9DA"):
    im = Image.new("RGB", (w, h), hexc(bg)); d = ImageDraw.Draw(im)
    d.line([(0, 8), (w, 8)], fill=hexc("#C9A24A"), width=4); d.line([(0, h - 9), (w, h - 9)], fill=hexc("#C9A24A"), width=3)
    step = w // 8
    for i in range(8):
        cx, cy, r = i * step + step // 2, h // 2 + 2, h * 0.17
        d.polygon([(cx, cy + r * 1.5), (cx - r * 1.55, cy - r * 0.2), (cx + r * 1.55, cy - r * 0.2)], fill=hexc("#B3302A"))
        d.ellipse([cx - r * 1.6, cy - r * 1.3, cx, cy + r * 0.4], fill=hexc("#B3302A")); d.ellipse([cx, cy - r * 1.3, cx + r * 1.6, cy + r * 0.4], fill=hexc("#B3302A"))
        d.ellipse([i * step - 4, cy - 4, i * step + 4, cy + 4], fill=hexc("#C9A24A"))
    return im
put("band_hearts", 1568, 1456, hearts_band(480, 96))
put("band_teal", 1568, 1552, hearts_band(480, 96, "#58B7A6"))
# a door for the wall of the well, and a strip of wallpaper for the inside of cupboards
door = wood(256, 384, hexc("#8E6238"), hexc("#4A2E18"), 41, vertical=True); d = ImageDraw.Draw(door)
for x in (64, 128, 192): d.line([(x, 0), (x, 384)], fill=hexc("#2E1D10"), width=3)
for y in (60, 320): d.rectangle([0, y, 256, y + 16], fill=hexc("#2A2420")); [d.ellipse([x - 5, y + 3, x + 5, y + 13], fill=hexc("#6A625A")) for x in (20, 84, 148, 212)]
put("door", 0, 1632, door)
wp = Image.new("RGB", (256, 256), hexc("#7A1F1B")); d = ImageDraw.Draw(wp)
for i in range(-1, 5):
    for j in range(-1, 5):
        cx, cy = i * 64 + (32 if j % 2 else 0), j * 64
        d.polygon([(cx, cy - 16), (cx + 11, cy), (cx, cy + 16), (cx - 11, cy)], outline=hexc("#C9A24A"), width=2)
put("wallpaper", 256, 1632, wp)

# ------------------------------------------------------------------ finish: bleed tiles into the gaps, save
a = np.array(atlas); m = np.array(used) > 0
idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
a = a[idx[0], idx[1]]
atlas = Image.fromarray(a)
atlas.save(os.path.join(SRC, "atlas.png"))
atlas.save(os.path.join(TEX, "atlas.webp"), "WEBP", quality=86, method=6)
atlas.resize((1024, 1024), Image.LANCZOS).save(os.path.join(TEX, "atlas-1k.webp"), "WEBP", quality=84, method=6)
json.dump(regions, open(os.path.join(SRC, "atlas.json"), "w"), indent=0)

# ------------------------------------------------------------------ the earth of the walls (seamless)
E = 1024
n = 0.55 * fbm(E, E, 2.0, 51) + 0.3 * fbm(E, E, 1.2, 52) + 0.15 * fbm(E, E, 0.6, 53)
strata = 0.5 + 0.5 * np.sin((np.linspace(0, 1, E)[:, None] * 6 + fbm(E, E, 2.2, 54) * 1.4) * 2 * math.pi)
n = np.clip(0.8 * n + 0.2 * strata * n, 0, 1); n = (n - n.min()) / (n.max() - n.min())
earth = ramp(n, [(0, hexc("#2A190E")), (0.35, hexc("#5A3A20")), (0.6, hexc("#7E5733")), (0.85, hexc("#A47C4E")), (1, hexc("#C9A474"))])
peb = np.zeros((E, E))
for _ in range(260):                                        # pebbles, wrapped so the tile still repeats
    cx, cy, r = nrnd.integers(0, E), nrnd.integers(0, E), nrnd.uniform(3, 11)
    yy, xx = np.ogrid[:E, :E]
    dx = np.minimum(np.abs(xx - cx), E - np.abs(xx - cx)); dy = np.minimum(np.abs(yy - cy), E - np.abs(yy - cy))
    peb = np.maximum(peb, np.clip(1.2 - np.sqrt((dx / r) ** 2 + (dy / (r * 0.75)) ** 2), 0, 1))
earth = earth * (1 - 0.35 * (peb > 0)[..., None]) + np.array(hexc("#B9A58A"))[None, None, :] * (0.55 * peb[..., None])
earth = to_img(earth)
earth.save(os.path.join(SRC, "earth.png"))
earth.save(os.path.join(TEX, "earth.webp"), "WEBP", quality=82, method=6)
earth.resize((512, 512), Image.LANCZOS).save(os.path.join(TEX, "earth-512.webp"), "WEBP", quality=80, method=6)
for f in ("atlas.webp", "atlas-1k.webp", "earth.webp", "earth-512.webp"): print(f, os.path.getsize(os.path.join(TEX, f)) // 1024, "KB")
print(len(regions), "regions")
