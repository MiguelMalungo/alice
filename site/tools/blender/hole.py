"""The rabbit hole: two 18-unit lengths of a book-lined well, lit by lanterns, with the light baked in.

    Blender -b --factory-startup -P tools/blender/hole.py -- [--render DIR] [--export models-src/hole.glb] [--quick] [--blend FILE]

"...the sides of the well were filled with cupboards and book-shelves; here and there she saw maps and pictures
hung upon pegs. She took down a jar from one of the shelves as she passed; it was labelled ORANGE MARMALADE."

PARTS (each a separate piece of wood, glass or earth; sizes in scene units, about 8 cm each)
  the well      radius 5.0, lumpy earth with pebbles; only the bare patches are built (cases hide the rest)
  a floor       3.0 high; six floors to a length (18.0); each floor is six 60-degree sectors, laid out in PLANS
  B bookcase    shelf board 0.14 thick from r 4.15 to 4.9, back panel, uprights at both ends, a row of 8-11 books
                (0.28-0.62 thick, 1.75-2.55 tall), some leaning, with a gap for a jar, a candle, cups or flat books
  J pantry      the same case holding marmalade jars with cloth lids, tea / coffee / sugar tins, a teapot, bottles
  C cupboard    teal painted, 3.3 wide x 2.5 tall, one door ajar on plates and cups, books and a hat box on top
  K clock       a long-case clock 1.5 x 2.75 stopped at six ("it's always tea-time"), books and a jar beside it
  E earth       bare wall with two or three roots; a lantern on an iron bracket hangs here and lights the floor
  P pictures    bare wall with framed pictures on strings: the White Rabbit, the Queen's heart, the cafe's door,
                its pancakes, its menu poster, a map of Porto with a heart on Rua do Almada
  D door        a small planked door with iron bands and a brass knob, a lamp above it
  M mirror      a gilt frame with a looking-glass
  lanterns      one per floor, on a spiral, so pools of light turn round the well as you fall; a few candles on shelves
  long roots    three per length, hanging in front of the cases

Where this leaves the book: the hole is a furnished vertical well all the way (no horizontal stretch at the top),
and the pictures are the cafe's own.

Two lengths are built (a, b) and stacked a/b/a/b in the site, so each is baked with the other above and below it.
Output: models-src/hole.glb with wall_a, case_a, wall_b, case_b (case_* use the atlas, wall_* the earth tile),
and models-src/hole.json with where the lanterns are (the site hangs a glow on each).
"""
import bpy, json, math, os, random, sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import R, sub, part, dot, place, Mesh

OPT = kit.args()
QUICK = bool(OPT.get("quick"))

H, FLOORS, FH = 18.0, 6, 3.0
RW, RL, RB = 5.0, 4.15, 4.9            # earth wall, front of a shelf, back panel
RO = 5.5                               # boards and uprights run on into the earth, so no gap shows beside a bulge
SECT = 6
SA = 2 * pi / SECT
LEDGE = 0.14
UP = 0.013                             # half the angle an upright takes
PLANS = {
    "a": ["BBEBJP", "BEBBKB", "PBBEBB", "BJEBBC", "EBBPBB", "BBDBEJ"],
    "b": ["JBECBP", "BPBEJB", "EBKBBM", "BBJEPB", "CEBBJB", "BJBPEB"],
}
CASES = "BJCK"
PICS = ["pic_rabbit", "pic_queen", "pic_badge", "pic_pancake", "pic_door", "pic_map", "pic_menu"]


def earth_r(theta, z):
    """The lumpy wall: repeats exactly every H in z and round the circle, so lengths join without a step."""
    w = 2 * pi * z / H
    return RW + 0.16 * sin(3 * theta + 2 * w + 0.7) + 0.11 * sin(7 * theta - 3 * w + 2.1) + 0.07 * sin(11 * theta + 5 * w + 4.0) \
        + 0.05 * sin(17 * theta - 4 * w + 1.3)


# ---------------------------------------------------------------- small things that stand on a shelf

def book(m, rng, theta, z, t, h, d, r_spine, lean=0.0, yaw=0.0):
    tile = R("spine%d" % rng.randrange(32), 1.5)
    spine = part(tile, 0, 1, 0, 276 / 320)
    cover = part(tile, 0.25, 0.75, 290 / 320, 1.0)
    M = place(theta, r_spine + d / 2, z + h / 2 + abs(sin(lean)) * t / 2, yaw, lean)
    m.box(M, (t / 2, d / 2, h / 2), {'-y': spine, '+x': cover, '-x': cover, '+z': sub(R("pages"), 0.5, 0.9, rng)})


def flat_books(m, rng, theta, z, n=3):
    """A little stack lying on its side."""
    for k in range(n):
        t, w, d = rng.uniform(0.3, 0.5), rng.uniform(1.5, 2.0), rng.uniform(0.55, 0.7)
        tile = R("spine%d" % rng.randrange(32), 1.5)
        spine = part(tile, 0, 1, 0, 276 / 320); cover = part(tile, 0.25, 0.75, 290 / 320, 1.0)
        M = place(theta, RL + 0.5, z + t / 2, rng.uniform(-0.25, 0.25))
        m.box(M, (w / 2, d / 2, t / 2), {'-y': spine, '+z': cover, '+x': sub(R("pages"), 0.4, 0.4, rng), '-x': sub(R("pages"), 0.4, 0.4, rng)}, turn={'-y': 3})
        z += t
    return z


def jar(m, rng, theta, z, r=None, s=1.0, label="label_marmalade", glass="c_jam", lid="c_cream"):
    M = place(theta, r or RL + 0.42, z) @ Matrix.Scale(s, 4)
    prof = [(0.0, 0), (0.30, 0), (0.34, 0.07), (0.34, 0.2), (0.34, 0.62), (0.34, 0.72), (0.27, 0.82), (0.27, 0.88)]
    span = radians(52)
    lab = R(label)
    def paint(k, a0, a1):
        mid = (a0 + a1) / 2
        mid = mid - 2 * pi if mid > pi else mid
        if k == 3 and abs(mid) < span:
            b0 = a0 - 2 * pi if a0 > pi else a0
            return part(lab, (b0 + span) / (2 * span), (b0 + (a1 - a0) + span) / (2 * span))
        return dot(glass)
    m.lathe(M, prof, 14, paint)
    cloth = [(0.36, 0.74), (0.31, 0.86), (0.30, 0.9), (0.0, 0.93)]          # a cloth cap tied under the rim
    m.lathe(M, cloth, 14, lambda k, a0, a1: dot(lid))


