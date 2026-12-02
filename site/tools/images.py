"""Smaller copies of the photographs, and the markup that lets each screen take the one it needs.

    python3 tools/images.py

For every photograph in index.html that is drawn much smaller than its file, this writes a narrower copy next to
it (name-640.webp or name-960.webp) and gives the <img> a srcset and sizes, so a phone fetches about a third of
the bytes. It also paints each lazy image's average colour behind it, so a slow connection shows a tone where the
picture will be instead of an empty frame. Safe to run again: it only adds what is missing.
"""
import os, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
IMG = os.path.join(SITE, "public", "img")
HTML = os.path.join(SITE, "index.html")

# how wide each kind of picture is drawn: (phone, desktop) in CSS pixels, and the copy that covers both at 2-3x
STRIP = ("(max-width: 640px) 194px, 253px", 640)
CARD = ("(max-width: 640px) 160px, 270px", 640)
LANTERN = ("(max-width: 640px) 80vw, 482px", 960)
ONE = {                                              # single pictures, measured in the page
    "p-logo-parede": ("(max-width: 640px) 235px, 314px", 640),
    "p-barista": ("(max-width: 640px) 195px, 282px", 640),
    "p-sala": ("(max-width: 640px) 151px, 267px", 640),
    "p-entrada": ("(max-width: 640px) 148px, 224px", 640),
    "lantern/l-08": ("(max-width: 640px) 152px, 269px", 640),
    "lantern/l-07": ("(max-width: 640px) 278px, 358px", 960),
    "lantern/l-03": ("(max-width: 640px) 272px, 481px", 960),
    "p-cave": ("(max-width: 640px) 281px, 498px", 960),
    "p-maquina": ("100vw", 960),
}

def variant(name, width):
    """Write name-<width>.webp once; returns its path relative to /img/ and the original's width."""
    src = os.path.join(IMG, name + ".webp")
    im = Image.open(src)
    out = os.path.join(IMG, f"{name}-{width}.webp")
    if im.width <= width * 1.15: return None, im.width
    if not os.path.exists(out):
        im.convert("RGB").resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(out, "WEBP", quality=78, method=6)
    return f"{name}-{width}.webp", im.width

def tone(name):
    im = Image.open(os.path.join(IMG, name + ".webp")).convert("RGB").resize((1, 1), Image.BOX)
    return "#%02x%02x%02x" % im.getpixel((0, 0))

html = open(HTML).read()
kinds = {}                                           # image name -> (sizes, width)
for m in re.finditer(r'<div class="strip"[\s\S]*?<p class="strip__hint"', html):
    for n in re.findall(r'src="/img/([^"]+)\.webp"', m.group(0)): kinds[n] = STRIP
for n in re.findall(r'<span class="mcard__face mcard__back"><img src="/img/([^"]+)\.webp"', html): kinds[n] = CARD
for m in re.finditer(r'id="lantern"[\s\S]*?id="crank"', html):
    for n in re.findall(r'src="/img/([^"]+)\.webp"', m.group(0)): kinds.setdefault(n, LANTERN)
kinds.update(ONE)

saved = 0
def rewrite(tag):
    global saved
    m = re.search(r'src="/img/([^"]+)\.webp"', tag.group(0))
    t = tag.group(0)
    if not m or m.group(1) not in kinds: return t
    name = m.group(1); sizes, width = kinds[name]
    small, full = variant(name, width)
    if small and "srcset=" not in t:
        t = t.replace(m.group(0), f'{m.group(0)} srcset="/img/{small} {width}w, /img/{name}.webp {full}w" sizes="{sizes}"')
        saved += os.path.getsize(os.path.join(IMG, name + ".webp")) - os.path.getsize(os.path.join(IMG, small))
    if 'loading="lazy"' in t and "style=" not in t:
        t = t.replace("<img ", f'<img style="background-color:{tone(name)}" ', 1)
    return t
html = re.sub(r"<img [^>]*>", rewrite, html)
open(HTML, "w").write(html)
print(len(kinds), "pictures;", html.count("srcset="), "with a srcset; a phone saves about", saved // 1024, "KB over the whole page")