def tin(m, rng, theta, z, label):
    w, d, h = rng.uniform(0.62, 0.74), 0.55, rng.uniform(0.8, 1.0)
    M = place(theta, RL + 0.42, z + h / 2, rng.uniform(-0.2, 0.2))
    side = dot("c_tin")
    m.box(M, (w / 2, d / 2, h / 2), {'-y': R(label), '+x': side, '-x': side, '+z': dot("c_silver")})
    m.box(M @ Matrix.Translation((0, 0, h / 2 + 0.03)), (w / 2 + 0.02, d / 2 + 0.02, 0.035), {'-y': side, '+x': side, '-x': side, '+z': dot("c_silver")})


def cup_stack(m, rng, theta, z, n=3, colour="c_teal"):
    M0 = place(theta, RL + 0.42, z)
    band = R("band_teal" if colour == "c_teal" else "band_hearts")
    for k in range(n):
        M = M0 @ Matrix.Translation((rng.uniform(-0.03, 0.03), 0, k * 0.2))
        prof = [(0.0, 0.02), (0.16, 0.0), (0.2, 0.05), (0.3, 0.26), (0.34, 0.4)]
        def paint(kk, a0, a1, band=band):
            return part(band, (a0 / (2 * pi) * 2) % 1.0, ((a0 / (2 * pi) * 2) % 1.0) + 2 / 14) if kk == 3 else dot(colour)
        m.lathe(M, prof, 14, paint)
    top = M0 @ Matrix.Translation((0, 0, (n - 1) * 0.2 + 0.36))
    m.lathe(top, [(0.0, 0.0), (0.3, 0.02)], 14, lambda k, a0, a1: dot("c_coffee"))       # coffee in the top cup


def teapot(m, rng, theta, z, colour="c_porcelain"):
    M = place(theta, RL + 0.45, z, rng.uniform(-0.5, 0.5))
    band = R("band_hearts")
    prof = [(0.0, 0.0), (0.26, 0.0), (0.42, 0.14), (0.5, 0.36), (0.46, 0.58), (0.3, 0.72), (0.2, 0.75)]
    def paint(k, a0, a1):
        return part(band, (a0 / (2 * pi) * 2) % 1.0, ((a0 / (2 * pi) * 2) % 1.0) + 2 / 16) if k == 3 else dot(colour)
    m.lathe(M, prof, 16, paint)
    m.lathe(M, [(0.22, 0.74), (0.2, 0.8), (0.08, 0.86), (0.07, 0.92), (0.0, 0.95)], 12, lambda k, a0, a1: dot("c_gold") if k >= 2 else dot(colour))
    sp = [M @ Vector(p) for p in ((0.4, 0, 0.26), (0.62, 0, 0.36), (0.72, 0, 0.56), (0.8, 0, 0.66))]
    m.tube(sp, [0.1, 0.075, 0.06, 0.05], 8, dot(colour))
    hd = [M @ Vector((-0.42 - 0.2 * sin(a), 0, 0.4 + 0.2 * cos(a))) for a in [radians(x) for x in range(-20, 201, 44)]]
    m.tube(hd, [0.045] * len(hd), 6, dot(colour))


def bottle(m, rng, theta, z, glass="c_glass_green", tag=True):
    M = place(theta, RL + 0.4, z)
    prof = [(0.0, 0.0), (0.2, 0.0), (0.22, 0.06), (0.22, 0.6), (0.09, 0.82), (0.08, 1.05), (0.1, 1.08)]
    m.lathe(M, prof, 12, lambda k, a0, a1: dot(glass))
    m.lathe(M, [(0.075, 1.06), (0.075, 1.16), (0.0, 1.17)], 8, lambda k, a0, a1: dot("c_cork"))
    if tag:                                                          # a paper tag on a string: BEBE-ME
        T = M @ Matrix.Translation((0.2, -0.24, 0.5)) @ Matrix.Rotation(radians(-12), 4, 'Y')
        m.box(T, (0.22, 0.008, 0.11), {'-y': R("label_drink"), '+y': dot("c_wax")})
        m.tube([M @ Vector((0.0, -0.09, 0.9)), M @ Vector((0.1, -0.2, 0.75)), M @ Vector((0.16, -0.24, 0.6))], [0.008] * 3, 4, dot("c_rope"), cap=False)


def candle(m, rng, theta, z, lights):
    M = place(theta, RL + 0.35, z)
    h = rng.uniform(0.35, 0.7)
    m.lathe(M, [(0.0, 0.0), (0.2, 0.0), (0.22, 0.04), (0.08, 0.07)], 10, lambda k, a0, a1: dot("c_brass"))     # a brass saucer
    m.lathe(M, [(0.075, 0.05), (0.075, 0.05 + h), (0.0, 0.06 + h)], 8, lambda k, a0, a1: dot("c_wax"))
    m.lathe(M @ Matrix.Translation((0, 0, 0.08 + h)), [(0.0, 0.0), (0.035, 0.05), (0.02, 0.12), (0.0, 0.18)], 6, lambda k, a0, a1: dot("c_flame"), emit=1.0)
    lights.append({"p": M @ Vector((0, 0, 0.2 + h)), "w": 24.0, "candle": True})


def plates(m, rng, theta, z, n=4):
    """Plates standing on edge in a rack."""
    for k in range(n):
        M = place(theta, RL + 0.5, z + 0.36, rng.uniform(-0.1, 0.1)) @ Matrix.Translation(((k - (n - 1) / 2) * 0.16, 0, 0)) @ Matrix.Rotation(radians(90 + rng.uniform(-6, 6)), 4, 'Y')
        m.lathe(M, [(0.0, 0.0), (0.2, 0.0), (0.36, 0.035), (0.36, 0.05), (0.2, 0.03), (0.0, 0.03)], 14,
                lambda kk, a0, a1: dot("c_red") if kk == 2 else dot("c_porcelain"))


def pawns(m, rng, theta, z):
    """Two or three chessmen left on a shelf."""
    for k in range(rng.randint(2, 3)):
        col = dot(rng.choice(["c_cream", "c_red", "c_black"]))
        M = place(theta + (k - 1) * 0.055, RL + 0.3 + rng.uniform(0, 0.2), z) @ Matrix.Scale(rng.uniform(0.9, 1.2), 4)
        m.lathe(M, [(0.0, 0.0), (0.17, 0.0), (0.18, 0.05), (0.09, 0.12), (0.065, 0.34), (0.12, 0.38), (0.065, 0.42), (0.11, 0.5), (0.11, 0.56), (0.0, 0.62)], 10, lambda kk, a0, a1: col)


def top_hat(m, rng, theta, z, r=None):
    """The Hatter's: felt, a wine ribbon, the price ticket still in the band."""
    M = place(theta, r or RL + 0.5, z, rng.uniform(-0.4, 0.4))
    def paint(k, a0, a1): return dot("c_ribbon") if k == 4 else dot("c_felt")
    m.lathe(M, [(0.0, 0.0), (0.66, 0.0), (0.68, 0.04), (0.42, 0.05), (0.42, 0.24), (0.4, 0.86), (0.45, 0.9), (0.0, 0.9)], 16, paint)
    T = M @ Matrix.Translation((0.2, -0.44, 0.34)) @ Matrix.Rotation(radians(-14), 4, 'Y') @ Matrix.Rotation(radians(8), 4, 'X')
    m.box(T, (0.15, 0.006, 0.19), {'-y': R("label_hat")})


def cake(m, rng, theta, z):
    """A small iced cake on a stand, with its ticket: COME-ME."""
    M = place(theta, RL + 0.42, z)
    m.lathe(M, [(0.0, 0.0), (0.2, 0.0), (0.06, 0.05), (0.06, 0.2), (0.4, 0.26), (0.4, 0.29), (0.0, 0.29)], 14, lambda k, a0, a1: dot("c_porcelain"))
    m.lathe(M, [(0.3, 0.29), (0.31, 0.5), (0.27, 0.58), (0.0, 0.6)], 14, lambda k, a0, a1: dot("c_caramel") if k == 0 else dot("c_pink"))
    for a in range(5):
        C = M @ Matrix.Translation((0.17 * cos(a * 1.257), 0.17 * sin(a * 1.257), 0.58))
        m.lathe(C, [(0.0, 0.0), (0.055, 0.03), (0.04, 0.08), (0.0, 0.1)], 6, lambda k, a0, a1: dot("c_red"))
    T = M @ Matrix.Translation((0.3, -0.36, 0.14)) @ Matrix.Rotation(radians(10), 4, 'Y') @ Matrix.Rotation(radians(-12), 4, 'X')
    m.box(T, (0.24, 0.006, 0.09), {'-y': R("label_eat")})


def leaning_card(m, rng, theta, z):
    k = rng.randrange(4)
    M = place(theta, RL + 0.5, z + 0.47, rng.uniform(-0.3, 0.3)) @ Matrix.Rotation(radians(-16), 4, 'X')
    m.box(M, (0.34, 0.008, 0.47), {'-y': R("card%d" % k), '+y': R("card_back"), '+z': dot("c_white")})


def small_thing(m, rng, theta, z, lights):
    k = rng.random()
    if k < 0.17: jar(m, rng, theta, z, s=rng.uniform(0.85, 1.05))
    elif k < 0.32: candle(m, rng, theta, z, lights)
    elif k < 0.46: cup_stack(m, rng, theta, z, rng.randint(2, 3), rng.choice(["c_teal", "c_porcelain"]))
    elif k < 0.58: flat_books(m, rng, theta, z, rng.randint(2, 3))
    elif k < 0.68: bottle(m, rng, theta, z, rng.choice(["c_glass_green", "c_jam_dark", "c_glass_clear"]))
    elif k < 0.76: teapot(m, rng, theta, z, rng.choice(["c_porcelain", "c_teal"]))
    elif k < 0.85: pawns(m, rng, theta, z)
    elif k < 0.93: leaning_card(m, rng, theta, z)
    else: cake(m, rng, theta, z)


# ---------------------------------------------------------------- the cases

def case_shell(m, rng, s, z0, cap, wood="wood_shelf"):
    """Shelf board, back panel and (when nothing stands on top) a cap for the case in sector s whose floor is at z0."""
    t0, t1 = s * SA, (s + 1) * SA
    w = R(wood)
    m.arc(t0, t1, RL, RO, z0, z0 + LEDGE, 8, top=sub(w, 1, 0.3, rng), inner=sub(w, 1, 0.08, rng))
    m.arc(t0 + UP, t1 - UP, RB - 0.04, RB, z0 + LEDGE, z0 + FH, 8, inner=sub(R("wood_dark"), 1, 0.9, rng), rows=4)
    if cap:
        m.arc(t0, t1, RL - 0.05, RO, z0 + FH - 0.02, z0 + FH + 0.1, 8, top=sub(w, 1, 0.3, rng), inner=sub(w, 1, 0.08, rng))


def upright(m, rng, theta, z0):
    w = R("wood_shelf")
    side = sub(w, 0.16, 1.0, rng)
    m.arc(theta - UP, theta + UP, RL + 0.03, RO, z0, z0 + FH, 1, inner=sub(w, 0.05, 1.0, rng), ends=side, rows=3)


def bookcase(m, rng, s, z0, lights):
    z = z0 + LEDGE
    a = (s + 1) * SA - UP - 0.012          # fill from the larger angle down (left to right, seen from the axis)
    end = s * SA + UP + 0.012
    since = rng.randint(2, 5)
    while a > end + 0.07:
        left = a - end
        if since <= 0 and left > 0.3:
            width = rng.uniform(0.2, 0.26)
            small_thing(m, rng, a - width / 2, z, lights)
            a -= width; since = rng.randint(5, 9); continue
        t = min(rng.uniform(0.28, 0.62), left * (RL + 0.4))
        if t < 0.2: break
        h = rng.uniform(1.75, 2.55)
        d = rng.uniform(0.5, 0.68)
        lean = rng.choice([0, 0, 0, 0, 0, 0, rng.uniform(-0.1, 0.1)])
        da = t / (RL + 0.45)
        book(m, rng, a - da / 2, z, t, h, d, RL + 0.1 + rng.uniform(0, 0.12), lean, rng.uniform(-0.03, 0.03))
        a -= da + (0.004 if not lean else 0.02)
        since -= 1


def pantry(m, rng, s, z0, lights):
    z = z0 + LEDGE
    a = (s + 1) * SA - UP - 0.06
    end = s * SA + UP + 0.06
    kinds = ["jar", "jar", "tin", "teapot", "bottle", "cups", "jar", "tin", "plates", "candle"]
    rng.shuffle(kinds)
    for kind in kinds:
        width = {"jar": 0.19, "tin": 0.19, "teapot": 0.3, "bottle": 0.13, "cups": 0.18, "plates": 0.2, "candle": 0.14}[kind]
        if a - width < end: break
        th = a - width / 2
        if kind == "jar": jar(m, rng, th, z, s=rng.uniform(0.9, 1.15), glass=rng.choice(["c_jam", "c_jam", "c_jam_dark", "c_caramel"]), lid=rng.choice(["c_cream", "c_red", "c_checker" if False else "c_pink"]))
        elif kind == "tin": tin(m, rng, th, z, rng.choice(["label_cha", "label_cafe", "label_acucar"]))
        elif kind == "teapot": teapot(m, rng, th, z, rng.choice(["c_porcelain", "c_teal"]))
        elif kind == "bottle": bottle(m, rng, th, z)
        elif kind == "cups": cup_stack(m, rng, th, z, 3, rng.choice(["c_teal", "c_porcelain"]))
        elif kind == "plates": plates(m, rng, th, z)
        else: candle(m, rng, th, z, lights)
        a -= width + rng.uniform(0.0, 0.03)
    # a second, narrow shelf half-way up with small jars and cups
    zz = z0 + 1.62
    m.arc(s * SA + UP, (s + 1) * SA - UP, RL + 0.25, RB, zz, zz + 0.09, 8, top=sub(R("wood_shelf"), 1, 0.2, rng), inner=sub(R("wood_shelf"), 1, 0.06, rng))
    a = (s + 1) * SA - UP - 0.08
    while a > end + 0.1:
        th = a - 0.08
        if rng.random() < 0.6: jar(m, rng, th, zz + 0.09, r=RL + 0.58, s=rng.uniform(0.6, 0.8), glass=rng.choice(["c_jam", "c_jam_dark", "c_matcha", "c_caramel"]), lid=rng.choice(["c_cream", "c_red"]))
        else: cup_stack(m, rng, th, zz + 0.09, rng.randint(1, 2), rng.choice(["c_teal", "c_porcelain"]))
        a -= rng.uniform(0.17, 0.24)


def cupboard(m, rng, s, z0, lights):
    mid = (s + 0.5) * SA
    z = z0 + LEDGE
    W, Hh, D = 3.3, 2.45, 0.74
    teal = R("wood_teal")
    M = place(mid, RL + 0.02 + D / 2, z + Hh / 2)
    wall = sub(teal, 0.3, 1.0, rng)
    m.box(M, (W / 2, D / 2, Hh / 2), {'+x': wall, '-x': wall, '+z': sub(teal, 1, 0.3, rng)}, turn={'+x': 1, '-x': 1})
    # inside: wallpaper at the back, a shelf, the frame round the opening
    m.box(M @ Matrix.Translation((W / 4, D / 2 - 0.06, 0)), (W / 4 - 0.06, 0.01, Hh / 2 - 0.08), {'-y': R("wallpaper")})
    m.box(M @ Matrix.Translation((W / 4, 0.05, 0.0)), (W / 4 - 0.06, D / 2 - 0.1, 0.035), {'-y': dot("c_wood_board"), '+z': sub(R("wood_shelf"), 0.4, 0.2, rng)})
    m.box(M @ Matrix.Translation((W / 4, 0.05, -Hh / 2 + 0.06)), (W / 4 - 0.06, D / 2 - 0.1, 0.03), {'+z': sub(R("wood_shelf"), 0.4, 0.2, rng)})
    for dx in (0.06, W / 2 - 0.06):                                    # stiles of the open half
        m.box(M @ Matrix.Translation((dx, -D / 2 + 0.03, 0)), (0.06, 0.03, Hh / 2), {'-y': sub(teal, 0.05, 1, rng), '+x': sub(teal, 0.05, 1, rng), '-x': sub(teal, 0.05, 1, rng)})
    for dz in (-Hh / 2 + 0.06, Hh / 2 - 0.06):                        # rails
        m.box(M @ Matrix.Translation((W / 4, -D / 2 + 0.03, dz)), (W / 4, 0.03, 0.06), {'-y': sub(teal, 0.5, 0.06, rng), '+z': sub(teal, 0.5, 0.06, rng)})
    # the closed door (left half) and the one standing open (hinged on the right)
    panel = sub(teal, 0.5, 1.0, rng)
    m.box(M @ Matrix.Translation((-W / 4, -D / 2 - 0.02, 0)), (W / 4 - 0.02, 0.03, Hh / 2 - 0.03), {'-y': panel, '+x': panel, '-x': panel, '+z': panel})
    m.lathe(M @ Matrix.Translation((-0.14, -D / 2 - 0.05, 0)) @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, 0.0), (0.06, 0.0), (0.07, 0.05), (0.0, 0.09)], 8, lambda k, a0, a1: dot("c_brass"))
    Dm = M @ Matrix.Translation((W / 2 - 0.02, -D / 2 - 0.02, 0)) @ Matrix.Rotation(radians(-112), 4, 'Z') @ Matrix.Translation((W / 4 - 0.02, 0, 0))
    m.box(Dm, (W / 4 - 0.02, 0.03, Hh / 2 - 0.03), {'-y': panel, '+y': sub(teal, 0.5, 1.0, rng), '+x': panel, '-x': panel, '+z': panel})
    # crockery inside
    for k, dx in enumerate((W / 4 - 0.45, W / 4 + 0.05, W / 4 + 0.5)):
        Mi = M @ Matrix.Translation((dx, 0.0, 0.035))
        prof = [(0.0, 0.02), (0.16, 0.0), (0.2, 0.05), (0.3, 0.26), (0.34, 0.4)]
        col = ["c_teal", "c_porcelain", "c_teal"][k]
        for q in range(2 if k != 1 else 3):
            m.lathe(Mi @ Matrix.Translation((0, 0, q * 0.2)), prof, 12, lambda kk, a0, a1, col=col: dot(col))
    for q in range(5):                                               # a pile of plates below
        m.lathe(M @ Matrix.Translation((W / 4, 0.0, -Hh / 2 + 0.1 + q * 0.05)), [(0.0, 0.0), (0.3, 0.0), (0.46, 0.05), (0.0, 0.04)], 14, lambda kk, a0, a1: dot("c_porcelain") if kk else dot("c_red"))
    # on top: flat books, a hat box
    top = z + Hh
    flat_books(m, rng, mid + 0.14, top, 3)
    Hb = place(mid - 0.16, RL + 0.45, top)
    m.lathe(Hb, [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (0.54, 0.5), (0.54, 0.62), (0.0, 0.64)], 16, lambda k, a0, a1: dot("c_red") if k < 3 else dot("c_ribbon"))


def long_clock(m, rng, s, z0, lights):
    mid = (s + 0.5) * SA
    z = z0 + LEDGE
    dark = R("wood_dark")
    W, D = 1.5, 0.7
    M = place(mid, RL + 0.05 + D / 2, z)
    def slab(dz, hw, hh, hd, faces=('-y', '+x', '-x', '+z')):
        mm = M @ Matrix.Translation((0, 0, dz + hh))
        m.box(mm, (hw, hd, hh), {k: sub(dark, 0.3 if k in ('+x', '-x') else 0.5, 0.9, rng) for k in faces}, turn={'+x': 1, '-x': 1, '-y': 1})
    slab(0.0, W / 2 + 0.08, 0.2, D / 2 + 0.04)                        # plinth
    slab(0.4, W / 2 - 0.16, 0.62, D / 2 - 0.06)                       # trunk
    slab(1.64, W / 2, 0.52, D / 2)                                    # hood
    slab(2.68, W / 2 + 0.07, 0.035, D / 2 + 0.05)                     # cornice
    face = M @ Matrix.Translation((0, -D / 2 - 0.012, 2.16))
    m.lathe(face @ Matrix.Rotation(radians(90), 4, 'X'), [(0.47, 0.0), (0.5, 0.03), (0.44, 0.06)], 20, lambda k, a0, a1: dot("c_brass"))
    m.lathe(face @ Matrix.Translation((0, -0.02, 0)) @ Matrix.Rotation(radians(90), 4, 'X'), [(0.45, 0.0), (0.45, 0.004)], 20, lambda k, a0, a1: None, cap_top=R("clock", 8))
    win = M @ Matrix.Translation((0, -D / 2 + 0.058, 1.02))                # the pendulum window
    m.box(win, (0.28, 0.004, 0.46), {'-y': dot("c_black")})
    m.tube([win @ Vector((0, -0.02, 0.42)), win @ Vector((0.08, -0.02, -0.2))], [0.014, 0.014], 5, dot("c_brass"), cap=False)
    m.lathe(win @ Matrix.Translation((0.1, -0.03, -0.26)) @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, 0.0), (0.13, 0.0), (0.13, 0.02), (0.0, 0.025)], 12, lambda k, a0, a1: dot("c_gold"))
    # company on either side
    zl = flat_books(m, rng, mid + 0.34, z, 3)
    jar(m, rng, mid + 0.34, zl)
    a = mid - 0.22
    for _ in range(3):
        t = rng.uniform(0.3, 0.5); book(m, rng, a, z, t, rng.uniform(1.8, 2.4), 0.6, RL + 0.14, 0)
        a -= t / (RL + 0.45) + 0.004
    candle(m, rng, a - 0.07, z, lights)


# ---------------------------------------------------------------- things on the bare earth

def frame(m, rng, theta, z, w, h, pic, gilt=True, roll=0.0):
    """A framed picture hanging on a string from a peg."""
    r = RW - 0.34
    M = place(theta, r, z) @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(radians(-5), 4, 'X')
    col = dot("c_gold") if gilt else None
    wd = R("wood_dark")
    bw = 0.13
    def bar(dx, dz, hw, hh):
        faces = {k: (col or sub(wd, 0.3, 0.1, rng)) for k in ('-y', '+x', '-x', '+z')}
        m.box(M @ Matrix.Translation((dx, -0.02, dz)), (hw, 0.07, hh), faces)
    bar(0, h / 2 + bw / 2, w / 2 + bw, bw / 2); bar(0, -h / 2 - bw / 2, w / 2 + bw, bw / 2)
    bar(-w / 2 - bw / 2, 0, bw / 2, h / 2); bar(w / 2 + bw / 2, 0, bw / 2, h / 2)
    m.box(M @ Matrix.Translation((0, 0.02, 0)), (w / 2, 0.004, h / 2), {'-y': R(pic)})
    peg = M @ Vector((0, 0.06, h / 2 + bw + 0.42))
    m.tube([M @ Vector((-w / 2, 0.02, h / 2 + bw)), peg, M @ Vector((w / 2, 0.02, h / 2 + bw))], [0.012] * 3, 4, dot("c_rope"), cap=False)
    m.lathe(Matrix.Translation(peg) @ place(theta, 0, 0).to_3x3().to_4x4() @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, -0.05), (0.045, -0.05), (0.03, 0.1), (0.0, 0.1)], 6, lambda k, a0, a1: dot("c_iron"))


def lantern(m, rng, theta, z, lights, lamps, power=170.0):
    """An iron lantern on a bracket: four glass panes that glow, a little roof, a ring."""
    r = RL - 0.25
    M = place(theta, r, z)
    iron = dot("c_iron")
    wall = place(theta, RW - 0.1, z + 0.75)
    m.tube([wall @ Vector((0, 0, 0)), wall @ Vector((0, -0.45, 0.1)), M @ Vector((0, 0, 0.72)), M @ Vector((0, 0, 0.5))], [0.05, 0.045, 0.04, 0.03], 6, iron, cap=False)
    m.tube([wall @ Vector((0, 0, -0.55)), wall @ Vector((0, -0.35, -0.2)), wall @ Vector((0, -0.5, 0.08))], [0.03, 0.03, 0.03], 5, iron, cap=False)   # the scroll under the arm
    hw, hh = 0.2, 0.3
    glass = R("lantern_glass")
    for key in ('-y', '+y', '+x', '-x'):
        m.box(M, (hw, hw, hh), {key: glass}, emit=1.0)
    for dx in (-hw, hw):
        for dy in (-hw, hw):
            m.box(M @ Matrix.Translation((dx, dy, 0)), (0.022, 0.022, hh + 0.02), {'-y': iron, '+y': iron, '+x': iron, '-x': iron})
    m.lathe(M @ Matrix.Translation((0, 0, hh)) @ Matrix.Rotation(radians(45), 4, 'Z'), [(0.34, 0.0), (0.3, 0.05), (0.07, 0.24), (0.0, 0.27)], 4, lambda k, a0, a1: iron, cap_bottom=iron)
    m.lathe(M @ Matrix.Translation((0, 0, -hh - 0.05)) @ Matrix.Rotation(radians(45), 4, 'Z'), [(0.0, -0.06), (0.14, 0.0), (0.3, 0.05)], 4, lambda k, a0, a1: iron)
    p = M @ Vector((0, 0, 0))
    lights.append({"p": p, "w": power})
    lamps.append([round(p.x, 3), round(p.y, 3), round(p.z, 3)])


def roots(m, rng, s, z0, n=3, hang=False):
    bark = R("bark")
    t0 = s * SA
    for _ in range(n):
        th = t0 + rng.uniform(0.12, SA - 0.12)
        z = z0 + FH + rng.uniform(0.0, 0.4)
        rad = rng.uniform(0.13, 0.24)
        pts, rr = [], []
        drift = rng.uniform(-0.05, 0.05)
        steps = 12
        for k in range(steps + 1):
            f = k / steps
            zz = z - f * (FH + rng.uniform(0.2, 0.6))
            th += drift + rng.uniform(-0.035, 0.035)
            out = earth_r(th, zz) - 0.1 - 0.22 * sin(f * pi) * rng.uniform(0.6, 1.0)
            pts.append(Vector((out * cos(th), out * sin(th), zz)))
            rr.append(rad * (1 - 0.6 * f))
        m.tube(pts, rr, 6, part(bark, 0, 1, 0, 0.5))
        if rng.random() < 0.7:                                        # a side shoot
            k = rng.randint(3, 7); p0 = pts[k]; th2 = math.atan2(p0.y, p0.x); z2 = p0.z
            sp, sr = [p0], [rr[k] * 0.6]
            d = rng.choice([-1, 1]) * rng.uniform(0.04, 0.08)
            for q in range(1, 6):
                th2 += d; z2 -= rng.uniform(0.1, 0.3)
                out = earth_r(th2, z2) - 0.08
                sp.append(Vector((out * cos(th2), out * sin(th2), z2))); sr.append(rr[k] * 0.6 * (1 - q / 6.5))
            m.tube(sp, sr, 5, part(bark, 0, 1, 0.5, 1.0))


def hanging_root(m, rng, theta, z_top, length):
    """A long root that has come away from the wall and hangs in front of the shelves."""
    bark = R("bark")
    pts, rr = [], []
    steps = 14
    for k in range(steps + 1):
        f = k / steps
        r = RW - 0.15 - (RW - RL + 0.35) * min(1.0, f * 2.2) + 0.12 * sin(f * 9 + theta * 5)
        th = theta + 0.05 * sin(f * 7 + theta * 3)
        pts.append(Vector((r * cos(th), r * sin(th), z_top - f * length)))
        rr.append(0.17 * (1 - f) + 0.02)
    m.tube(pts, rr, 6, part(bark, 0, 1, 0, 0.5))


def mushrooms(m, rng, s, z0, n=3):
    """Toadstools growing out of the earth, their caps turned to the light."""
    band = R("band_mush")
    for _ in range(n):
        th = s * SA + rng.uniform(0.14, SA - 0.14)
        z = z0 + rng.uniform(0.2, FH - 0.9)
        size = rng.uniform(0.75, 1.5)
        r0 = earth_r(th, z) - 0.03
        base = Vector((r0 * cos(th), r0 * sin(th), z)); inward = -Vector((cos(th), sin(th), 0))
        reach, rise = rng.uniform(0.3, 0.5) * size, rng.uniform(0.3, 0.5) * size
        pts = [base, base + inward * reach * 0.7 + Vector((0, 0, rise * 0.2)), base + inward * reach + Vector((0, 0, rise))]
        m.tube(pts, [0.085 * size, 0.07 * size, 0.06 * size], 6, dot("c_cream"), cap=False)
        M = Matrix.Translation(pts[-1]) @ place(th, 0, 0).to_3x3().to_4x4() @ Matrix.Rotation(radians(rng.uniform(-20, 20)), 4, 'Y') \
            @ Matrix.Rotation(radians(rng.uniform(12, 34)), 4, 'X') @ Matrix.Scale(size, 4)
        prof = [(0.33, -0.03), (0.36, 0.03), (0.3, 0.13), (0.17, 0.21), (0.0, 0.24)]
        def paint(k, a0, a1): return part(band, a0 / (2 * pi), a1 / (2 * pi), k / 4, (k + 1) / 4)
        m.lathe(M, prof, 12, paint)


def hanging_key(m, rng, theta, z, r=None):
    """The little golden key, on a ribbon from a nail."""
    r = r or RW - 0.42
    M = place(theta, r, z) @ Matrix.Rotation(rng.uniform(-0.12, 0.12), 4, 'Y')
    gold = dot("c_gold")
    ring = [M @ Vector((0.17 * sin(a), 0, -0.17 * cos(a))) for a in [radians(x) for x in range(0, 361, 40)]]
    m.tube(ring, [0.04] * len(ring), 5, gold, cap=False)
    m.tube([M @ Vector((0, 0, -0.17)), M @ Vector((0, 0, -0.95))], [0.04, 0.035], 6, gold)
    for dz, w in ((-0.9, 0.16), (-0.76, 0.12)):
        m.box(M @ Matrix.Translation((w / 2, 0, dz)), (w / 2, 0.025, 0.045), {'-y': gold, '+x': gold, '+z': gold})
    m.lathe(M @ Matrix.Translation((0, 0, -0.3)), [(0.055, 0.0), (0.07, 0.03), (0.055, 0.06)], 6, lambda k, a0, a1: gold)
    nail = M @ Vector((0, 0.1, 0.62))
    m.tube([M @ Vector((0, 0, 0.16)), M @ Vector((0.03, 0.02, 0.4)), nail], [0.018] * 3, 4, dot("c_ribbon"), cap=False)
    m.lathe(Matrix.Translation(nail) @ place(theta, 0, 0).to_3x3().to_4x4() @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, -0.06), (0.05, -0.06), (0.03, 0.1)], 6, lambda k, a0, a1: dot("c_iron"))


def pinned_card(m, rng, theta, z):
    M = place(theta, earth_r(theta, z) - 0.2, z) @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, 'Y') @ Matrix.Rotation(radians(-8), 4, 'X')
    m.box(M, (0.33, 0.006, 0.46), {'-y': R("card%d" % rng.randrange(4)), '+z': dot("c_white")})
    m.lathe(M @ Matrix.Translation((0, -0.01, 0.36)) @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, 0.0), (0.05, 0.0), (0.035, 0.05), (0.0, 0.06)], 6, lambda k, a0, a1: dot("c_red"))


def pocket_watch(m, rng, theta, z):
    """The White Rabbit's watch, hanging by its chain."""
    r = RW - 0.5
    M = place(theta, r, z) @ Matrix.Rotation(rng.uniform(-0.15, 0.15), 4, 'Y')
    gold = dot("c_gold")
    F = M @ Matrix.Rotation(radians(90), 4, 'X')
    m.lathe(F, [(0.0, -0.07), (0.4, -0.07), (0.46, -0.02), (0.46, 0.03), (0.41, 0.06)], 18, lambda k, a0, a1: gold)
    m.lathe(F @ Matrix.Translation((0, 0, 0.06)), [(0.41, 0.0), (0.41, 0.003)], 18, lambda k, a0, a1: None, cap_top=R("clock2", 8))
    m.lathe(M @ Matrix.Translation((0, 0, 0.44)), [(0.06, 0.0), (0.075, 0.05), (0.05, 0.1), (0.0, 0.11)], 6, lambda k, a0, a1: gold)
    ring = [M @ Vector((0.1 * sin(a), 0, 0.62 - 0.1 * cos(a))) for a in [radians(x) for x in range(0, 361, 60)]]
    m.tube(ring, [0.02] * len(ring), 4, gold, cap=False)
    nail = M @ Vector((0.35, 0.16, 1.5))
    chain = [M @ Vector((0, 0, 0.72)), M @ Vector((0.08, 0.02, 1.0)), M @ Vector((0.24, 0.08, 1.3)), nail]
    m.tube(chain, [0.022] * 4, 4, gold, cap=False)
    m.lathe(Matrix.Translation(nail) @ place(theta, 0, 0).to_3x3().to_4x4() @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, -0.06), (0.05, -0.06), (0.03, 0.12)], 6, lambda k, a0, a1: dot("c_iron"))


def little_door(m, rng, s, z0, lights, lamps):
    mid = (s + 0.5) * SA
    r = RW - 0.42
    W, Hh = 1.9, 2.5
    M = place(mid, r, z0 + 0.12 + Hh / 2)
    m.box(M, (W / 2, 0.06, Hh / 2), {'-y': R("door"), '+x': dot("c_wood_board"), '-x': dot("c_wood_board"), '+z': dot("c_wood_board")})
    st = R("wood_dark")
    for dx in (-W / 2 - 0.12, W / 2 + 0.12):
        m.box(M @ Matrix.Translation((dx, -0.05, 0.06)), (0.12, 0.16, Hh / 2 + 0.06), {k: sub(st, 0.1, 1, rng) for k in ('-y', '+x', '-x', '+z')})
    m.box(M @ Matrix.Translation((0, -0.05, Hh / 2 + 0.24)), (W / 2 + 0.3, 0.18, 0.12), {k: sub(st, 0.6, 0.12, rng) for k in ('-y', '+x', '-x', '+z')})
    m.box(M @ Matrix.Translation((0, -0.2, -Hh / 2 - 0.06)), (W / 2 + 0.34, 0.4, 0.07), {k: sub(st, 0.6, 0.2, rng) for k in ('-y', '+x', '-x', '+z')})   # the step
    m.lathe(M @ Matrix.Translation((W / 2 - 0.28, -0.07, -0.05)) @ Matrix.Rotation(radians(90), 4, 'X'), [(0.0, 0.0), (0.05, 0.0), (0.1, 0.07), (0.07, 0.14), (0.0, 0.16)], 10, lambda k, a0, a1: dot("c_brass"))
    m.box(M @ Matrix.Translation((W / 2 - 0.28, -0.065, -0.4)), (0.035, 0.004, 0.07), {'-y': dot("c_black")})          # keyhole
    lantern(m, rng, mid, z0 + FH - 0.75, lights, lamps, power=110.0)


def mirror(m, rng, s, z0):
    mid = (s + 0.5) * SA
    frame(m, rng, mid, z0 + 1.45, 1.5, 2.0, "mirror", gilt=True, roll=rng.uniform(-0.04, 0.04))


# ---------------------------------------------------------------- one length of the well

def build(name, seed, z_off):
    rng = random.Random(seed)
    plan = PLANS[name]
    m = Mesh()
    lights, lamps = [], []
    pics = PICS[:]
    rng.shuffle(pics)
    is_case = lambda f, s: plan[f % FLOORS][s % SECT] in CASES
    for f in range(FLOORS):
        z0 = -(f + 1) * FH
        above = PLANS[name][f - 1] if f > 0 else PLANS["b" if name == "a" else "a"][-1]      # what stands over this floor
        for s in range(SECT):
            t = plan[f][s]
            mid = (s + 0.5) * SA
            if t in CASES:
                case_shell(m, rng, s, z0, cap=above[s] not in CASES, wood="wood_shelf")
                for edge in (s, s + 1):
                    # one upright per boundary: built by the case on its larger-angle side, or by this one if its neighbour is bare
                    if edge == s + 1 or not is_case(f, s - 1): upright(m, rng, edge * SA, z0)
                if t == "B": bookcase(m, rng, s, z0, lights)
                elif t == "J": pantry(m, rng, s, z0, lights)
                elif t == "C": cupboard(m, rng, s, z0, lights)
                elif t == "K": long_clock(m, rng, s, z0, lights)
                if above[s] not in CASES and rng.random() < 0.75:                 # something left on top of the case
                    th = mid + rng.uniform(-0.25, 0.25)
                    k = rng.random()
                    if k < 0.45: flat_books(m, rng, th, z0 + FH + 0.1, rng.randint(2, 4))
                    elif k < 0.7: top_hat(m, rng, th, z0 + FH + 0.1)
                    elif k < 0.85: cup_stack(m, rng, th, z0 + FH + 0.1, 2)
                    else: cake(m, rng, th, z0 + FH + 0.1)
            elif t == "E":
                roots(m, rng, s, z0, rng.randint(2, 3))
                lantern(m, rng, mid + rng.uniform(-0.12, 0.12), z0 + FH * 0.55, lights, lamps)
                side = rng.choice([-1, 1])
                k = rng.random()
                if k < 0.4: frame(m, rng, mid + side * 0.3, z0 + 0.95, 0.8, 1.05, pics[(f + s) % len(pics)], gilt=rng.random() < 0.5, roll=rng.uniform(-0.09, 0.09))
                elif k < 0.7: pocket_watch(m, rng, mid + side * 0.3, z0 + 1.0)
                else: hanging_key(m, rng, mid + side * 0.3, z0 + 1.6)
                mushrooms(m, rng, s, z0, rng.randint(2, 4))
                if rng.random() < 0.5: pinned_card(m, rng, mid - side * rng.uniform(0.25, 0.36), z0 + rng.uniform(1.5, 2.3))
            elif t == "P":
                roots(m, rng, s, z0, 1)
                frame(m, rng, mid + 0.22, z0 + 1.55, 1.3, 1.75, pics[(f * 2 + s) % len(pics)], gilt=True, roll=rng.uniform(-0.06, 0.06))
                frame(m, rng, mid - 0.3, z0 + 1.9, 0.85, 1.1, pics[(f * 2 + s + 3) % len(pics)], gilt=False, roll=rng.uniform(-0.1, 0.1))
                if rng.random() < 0.6: pinned_card(m, rng, mid - 0.3, z0 + 0.7)
                mushrooms(m, rng, s, z0, rng.randint(1, 2))
            elif t == "D":
                little_door(m, rng, s, z0, lights, lamps)
                roots(m, rng, s, z0, 1)
                hanging_key(m, rng, mid + 0.36, z0 + 1.9)
            elif t == "M":
                mirror(m, rng, s, z0)
                roots(m, rng, s, z0, 2)
                mushrooms(m, rng, s, z0, 2)
    for k in range(3):                                                 # long roots hanging in front of the cases
        f = rng.randrange(FLOORS); s = rng.randrange(SECT)
        hanging_root(m, rng, s * SA + rng.uniform(-0.05, 0.05), -f * FH + 0.3, rng.uniform(3.5, 6.0))
    for v in m.bm.verts: v.co.z += z_off
    for L in lights: L["p"] = L["p"] + Vector((0, 0, z_off))
    case = m.to_object("case_" + name, MATS["atlas"])

    # the bare earth: only where no case stands in front of it
    w = Mesh()
    NA, NZ = 96, 72
    per = NA // SECT
    for iz in range(NZ):
        za, zb = -H * iz / NZ, -H * (iz + 1) / NZ
        f = min(FLOORS - 1, int(iz * FLOORS / NZ))
        for ia in range(NA):
            s = ia // per
            if plan[f][s] in CASES: continue
            ta, tb = 2 * pi * ia / NA, 2 * pi * (ia + 1) / NA
            def P(t, z): r = earth_r(t, z); return Vector((r * cos(t), r * sin(t), z + z_off))
            ua, ub = 4 * ia / NA, 4 * (ia + 1) / NA
            va, vb = 2 * (1 - iz / NZ), 2 * (1 - (iz + 1) / NZ)
            # inward-facing: seen from the axis, larger angles are to the left
            w.face([P(tb, zb), P(ta, zb), P(ta, za), P(tb, za)], (0, 0, 1, 1), uvs=[(ub, vb), (ua, vb), (ua, va), (ub, va)])
    wall = w.to_object("wall_" + name, MATS["earth"], smooth=True)
    return case, wall, lights, lamps


MATS = {}

def main():
    kit.reset()
    scn = kit.cycles(48 if QUICK else 160)
    MATS["atlas"], _ = kit.image_material("atlas", os.path.join(kit.SRC, "atlas.png"), 0.7, emit_layer="emit")
    MATS["earth"], _ = kit.image_material("earth", os.path.join(kit.SRC, "earth.png"), 0.95)
    world = bpy.data.worlds.new("dark"); world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.035, 0.05, 1)      # a breath of cool sky from far above
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    scn.world = world

    case_a, wall_a, lights_a, lamps_a = build("a", 1865, 0.0)
    case_b, wall_b, lights_b, lamps_b = build("b", 1871, -H)
    # the stack repeats a/b/a/b: put a copy of b above a, and of a below b, so each is lit and shadowed by its real neighbours
    def ghost(ob, dz):
        g = bpy.data.objects.new(ob.name + "_ghost", ob.data); g.location.z = dz; scn.collection.objects.link(g); return g
    ghosts = [ghost(case_b, 2 * H), ghost(wall_b, 2 * H), ghost(case_a, -2 * H), ghost(wall_a, -2 * H)]
    def lamp(L, dz=0.0):
        candle = L.get("candle")
        kit.point_light(L["p"] + Vector((0, 0, dz)), L["w"], (1.0, 0.72, 0.42) if candle else (1.0, 0.66, 0.36), 0.05 if candle else 0.14,
                        'Quadratic' if candle else 'Linear')
    for L in lights_a: lamp(L); lamp(L, -2 * H)
    for L in lights_b: lamp(L); lamp(L, 2 * H)
    fill = float(OPT.get("fill", 3.5))
    z = H * 1.5
    while z > -3.5 * H:                                               # moonlight that followed you down: cool, soft, from the axis
        kit.point_light((0, 0, z), fill, (0.42, 0.56, 1.0), 1.2, 'Linear'); z -= 2.0

    tris = lambda ob: sum(len(p.vertices) - 2 for p in ob.data.polygons)
    for ob in (case_a, wall_a, case_b, wall_b): print("BUILT", ob.name, tris(ob), "triangles")

    views = {
        "down": dict(cam_loc=(0.4, 0.2, -0.5), look_at=(0.0, 0.0, -30), fov=72, size=(1120, 700)),
        "down2": dict(cam_loc=(-0.3, 0.3, -19.0), look_at=(0.0, 0.0, -50), fov=72, size=(1120, 700)),
        "phone": dict(cam_loc=(0.2, 0.3, -7.0), look_at=(0.0, 0.0, -40), fov=96, size=(470, 1000)),
        "side": dict(cam_loc=(0.0, 0.0, -4.5), look_at=(4.2, 2.4, -5.6), fov=64, size=(1120, 700)),
        "side2": dict(cam_loc=(0.0, 0.0, -22.5), look_at=(-3.0, 4.0, -23.4), fov=64, size=(1120, 700)),
    }
    if OPT.get("render"):
        out = OPT["render"]; os.makedirs(out, exist_ok=True)
        for name, v in views.items():
            kit.render(os.path.join(out, "lit-%s.jpg" % name), samples=32 if QUICK else 72, exposure=1.0, **v)

    if OPT.get("export"):
        stats = {}
        for ob in (case_a, wall_a, case_b, wall_b):
            mean, p50, p99 = kit.bake_light(ob, samples=48 if QUICK else 192, exposure=float(OPT.get("exposure", 0.7)), emit_value=float(OPT.get("emit", 1.0)))
            stats[ob.name] = {"tris": tris(ob), "light_mean": round(mean, 3), "light_median": round(p50, 3), "light_p99": round(p99, 3)}
            print("BAKED", ob.name, stats[ob.name])
        if OPT.get("check"):                                          # the baked result, drawn the way the site draws it
            out = OPT["check"]; os.makedirs(out, exist_ok=True)
            dens = float(OPT.get("fog", 0.022))
            for ob, mat in ((case_a, "atlas"), (case_b, "atlas"), (wall_a, "earth"), (wall_b, "earth")):
                ob.data.materials[0] = kit.baked_material("baked_" + mat, os.path.join(kit.SRC, mat + ".png"), density=dens)
            scn.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.008, 0.006, 1)
            scn.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
            for name, v in views.items():
                kit.render(os.path.join(out, "baked-%s.jpg" % name), samples=12, exposure=0.0, **v)
        for g in ghosts: bpy.data.objects.remove(g)
        for ob in (case_b, wall_b):                                   # both lengths are exported with their top at z = 0
            for v in ob.data.vertices: v.co.z += H
        kit.export_glb(OPT["export"], [case_a, wall_a, case_b, wall_b])
        flames = lambda lights, dz: [[round(L["p"].x, 3), round(L["p"].y, 3), round(L["p"].z + dz - 0.06, 3)] for L in lights if L.get("candle")]
        info = {"height": H, "radius": RW, "range": kit.RANGE, "lamps": {"a": lamps_a, "b": [[x, y, round(z + H, 3)] for x, y, z in lamps_b]},
                "candles": {"a": flames(lights_a, 0.0), "b": flames(lights_b, H)}, "stats": stats}
        json.dump(info, open(os.path.splitext(OPT["export"])[0] + ".json", "w"), indent=1)
    if OPT.get("blend"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OPT["blend"]))

main()
