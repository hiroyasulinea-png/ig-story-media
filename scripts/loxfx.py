"""Shared LOX-style text / ornament effects and the video compositor."""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops

S = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 1080, 1920, 24, 10.0
F800 = f"{S}/fonts/mincho800.ttf"
F700 = f"{S}/fonts/mincho700.ttf"
FCIN = f"{S}/fonts/cinzel700.ttf"

def font(p, s):
    return ImageFont.truetype(p, s, layout_engine=ImageFont.Layout.RAQM)

# ---------------------------------------------------------------- text helpers
def text_mask(txt, f, spacing=0, features=None):
    """Return L mask tightly fitting the rendered text (with letter spacing)."""
    if spacing == 0:
        l, t, r, b = f.getbbox(txt, features=features)
        m = Image.new("L", (r - l + 4, b - t + 4), 0)
        ImageDraw.Draw(m).text((2 - l, 2 - t), txt, font=f, fill=255, features=features)
        return m
    asc_l, asc_t, _, asc_b = f.getbbox("国")
    widths = [f.getlength(c) for c in txt]
    tw = int(sum(widths) + spacing * (len(txt) - 1)) + 8
    hgt = asc_b - asc_t + 30
    m = Image.new("L", (tw, hgt), 0)
    d = ImageDraw.Draw(m)
    x = 4
    for c, w in zip(txt, widths):
        d.text((x, 10 - asc_t), c, font=f, fill=255)
        x += w + spacing
    bb = m.getbbox()
    return m.crop((max(bb[0] - 2, 0), max(bb[1] - 2, 0), bb[2] + 2, bb[3] + 2))

def gold_fill(size, style="gold"):
    w, h = size
    y = np.linspace(0, 1, h)[:, None]
    if style == "gold":
        stops = [(0, (255, 252, 230)), (0.35, (250, 226, 150)), (0.52, (196, 142, 52)),
                 (0.62, (240, 200, 110)), (1, (255, 240, 190))]
    elif style == "white":
        stops = [(0, (255, 255, 255)), (0.5, (255, 248, 232)), (1, (238, 222, 190))]
    elif style == "red":
        stops = [(0, (255, 70, 60)), (0.5, (225, 10, 20)), (1, (160, 0, 8))]
    elif style == "lime":
        stops = [(0, (230, 255, 150)), (1, (170, 240, 70))]
    elif style == "yellow":
        stops = [(0, (255, 250, 120)), (1, (255, 222, 40))]
    else:
        stops = [(0, (255, 236, 200)), (1, (226, 196, 140))]
    arr = np.zeros((h, 1, 3))
    for i in range(3):
        xs = [s[0] for s in stops]; vs = [s[1][i] for s in stops]
        arr[:, 0, i] = np.interp(y[:, 0], xs, vs)
    arr = np.repeat(arr, w, axis=1)
    return Image.fromarray(arr.astype(np.uint8), "RGB")

def fancy_text(txt, f, style="gold", stroke=6, glow=18, spacing=0, shadow=True, stroke_rgb=(52, 22, 4), glow_rgb=(255, 150, 40)):
    """Metallic text with dark outline, drop shadow and warm glow. Returns (RGBA, textmask)."""
    m = text_mask(txt, f, spacing)
    pad = glow * 2 + stroke + 10
    W2, H2 = m.width + pad * 2, m.height + pad * 2
    mm = Image.new("L", (W2, H2), 0); mm.paste(m, (pad, pad))
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    if glow:
        g = mm.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(glow))
        ga = np.asarray(g, dtype=np.float32) * 0.85
        gl = Image.new("RGBA", (W2, H2), tuple(glow_rgb) + (0,)); gl.putalpha(Image.fromarray(ga.clip(0, 255).astype(np.uint8)))
        out = Image.alpha_composite(out, gl)
    if shadow:
        sh = mm.filter(ImageFilter.MaxFilter(stroke * 2 + 1 if stroke else 3)).filter(ImageFilter.GaussianBlur(6))
        sl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        sl.paste(Image.new("RGBA", (W2, H2), (20, 6, 0, 255)), (0, 0), sh)
        sl = sl.transform(sl.size, Image.AFFINE, (1, 0, -4, 0, 1, -6))
        out = Image.alpha_composite(out, sl)
    if stroke:
        st = mm.filter(ImageFilter.MaxFilter(stroke * 2 + 1))
        sl = Image.new("RGBA", (W2, H2), tuple(stroke_rgb) + (255,)); sl.putalpha(st)
        out = Image.alpha_composite(out, sl)
        # thin bright rim outside dark stroke for engraved feel
    fill = gold_fill((W2, H2 - 2 * pad), style)
    fl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    fl.paste(fill, (0, pad))
    fl.putalpha(mm)
    out = Image.alpha_composite(out, fl)
    # inner highlight (top-left bevel)
    if style == "gold":
        inner = np.asarray(mm, dtype=np.float32) / 255
        sh2 = np.roll(np.roll(inner, 2, 0), 2, 1)
        bev = np.clip(inner - sh2, 0, 1) * 200
        bl = Image.new("RGBA", (W2, H2), (255, 255, 240, 0)); bl.putalpha(Image.fromarray(bev.astype(np.uint8)))
        out = Image.alpha_composite(out, bl)
    return out, mm

# ---------------------------------------------------------------- ornaments (drawn at 3x then downsampled)
SS = 3

def spiral(cx, cy, r0, turns, direction, start_ang):
    pts = []
    n = 80
    for i in range(n + 1):
        t = i / n
        a = start_ang + direction * t * turns * 2 * math.pi
        r = r0 * (1 - 0.85 * t)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def flourish(w, h, flip=False):
    """Scroll flourish pointing to the right edge (toward text) — used beside headings."""
    img = Image.new("L", (w * SS, 2 * h * SS), 0)   # double height: curls rise well above the stem
    d = ImageDraw.Draw(img)
    cy = h * SS
    L = w * SS
    lw = int(2.2 * SS)
    # main tapering line
    for i in range(0, int(L * 0.80), 2):
        t = i / (L * 0.80)
        th = max(1, (0.6 + 2.4 * t) * SS)
        d.ellipse((i - th, cy - th, i + th, cy + th), fill=255)
    # big curl near inner end
    cx = L * 0.80; r = h * SS * 0.36
    pts = spiral(cx, cy - r, r, 1.15, 1, math.pi / 2)
    d.line(pts, fill=255, width=lw + SS, joint="curve")
    pts = spiral(cx - r * 1.4, cy + r * 0.85, r * 0.75, 1.1, -1, -math.pi / 2)
    d.line(pts, fill=255, width=lw, joint="curve")
    # small leaf curls along the line
    for k, fx in enumerate([0.3, 0.52]):
        rr = h * SS * (0.16 + 0.05 * k)
        sgn = -1 if k % 2 == 0 else 1
        pts = spiral(L * fx, cy + sgn * rr, rr, 0.95, sgn, -sgn * math.pi / 2)
        d.line(pts, fill=255, width=lw, joint="curve")
    # diamond at tip
    tx = L * 0.97
    d.polygon([(tx - 9 * SS, cy), (tx, cy - 7 * SS), (tx + 9 * SS, cy), (tx, cy + 7 * SS)], fill=255)
    d.ellipse((4 * SS - 5 * SS, cy - 5 * SS, 4 * SS + 5 * SS, cy + 5 * SS), fill=255)
    img = img.resize((w, 2 * h), Image.LANCZOS)
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return ImageOps.expand(img, border=16, fill=0)   # room for the glow

def metal_layer(mask, glow=8):
    """Turn an L mask into a gold ornament RGBA with dark edge and glow."""
    w, h = mask.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glow:
        g = mask.filter(ImageFilter.GaussianBlur(glow))
        gl = Image.new("RGBA", (w, h), (255, 160, 50, 0)); gl.putalpha(g.point(lambda v: int(v * 0.9)))
        out = Image.alpha_composite(out, gl)
    st = mask.filter(ImageFilter.MaxFilter(5))
    sl = Image.new("RGBA", (w, h), (50, 20, 2, 0)); sl.putalpha(st.point(lambda v: int(v * 0.85)))
    out = Image.alpha_composite(out, sl)
    fill = gold_fill((w, h), "gold"); fl = fill.convert("RGBA"); fl.putalpha(mask)
    return Image.alpha_composite(out, fl)

def frame_shape(w, h, notch, radius=0):
    """Panel with concave (inverted round) corners like the reference's plaque."""
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    d.rectangle((0, 0, w * SS, h * SS), fill=255)
    n = notch * SS
    for (cx, cy) in [(0, 0), (w * SS, 0), (0, h * SS), (w * SS, h * SS)]:
        d.ellipse((cx - n, cy - n, cx + n, cy + n), fill=0)
    return m

def plaque(w, h, notch=40, fill_alpha=190, border_style="double", accent=False, see_through=None):
    """Dark translucent plaque with gold double border & corner scrolls. Returns RGBA, gold mask."""
    pad = 30
    Wp, Hp = w + pad * 2, h + pad * 2
    out = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
    shape = frame_shape(w, h, notch).resize((w, h), Image.LANCZOS)
    # body: dark brown radial-ish gradient
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    base = np.stack([60 - 35 * dist, 36 - 24 * dist, 18 - 12 * dist], -1).clip(0, 255)
    body = Image.fromarray(base.astype(np.uint8), "RGB").convert("RGBA")
    if see_through:   # (centre_alpha, edge_alpha): clear in the middle, denser toward the frame
        ca, ea = see_through
        av = ca + (ea - ca) * np.clip(dist - 0.35, 0, 1)
        body.putalpha(Image.fromarray((np.asarray(shape, np.float32) / 255 * av).clip(0, 255).astype(np.uint8)))
    else:
        body.putalpha(shape.point(lambda v: int(v * fill_alpha / 255)))
    # soft outer shadow
    shm = Image.new("L", (Wp, Hp), 0); shm.paste(shape, (pad, pad))
    shb = shm.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.6))
    if see_through:   # keep the shadow outside the plaque so the inside stays see-through
        shb = ImageChops.subtract(shb, shm)
    shl = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0)); shl.putalpha(shb)
    out = Image.alpha_composite(out, shl)
    tmp = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0)); tmp.paste(body, (pad, pad))
    out = Image.alpha_composite(out, tmp)
    # border lines (gold) drawn at SS
    bm = Image.new("L", (Wp * SS, Hp * SS), 0)
    d = ImageDraw.Draw(bm)
    def notched_outline(inset, width):
        x0, y0 = (pad + inset) * SS, (pad + inset) * SS
        x1, y1 = (pad + w - inset) * SS, (pad + h - inset) * SS
        n = (notch + inset) * SS
        cx0, cy0, cx1, cy1 = pad * SS, pad * SS, (pad + w) * SS, (pad + h) * SS
        wd = int(width * SS)
        d.line([(cx0 + n, y0), (cx1 - n, y0)], fill=255, width=wd)
        d.line([(cx0 + n, y1), (cx1 - n, y1)], fill=255, width=wd)
        d.line([(x0, cy0 + n), (x0, cy1 - n)], fill=255, width=wd)
        d.line([(x1, cy0 + n), (x1, cy1 - n)], fill=255, width=wd)
        d.arc((cx0 - n, cy0 - n, cx0 + n, cy0 + n), 0, 90, fill=255, width=wd)
        d.arc((cx1 - n, cy0 - n, cx1 + n, cy0 + n), 90, 180, fill=255, width=wd)
        d.arc((cx0 - n, cy1 - n, cx0 + n, cy1 + n), 270, 360, fill=255, width=wd)
        d.arc((cx1 - n, cy1 - n, cx1 + n, cy1 + n), 180, 270, fill=255, width=wd)
    notched_outline(3, 4.5 if accent else 3.5)
    notched_outline(12, 1.6)
    # corner scrolls
    for sx, sy, cx, cy in [(1, 1, pad, pad), (-1, 1, pad + w, pad), (1, -1, pad, pad + h), (-1, -1, pad + w, pad + h)]:
        # inside the concave corner cut-out (outside the panel body), so it never overlaps text
        r = notch * 0.28 * SS
        ox, oy = cx * SS + sx * notch * 0.42 * SS, cy * SS + sy * notch * 0.42 * SS
        pts = spiral(ox, oy, r, 1.2, sx * sy, math.atan2(-sy, -sx))
        d.line(pts, fill=255, width=int(2.2 * SS), joint="curve")
        d.ellipse((cx * SS - 4 * SS, cy * SS - 4 * SS, cx * SS + 4 * SS, cy * SS + 4 * SS), fill=255)
    # center ornaments on top & bottom edges
    for yy0, sgn in [(pad, -1), (pad + h, 1)]:
        cx = (pad + w / 2) * SS; cyy = yy0 * SS
        d.polygon([(cx - 16 * SS, cyy), (cx, cyy + sgn * 13 * SS), (cx + 16 * SS, cyy), (cx, cyy - sgn * 13 * SS)], fill=255)
        for s in (-1, 1):
            pts = spiral(cx + s * 40 * SS, cyy + sgn * 10 * SS, 13 * SS, 1.0, s * sgn, math.pi / 2 * -sgn)
            d.line(pts, fill=255, width=int(2 * SS), joint="curve")
    bm = bm.resize((Wp, Hp), Image.LANCZOS)
    out = Image.alpha_composite(out, metal_layer(bm, glow=6 if not accent else 10))
    return out, bm, pad

# ---------------------------------------------------------------- ornate filigree lettering (like the sample's 1000円)
def filigree_pattern(w, h, cell, seed=7):
    """Dense cream scrollwork (L mask): wavy vines with packed spiral curls, leaves and dots."""
    rng = np.random.default_rng(seed)
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    lw = max(2, int(cell * 0.10))
    amp = cell * 0.22
    for vi, x0 in enumerate(np.arange(-cell, w + cell, cell)):
        ph = vi * 1.3
        pts = [(x0 + amp * math.sin(y / cell * math.pi + ph), y) for y in range(-cell, h + cell, 3)]
        d.line(pts, fill=255, width=lw, joint="curve")
        for k, yc in enumerate(np.arange(-cell, h + cell, cell * 0.5)):
            side = 1 if (k + vi) % 2 else -1
            vx = x0 + amp * math.sin(yc / cell * math.pi + ph)
            r = cell * rng.uniform(0.20, 0.26)
            cx = vx + side * r * 1.05
            d.line(spiral(cx, yc, r, 1.5, side, math.pi if side > 0 else 0), fill=255, width=lw, joint="curve")
            if k % 2 == 0:
                lx, ly = vx - side * cell * 0.18, yc + cell * 0.2
                d.ellipse((lx - cell * 0.06, ly - cell * 0.12, lx + cell * 0.06, ly + cell * 0.12), fill=255)
            else:
                rr = cell * 0.06
                d.ellipse((vx - rr, yc - rr, vx + rr, yc + rr), fill=255)
    return img.filter(ImageFilter.GaussianBlur(0.6))

def ornate_text(txt, size, spacing=0, sc=2, fpath=None, features=None, fat_k=0.026, cell_k=0.16):
    """Thick serif glyphs: bright white-gold rim + engraved filigree interior + dark outline + glow.
    Returns (RGBA, gold mask) at final scale."""
    f = font(fpath or F800, size * sc)
    m = text_mask(txt, f, spacing * sc, features) if spacing == 0 else text_mask(txt, f, spacing * sc)
    pad = 40 * sc
    w2, h2 = m.width + pad * 2, m.height + pad * 2
    M = Image.new("L", (w2, h2), 0); M.paste(m, (pad, pad))
    # fatten strokes slightly so the filigree has room
    fat = max(1, int(size * fat_k)) * sc
    for _ in range(fat // 2):
        M = M.filter(ImageFilter.MaxFilter(5))
    M = M.filter(ImageFilter.GaussianBlur(1.2 * sc)).point(lambda v: 255 if v > 110 else int(v * 2.3))
    rim = max(2, int(size * 0.026)) * sc
    def erode(img, r):
        for _ in range(r // 2):
            img = img.filter(ImageFilter.MinFilter(5))
        if r % 2:
            img = img.filter(ImageFilter.MinFilter(3))
        return img
    inner = erode(M, rim)
    inner2 = erode(inner, max(1, int(rim * 0.5)))
    inner3 = erode(inner2, max(1, int(rim * 0.35)))
    Mf = np.asarray(M, np.float32) / 255
    In = np.asarray(inner, np.float32) / 255
    I2 = np.asarray(inner2, np.float32) / 255
    I3 = np.asarray(inner3, np.float32) / 255
    rimA = np.clip(Mf - In, 0, 1)
    lineA = np.clip(I2 - I3, 0, 1)          # thin engraved inner border
    field = I3                               # filigree field
    pat = np.asarray(filigree_pattern(w2, h2, int(size * cell_k * sc)), np.float32) / 255
    yv = np.linspace(0, 1, h2)[:, None]
    def grad(stops):
        out = np.zeros((h2, 1, 3), np.float32)
        for i in range(3):
            out[:, 0, i] = np.interp(np.linspace(0, 1, h2), [s[0] for s in stops], [s[1][i] for s in stops])
        return np.repeat(out, w2, 1) / 255
    rimC = grad([(0, (255, 255, 246)), (0.45, (255, 238, 196)), (0.55, (214, 170, 96)), (0.7, (255, 236, 186)), (1, (250, 222, 160))])
    bgC = grad([(0, (176, 116, 44)), (0.5, (112, 62, 20)), (1, (166, 106, 38))])
    patC = grad([(0, (255, 252, 232)), (0.5, (250, 220, 150)), (1, (255, 240, 196))])
    # compose glyph colour
    patg = np.asarray(Image.fromarray((pat * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3 * sc)), np.float32) / 255
    col = bgC * (1 - pat[..., None]) + patC * pat[..., None]
    col = col + (np.array([1.0, 0.8, 0.45]) - col).clip(0, 1) * patg[..., None] * 0.35
    col = col * field[..., None] + bgC * (In - field)[..., None].clip(0, 1)
    col = col + rimC * lineA[..., None] * 0.95
    col = col * (1 - rimA[..., None]) + rimC * rimA[..., None]
    alpha = Mf
    # bevel highlight on rim (top-left light)
    sh = np.roll(np.roll(Mf, 2 * sc, 0), 2 * sc, 1)
    bev = np.clip(Mf - sh, 0, 1)
    col = col + (1 - col) * bev[..., None] * 0.8
    glyph = np.dstack([col.clip(0, 1) * 255, alpha * 255]).astype(np.uint8)
    glyph = Image.fromarray(glyph, "RGBA")
    out = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    # warm glow
    g = M.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(24 * sc))
    gl = Image.new("RGBA", (w2, h2), (255, 150, 40, 0)); gl.putalpha(g.point(lambda v: int(v * 0.9)))
    out = Image.alpha_composite(out, gl)
    # drop shadow + dark outline
    st = M.filter(ImageFilter.MaxFilter(4 * sc + 1))
    shd = st.filter(ImageFilter.GaussianBlur(5 * sc))
    sl = Image.new("RGBA", (w2, h2), (15, 4, 0, 0)); sl.putalpha(shd)
    sl = sl.transform(sl.size, Image.AFFINE, (1, 0, -3 * sc, 0, 1, -5 * sc))
    out = Image.alpha_composite(out, sl)
    ol = Image.new("RGBA", (w2, h2), (48, 20, 2, 0)); ol.putalpha(st)
    out = Image.alpha_composite(out, ol)
    out = Image.alpha_composite(out, glyph)
    out = out.resize((w2 // sc, h2 // sc), Image.LANCZOS)
    gm = M.resize((w2 // sc, h2 // sc), Image.LANCZOS)
    return out, gm

# ---------------------------------------------------------------- luxe title lettering (like the sample's 初回料金 / 160坪豪華内装)
FZEN = f"{S}/fonts/zenold900.ttf"

def lux_text(txt, size, spacing=0, sc=2, seed=3, fpath=None, features=None, tone="gold", depth=0, bevel=False):
    """Heavy high-contrast Mincho, white→champagne-gold fill with gold-leaf mottling,
    thin warm edge, soft shadow and orange glow. Returns (RGBA, mask)."""
    f = font(fpath or FZEN, size * sc)
    m = text_mask(txt, f, spacing * sc, features) if spacing == 0 else text_mask(txt, f, spacing * sc)
    pad = 36 * sc
    w2, h2 = m.width + pad * 2, m.height + pad * 2
    M = Image.new("L", (w2, h2), 0); M.paste(m, (pad, pad))
    Mf = np.asarray(M, np.float32) / 255
    rng = np.random.default_rng(seed)
    # gold-leaf mottling: multi-scale smooth noise
    def noise(scale):
        sm = rng.random((max(2, h2 // scale), max(2, w2 // scale))).astype(np.float32)
        return np.asarray(Image.fromarray((sm * 255).astype(np.uint8)).resize((w2, h2), Image.BICUBIC), np.float32) / 255
    n = 0.55 * noise(14 * sc) + 0.3 * noise(6 * sc) + 0.15 * noise(3 * sc)
    n = np.clip((n - 0.5) * 2.2 + 0.5, 0, 1)
    yv = np.linspace(0, 1, h2)[:, None]
    # local vertical position inside the glyph band
    top, bot = pad, h2 - pad
    t = np.clip((np.arange(h2) - top) / max(1, bot - top), 0, 1)[:, None]
    if tone == "red":   # same lettering, ruby-red body with a gold inner edge (no sparkle dots)
        white = np.array([255, 92, 86], np.float32)
        cream = np.array([196, 10, 28], np.float32)
        gold = np.array([118, 0, 14], np.float32)
        edge_c = np.array([236, 178, 84], np.float32); glow_c = (255, 60, 20); rim_c = (84, 26, 4); hi_k = 0.55
    else:
        white = np.array([255, 253, 246], np.float32)
        cream = np.array([250, 236, 205], np.float32)
        gold = np.array([214, 168, 92], np.float32)
        edge_c = np.array([170, 112, 40], np.float32); glow_c = (255, 140, 30); rim_c = (120, 64, 14); hi_k = 0.9
    base = white * (1 - t[..., None]) + cream * t[..., None]
    base = np.broadcast_to(base, (h2, w2, 3)).copy()
    leaf = (n ** 2.2)[..., None]
    lk = 0.28 if tone == "red" else 0.55
    col = base * (1 - leaf * lk) + gold * leaf * lk
    # warm gold toward glyph edges (inner edge shading)
    edge_in = np.asarray(M.filter(ImageFilter.MinFilter(3 * sc + 1)).filter(ImageFilter.GaussianBlur(2 * sc)), np.float32) / 255
    ed = np.clip(Mf - edge_in, 0, 1)[..., None]
    col = col * (1 - ed * 0.7) + edge_c * ed * 0.7
    if bevel:   # rounded bevel from the distance field: lit top-left, shaded bottom-right
        from scipy import ndimage as _ndi
        dist = _ndi.distance_transform_edt(Mf > 0.5).astype(np.float32)
        bw_ = max(2.0, size * 0.045 * sc)
        hgt = np.clip(dist / bw_, 0, 1)
        hgt = _ndi.gaussian_filter(hgt, 0.8 * sc)
        gy, gx = np.gradient(hgt)
        lam = (-gx - gy) * bw_ * 0.75            # light from top-left
        lam = np.clip(lam, -1, 1)[..., None]
        col = np.where(lam > 0, col + (np.array([255, 236, 220], np.float32) - col) * lam * 0.75, col * (1 + lam * 0.55))
    # bevel: light from top-left, dark bottom-right
    sh = np.roll(np.roll(Mf, 2 * sc, 0), 2 * sc, 1)
    hi = np.clip(Mf - sh, 0, 1)[..., None]
    col = col + (255 - col) * hi * hi_k
    glyph = Image.fromarray(np.dstack([col.clip(0, 255), Mf * 255]).astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    g = M.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(20 * sc))
    gl = Image.new("RGBA", (w2, h2), glow_c + (0,)); gl.putalpha(g.point(lambda v: int(v * 0.95)))
    out = Image.alpha_composite(out, gl)
    shd = M.filter(ImageFilter.MaxFilter(2 * sc + 1)).filter(ImageFilter.GaussianBlur(4 * sc))
    sl = Image.new("RGBA", (w2, h2), (40, 10, 0, 0)); sl.putalpha(shd.point(lambda v: int(v * 0.85)))
    sl = sl.transform(sl.size, Image.AFFINE, (1, 0, -2 * sc, 0, 1, -4 * sc))
    out = Image.alpha_composite(out, sl)
    if depth:   # extruded side: stacked copies down-right, dark crimson → deep shadow, gold outer edge
        D = depth * sc
        ext = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
        side_m = Image.new("L", (w2, h2), 0)
        for k in range(D, 0, -1):
            sm = ImageChops.offset(M, int(round(k * 0.35)), k)
            side_m = ImageChops.lighter(side_m, sm)
            f_ = k / D
            c = (int(150 - 95 * f_), int(18 - 14 * f_), int(20 - 14 * f_))
            lay = Image.new("RGBA", (w2, h2), c + (0,)); lay.putalpha(sm)
            ext = Image.alpha_composite(ext, lay)
        edge = side_m.filter(ImageFilter.MaxFilter(2 * sc + 1))
        el = Image.new("RGBA", (w2, h2), (196, 138, 52, 0)); el.putalpha(edge)
        out = Image.alpha_composite(out, el)
        out = Image.alpha_composite(out, ext)
    rim = M.filter(ImageFilter.MaxFilter(2 * sc + 1))
    rl = Image.new("RGBA", (w2, h2), rim_c + (0,)); rl.putalpha(rim)
    out = Image.alpha_composite(out, rl)
    out = Image.alpha_composite(out, glyph)
    return out.resize((w2 // sc, h2 // sc), Image.LANCZOS), M.resize((w2 // sc, h2 // sc), Image.LANCZOS)

# ---------------------------------------------------------------- layer helpers
def new_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("L", (W, H), 0)

def put(layer, gm, img, x, y, mask=None, center=True):
    if center:
        x = int(x - img.width / 2); y = int(y - img.height / 2)
    layer.alpha_composite(img, (int(x), int(y)))
    if mask is not None:
        tmp = Image.new("L", (W, H), 0); tmp.paste(mask, (int(x), int(y)))
        gm.paste(Image.fromarray(np.maximum(np.asarray(gm), np.asarray(tmp))))

# subtle darkening band behind the content for readability
dark = np.zeros((H, W), np.float32)
yy = np.arange(H)[:, None]
dark += np.clip(1 - np.abs((yy - 960) / 600.0) ** 3, 0, 1) * 95
dark_layer = Image.new("RGBA", (W, H), (10, 3, 0, 0)); dark_layer.putalpha(Image.fromarray(dark.astype(np.uint8)))

def ftext(txt, f, **kw):
    out, mm = fancy_text(txt, f, **kw)
    g = kw.get("glow", 18); s = kw.get("stroke", 6)
    return out, mm, g * 2 + s + 10

def ribbon(text_img, rw, rh):
    rib = Image.new("L", (rw * SS, rh * SS), 0); d = ImageDraw.Draw(rib)
    k = 16 * SS
    d.polygon([(0, 0), (rw * SS, 0), (rw * SS - k, rh * SS / 2), (rw * SS, rh * SS), (0, rh * SS), (k, rh * SS / 2)], fill=255)
    rib = rib.resize((rw, rh), Image.LANCZOS)
    grad = np.linspace(1, 0.5, rh)[:, None, None] * np.array([205, 24, 18])[None, None, :]
    rc = Image.fromarray(np.repeat(grad, rw, 1).astype(np.uint8), "RGB").convert("RGBA"); rc.putalpha(rib)
    edge = rib.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    rl = Image.alpha_composite(rc, metal_layer(edge, 0))
    return rl

# ================================================================ extra LOX effects
from scipy import ndimage as ndi
FPLAY = f"{S}/fonts/playfair900.ttf"
FBRUSH = f"{S}/fonts/yujiboku.ttf"
LNUM = ["lnum"]

def _noise(h, w, scale, rng):
    sm = rng.random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
    return np.asarray(Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255

def _finish(M, col, sc, glow_rgb=(255, 140, 30), glow=20, glow_k=0.95, outline=(60, 20, 2), outline_w=2, shadow=True):
    """Common outer treatment: glow, drop shadow, outline, then glyph. Returns downscaled (RGBA, mask)."""
    w2, h2 = M.size
    Mf = np.asarray(M, np.float32) / 255
    glyph = Image.fromarray(np.dstack([col.clip(0, 255), Mf * 255]).astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    if glow:
        g = M.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(glow * sc))
        gl = Image.new("RGBA", (w2, h2), glow_rgb + (0,)); gl.putalpha(g.point(lambda v: int(v * glow_k)))
        out = Image.alpha_composite(out, gl)
    if shadow:
        shd = M.filter(ImageFilter.MaxFilter(2 * sc + 1)).filter(ImageFilter.GaussianBlur(4 * sc))
        sl = Image.new("RGBA", (w2, h2), (25, 5, 0, 0)); sl.putalpha(shd.point(lambda v: int(v * 0.85)))
        sl = sl.transform(sl.size, Image.AFFINE, (1, 0, -2 * sc, 0, 1, -4 * sc))
        out = Image.alpha_composite(out, sl)
    if outline_w:
        rim = M.filter(ImageFilter.MaxFilter(2 * outline_w * sc + 1))
        rl = Image.new("RGBA", (w2, h2), outline + (0,)); rl.putalpha(rim)
        out = Image.alpha_composite(out, rl)
    out = Image.alpha_composite(out, glyph)
    return out.resize((w2 // sc, h2 // sc), Image.LANCZOS), M.resize((w2 // sc, h2 // sc), Image.LANCZOS)

FACET_PALETTES = {
    # (dark, mid, bright, rim)
    "ruby": ((130, 0, 18), (240, 40, 52), (255, 196, 180), (255, 220, 140)),
    "pink": ((150, 30, 70), (240, 120, 160), (255, 230, 240), (255, 240, 250)),
    "gold": ((120, 70, 10), (225, 170, 60), (255, 248, 210), (255, 236, 170)),
    # refined price gold: deeper shadows, warmer mids, restrained highlights
    "deepgold": ((100, 54, 8), (218, 162, 62), (255, 238, 184), (252, 220, 140)),
}

def facet_text(txt, fpath, size, palette="ruby", spacing=0, sc=2, fat_k=0.0, features=None, gold_rim=True,
               glow=16, glow_k=0.8, sparkle=True, ridge_k=0.85):
    """Chiselled jewel / engraved-metal lettering: faceted bevels from the distance field."""
    f = font(fpath, size * sc)
    m = text_mask(txt, f, spacing * sc, features) if spacing == 0 else text_mask(txt, f, spacing * sc)
    pad = 40 * sc
    w2, h2 = m.width + pad * 2, m.height + pad * 2
    M = Image.new("L", (w2, h2), 0); M.paste(m, (pad, pad))
    fat = int(size * fat_k) * sc
    for _ in range(fat // 2):
        M = M.filter(ImageFilter.MaxFilter(5))
    Mb = np.asarray(M) > 127
    dist = ndi.distance_transform_edt(Mb).astype(np.float32)
    dist_s = ndi.gaussian_filter(dist, 1.0 * sc)
    gy, gx = np.gradient(dist_s)
    ang = np.arctan2(gy, gx)
    sector = np.round(ang / (np.pi / 4)) % 8                 # 8 facet directions
    light = np.array([0.55, 0.85, 1.0, 0.8, 0.45, 0.2, 0.1, 0.3])  # light from top-left
    shade = light[sector.astype(int)]
    dmax = ndi.maximum_filter(dist, size=int(size * 0.18 * sc))
    ridge = np.clip(1 - (dmax - dist) / (1.2 * sc), 0, 1) * (dist > 2 * sc)  # bright spine
    dark, mid, bright, rimc = [np.array(c, np.float32) for c in FACET_PALETTES[palette]]
    sh = shade[..., None]
    col = np.where(sh < 0.5, dark + (mid - dark) * (sh / 0.5), mid + (bright - mid) * ((sh - 0.5) / 0.5))
    col = col + (255 - col) * ridge[..., None] * ridge_k
    # sparkle flecks
    rng = np.random.default_rng(11)
    spk = (rng.random((h2, w2)) > 0.9995).astype(np.float32)
    spk = ndi.gaussian_filter(spk, 1.2 * sc) * 60
    if sparkle:
        col = col + (255 - col) * np.clip(spk, 0, 1)[..., None] * Mb[..., None]
    # thin metal rim at the edge
    if gold_rim:
        edge = np.clip(1 - dist / (2.2 * sc), 0, 1) * Mb
        col = col * (1 - edge[..., None]) + rimc * edge[..., None]
    M = Image.fromarray((Mb * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7 * sc))
    glow_rgb = {"ruby": (255, 60, 20), "pink": (255, 120, 170), "gold": (255, 150, 40), "deepgold": (230, 120, 30)}[palette]
    outline = {"pink": (120, 40, 70), "deepgold": (46, 20, 2)}.get(palette, (90, 50, 8))
    return _finish(M, col, sc, glow_rgb=glow_rgb, glow=glow, glow_k=glow_k, outline=outline, outline_w=2)

def brush_text(txt, size, palette="gold", fpath=None, spacing=0, sc=2, fat_k=0.012, seed=5):
    """Gold-leaf / red grunge brush lettering with rough dry-brush edges."""
    f = font(fpath or FBRUSH, size * sc)
    m = text_mask(txt, f, spacing * sc)
    pad = 50 * sc
    w2, h2 = m.width + pad * 2, m.height + pad * 2
    M = Image.new("L", (w2, h2), 0); M.paste(m, (pad, pad))
    for _ in range(int(size * fat_k) * sc // 2):
        M = M.filter(ImageFilter.MaxFilter(5))
    rng = np.random.default_rng(seed)
    Mf = np.asarray(M.filter(ImageFilter.GaussianBlur(1.5 * sc)), np.float32) / 255
    n = 0.6 * _noise(h2, w2, 2 * sc, rng) + 0.4 * _noise(h2, w2, 1 * sc, rng)
    rough = np.clip((Mf + (n - 0.5) * 0.3 - 0.5) * 8 + 0.5, 0, 1)    # dry-brush edge
    M = Image.fromarray((rough * 255).astype(np.uint8))
    leaf = 0.35 * _noise(h2, w2, 16 * sc, rng) + 0.35 * _noise(h2, w2, 3 * sc, rng) + 0.3 * _noise(h2, w2, 1 * sc, rng)
    leaf = np.clip((leaf - 0.42) * 2.2 + 0.5, 0, 1)[..., None]
    t = np.linspace(0, 1, h2)[:, None, None]
    if palette == "gold":
        lo = np.array([150, 82, 10], np.float32); hi = np.array([255, 236, 150], np.float32)
        col = lo + (hi - lo) * leaf
        col = col * (0.85 + 0.3 * (1 - t))
        glow_rgb, outline = (255, 150, 30), (70, 30, 0)
    else:
        lo = np.array([90, 0, 12], np.float32); hi = np.array([255, 40, 70], np.float32)
        col = lo + (hi - lo) * leaf
        glow_rgb, outline = (255, 60, 20), (40, 0, 0)
    # bevel highlight
    R = rough
    sh = np.roll(np.roll(R, 3 * sc, 0), 3 * sc, 1)
    hi_m = np.clip(R - sh, 0, 1)[..., None]
    col = col + (255 - col) * hi_m * 0.8
    sh2 = np.roll(np.roll(R, -3 * sc, 0), -3 * sc, 1)
    lo_m = np.clip(R - sh2, 0, 1)[..., None]
    col = col * (1 - lo_m * 0.5)
    return _finish(M, col, sc, glow_rgb=glow_rgb, glow=22, glow_k=0.9, outline=outline, outline_w=2)

def red_box(w, h, header_h=0, alpha=235, ornate=False, edge_alpha=200):
    """Red box with a gold double frame (recruit reference).
    alpha < 235 lets the background show through; ornate adds corner brackets,
    edge-centre jewels and a jewel-toned header band. Ornaments stay in the frame
    margin (never under the centred text)."""
    pad = 34
    W2, H2 = w + 2 * pad, h + 2 * pad
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    sh = Image.new("L", (W2, H2), 0); ImageDraw.Draw(sh).rectangle((pad, pad, pad + w, pad + h), fill=170 if ornate else 200)
    sl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); sl.putalpha(sh.filter(ImageFilter.GaussianBlur(12)))
    out = Image.alpha_composite(out, sl)
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h * 0.4) / (h * 0.7)) ** 2)
    base = np.stack([150 - 70 * dist, 14 - 10 * dist, 12 - 8 * dist], -1)
    a = np.full((h, w), float(alpha))
    if ornate:
        # vignette: clearer in the middle, denser toward the frame
        a = alpha + (edge_alpha - alpha) * np.clip(dist - 0.35, 0, 1)
        if header_h:
            band = yy < header_h
            hb = np.stack([110 + 60 * (1 - yy / header_h), 6 + 10 * (1 - yy / header_h), 14 + 10 * (1 - yy / header_h)], -1)
            base = np.where(band[..., None], hb, base)
            a = np.where(band, 225, a)
    body = Image.fromarray(np.dstack([base.clip(0, 255), a.clip(0, 255)]).astype(np.uint8), "RGBA")
    out.alpha_composite(body, (pad, pad))
    bm = Image.new("L", (W2 * SS, H2 * SS), 0); d = ImageDraw.Draw(bm)
    P = lambda v: v * SS
    d.rectangle((P(pad + 3), P(pad + 3), P(pad + w - 3), P(pad + h - 3)), outline=255, width=int(4 * SS))
    d.rectangle((P(pad + 11), P(pad + 11), P(pad + w - 11), P(pad + h - 11)), outline=255, width=int(1.5 * SS))
    if header_h:
        y = P(pad + header_h)
        d.line([(P(pad + 11), y), (P(pad + w - 11), y)], fill=255, width=int(1.5 * SS))
        if ornate:
            d.line([(P(pad + 11), y + P(6)), (P(pad + w - 11), y + P(6))], fill=255, width=int(1 * SS))
    if ornate:
        # corner brackets just inside the inner frame
        for sx, sy, cx, cy in [(1, 1, pad, pad), (-1, 1, pad + w, pad), (1, -1, pad, pad + h), (-1, -1, pad + w, pad + h)]:
            ix, iy = cx + sx * 18, cy + sy * 18
            d.line([(P(ix), P(iy)), (P(ix + sx * 24), P(iy))], fill=255, width=int(2 * SS))
            d.line([(P(ix), P(iy)), (P(ix), P(iy + sy * 24))], fill=255, width=int(2 * SS))
            k = 5
            d.polygon([(P(ix - k), P(iy)), (P(ix), P(iy - k)), (P(ix + k), P(iy)), (P(ix), P(iy + k))], fill=255)
            # outer corner jewel
            k = 7
            d.polygon([(P(cx - k), P(cy)), (P(cx), P(cy - k)), (P(cx + k), P(cy)), (P(cx), P(cy + k))], fill=255)
        # edge-centre jewels with curls that point outward (away from the text)
        for ey, sgn in [(pad, -1), (pad + h, 1)]:
            cx = pad + w / 2
            d.polygon([(P(cx - 14), P(ey)), (P(cx), P(ey + sgn * 12)), (P(cx + 14), P(ey)), (P(cx), P(ey - sgn * 12))], fill=255)
            for sd in (-1, 1):
                pts = spiral(P(cx + sd * 34), P(ey + sgn * 9), P(11), 1.0, sd * sgn, math.pi / 2 * -sgn)
                d.line(pts, fill=255, width=int(1.8 * SS), joint="curve")
    bm = bm.resize((W2, H2), Image.LANCZOS)
    out = Image.alpha_composite(out, metal_layer(bm, 6))
    return out, bm

def search_bar(w, h):
    """Black bar with gold frame and a gold magnifier tile on the left. Returns RGBA, gold mask, text-area x offset."""
    pad = 20
    W2, H2 = w + 2 * pad, h + 2 * pad
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    body = Image.new("RGBA", (w, h), (8, 4, 2, 235))
    out.alpha_composite(body, (pad, pad))
    bm = Image.new("L", (W2 * SS, H2 * SS), 0); d = ImageDraw.Draw(bm)
    d.rectangle((pad * SS, pad * SS, (pad + w) * SS, (pad + h) * SS), outline=255, width=int(3 * SS))
    tile = h
    d.rectangle((pad * SS, pad * SS, (pad + tile) * SS, (pad + h) * SS), fill=255)
    bm = bm.resize((W2, H2), Image.LANCZOS)
    out = Image.alpha_composite(out, metal_layer(bm, 6))
    # magnifier (dark on gold tile)
    ic = Image.new("L", (tile * SS, tile * SS), 0); d = ImageDraw.Draw(ic)
    r = tile * 0.22 * SS; cx = cy = tile * 0.43 * SS
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=int(tile * 0.07 * SS))
    d.line([(cx + r * 0.7, cy + r * 0.7), (tile * 0.78 * SS, tile * 0.78 * SS)], fill=255, width=int(tile * 0.1 * SS))
    ic = ic.resize((tile, tile), Image.LANCZOS)
    il = Image.new("RGBA", (tile, tile), (40, 16, 0, 0)); il.putalpha(ic)
    out.alpha_composite(il, (pad, pad))
    return out, bm, tile

def line_title(txt_img, width, color_mask_fn=metal_layer, gap=24, diamond=True):
    """—— text —— : returns RGBA with thin metal lines left/right of txt_img."""
    hgt = max(txt_img.height, 30)
    out = Image.new("RGBA", (width, hgt), (0, 0, 0, 0))
    lw = (width - txt_img.width) // 2 + 30   # text images carry glow padding
    lm = Image.new("L", (width * SS, hgt * SS), 0); d = ImageDraw.Draw(lm)
    y = hgt * SS // 2
    tw = txt_img.width - 60
    l_end = (width - tw) / 2 - gap
    r_start = (width + tw) / 2 + gap
    d.line([(0, y), (l_end * SS, y)], fill=255, width=int(2.2 * SS))
    d.line([(r_start * SS, y), (width * SS, y)], fill=255, width=int(2.2 * SS))
    if diamond:
        for x in (l_end, r_start):
            d.polygon([((x - 9) * SS, y), (x * SS, y - 7 * SS), ((x + 9) * SS, y), (x * SS, y + 7 * SS)], fill=255)
    lm = lm.resize((width, hgt), Image.LANCZOS)
    out = Image.alpha_composite(out, color_mask_fn(lm, 4))
    out.alpha_composite(txt_img, ((width - txt_img.width) // 2, (hgt - txt_img.height) // 2))
    return out, lm

# ================================================================ compositor
def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3

def _over(dst, src):
    sa = src[..., 3:4]; da = dst[..., 3:4]
    oa = sa + da * (1 - sa)
    rgb = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.concatenate([rgb, oa], -1)

# Fixed elements of the LOX background (11_bg_minami_center_story.mp4): logo bottom / "#ミナミの中心地" top.
BG_LOGO_BOTTOM, BG_FOOTER_TOP = 396, 1531
LAST_SHIFT = 0

def balance_layers(layers, top_ref=BG_LOGO_BOTTOM, bottom_ref=BG_FOOTER_TOP):
    """Shift all layers vertically so the gap logo→content equals the gap content→footer."""
    acc = None
    for L, _, _ in layers:
        a = np.asarray(L)[..., 3] > 128
        acc = a if acc is None else (acc | a)
    rows = np.where(acc.any(1))[0]
    top, bot = rows.min(), rows.max()
    dy = int(round(((bottom_ref - bot) - (top - top_ref)) / 2))
    out = []
    for L, G, t0 in layers:
        out.append((ImageChops.offset(L, 0, dy), ImageChops.offset(G, 0, dy), t0))
    print(f"balance: content {top}-{bot}, shift {dy:+d}px → gaps {top + dy - top_ref} / {bottom_ref - bot - dy}")
    global LAST_SHIFT
    LAST_SHIFT = dy
    return out

def render(layers, bg_path, out_path, preview=None, darken=dark_layer, dur=DUR, shimmer=True, animate=True, sparkles=()):
    """layers: list of (RGBA full-frame, gold mask L, appear_time). preview: frame index → write PNG over still bg."""
    lay_np = [(np.asarray(L, dtype=np.float32) / 255, np.asarray(G, dtype=np.float32) / 255, t0) for L, G, t0 in layers]
    dark_np = np.asarray(darken, dtype=np.float32) / 255 if darken is not None else np.zeros((H, W, 4), np.float32)
    gm_all = sum(G for _, G, _ in lay_np).clip(0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    diag = xx * 0.6 + yy * 0.35
    full = dark_np.copy()
    for L, _, _ in lay_np:
        full = _over(full, L)
    def frame(fi):
        t = fi / FPS
        if not animate or t > 2.2:
            acc = full
        else:
            acc = dark_np.copy(); acc[..., 3] *= ease(t / 0.8)
            for L, G, t0 in lay_np:
                k = ease((t - t0) / 0.6)
                if k <= 0:
                    continue
                src = L.copy(); src[..., 3] *= k
                if k < 1:
                    src = np.roll(src, int((1 - k) * 40), 0)
                acc = _over(acc, src)
        if shimmer:
            ph = ((t - 1.6) % 3.3) / 1.1
            if ph < 1 and t > 1.6:
                center = -300 + ph * (W * 0.6 + H * 0.35 + 600)
                band = np.exp(-((diag - center) / 55) ** 2)
                add = (band * gm_all * 0.75)[..., None]
                acc = acc.copy()
                acc[..., :3] = acc[..., :3] + (1 - acc[..., :3]) * add
        if sparkles:
            acc = apply_sparkles(acc, t, sparkles)
        return (acc * 255).clip(0, 255).astype(np.uint8)
    if preview is not None:
        bg = Image.open(bg_path).convert("RGBA").resize((W, H))
        Image.alpha_composite(bg, Image.fromarray(frame(preview), "RGBA")).convert("RGB").save(out_path)
        return
    N = int(dur * FPS)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", bg_path,
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-filter_complex", "[0:v]scale=1080:1920,setsar=1[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v]",
           "-map", "[v]", "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "17",
           "-r", str(FPS), "-t", str(dur), "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
    print("done", out_path, p.returncode)

# ================================================================ deluxe title lettering (gold / red, several finishes)
_TITLE_FACES = {
    # vertical colour stops across the glyph band (0 = top, 1 = bottom)
    "gold_chrome": [(0, (255, 252, 226)), (0.38, (252, 222, 140)), (0.49, (150, 92, 18)), (0.55, (204, 146, 46)),
                    (0.78, (255, 234, 160)), (1, (196, 134, 44))],
    "gold_leaf":   [(0, (255, 248, 214)), (0.5, (240, 200, 110)), (1, (206, 150, 58))],
    "red_chrome":  [(0, (255, 160, 150)), (0.38, (236, 46, 56)), (0.49, (96, 0, 12)), (0.55, (172, 10, 28)),
                    (0.78, (246, 76, 76)), (1, (130, 0, 18))],
    "red_lacquer": [(0, (255, 92, 86)), (0.55, (210, 16, 32)), (1, (150, 0, 20))],
    "red_gold":    [(0, (255, 236, 160)), (0.3, (246, 196, 96)), (0.52, (226, 40, 44)), (1, (140, 0, 18))],
}
_RIM_GOLD = [(0, (255, 250, 214)), (0.42, (246, 206, 110)), (0.5, (140, 84, 16)), (0.58, (214, 156, 56)), (1, (255, 232, 150))]

def _vgrad(h, w, stops, top, bot):
    t = np.clip((np.arange(h) - top) / max(1, bot - top), 0, 1)
    out = np.zeros((h, 3), np.float32)
    for i in range(3):
        out[:, i] = np.interp(t, [s[0] for s in stops], [s[1][i] for s in stops])
    return np.broadcast_to(out[:, None, :], (h, w, 3)).copy()

def _bevel_light(mask_f, width, sc):
    """Rounded-bevel lighting term in [-1, 1] (light from top-left)."""
    dist = ndi.distance_transform_edt(mask_f > 0.5).astype(np.float32)
    hgt = ndi.gaussian_filter(np.clip(dist / width, 0, 1), 0.8 * sc)
    gy, gx = np.gradient(hgt)
    return np.clip((-gx - gy) * width * 0.75, -1, 1)[..., None]

def _shade(col, lam, hi=0.75, lo=0.55, hi_rgb=(255, 244, 226)):
    return np.where(lam > 0, col + (np.array(hi_rgb, np.float32) - col) * lam * hi, col * (1 + lam * lo))

def star_glint(size):
    """Four-point lens glint (RGBA)."""
    s = size
    yy, xx = np.mgrid[-s:s + 1, -s:s + 1].astype(np.float32)
    r = np.sqrt(xx ** 2 + yy ** 2) + 1e-3
    core = np.exp(-(r / (s * 0.08)) ** 2)
    rays = np.exp(-(np.abs(yy) / (s * 0.034)) ** 2) * np.clip(1 - np.abs(xx) / s, 0, 1) ** 1.6 \
         + np.exp(-(np.abs(xx) / (s * 0.034)) ** 2) * np.clip(1 - np.abs(yy) / s, 0, 1) ** 1.6
    halo = np.exp(-(r / (s * 0.3)) ** 2) * 0.5
    a = np.clip(core + rays + halo, 0, 1)
    rgb = np.stack([np.full_like(a, 255), 236 + 19 * core, 200 + 55 * core], -1)
    return Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype(np.uint8), "RGBA")

def deluxe_title(txt, size, face="gold_chrome", rim=0, rim_style="gold", depth=8, side="auto",
                 spacing=4, sc=2, glints=(), mottle=0.0, seed=3, glow_rgb=None):
    """Luxury title: Zen Old Mincho with a metallic face, optional gold rim, rounded bevel,
    extruded side and lens glints. No sparkle dots inside the letters.
    rim: rim width in px (0 = none). glints: list of (x_frac, y_frac, size_px) on the text box."""
    f = font(FZEN, size * sc)
    m = text_mask(txt, f, spacing * sc)
    pad = (44 + rim + depth) * sc
    w2, h2 = m.width + pad * 2, m.height + pad * 2
    M = Image.new("L", (w2, h2), 0); M.paste(m, (pad, pad))
    Mf = np.asarray(M, np.float32) / 255
    top, bot = pad, pad + m.height
    # --- face
    col = _vgrad(h2, w2, _TITLE_FACES[face], top, bot)
    if mottle:
        rng = np.random.default_rng(seed)
        def noise(scale):
            smp = rng.random((max(2, h2 // scale), max(2, w2 // scale))).astype(np.float32)
            return np.asarray(Image.fromarray((smp * 255).astype(np.uint8)).resize((w2, h2), Image.BICUBIC), np.float32) / 255
        n = np.clip((0.6 * noise(14 * sc) + 0.4 * noise(5 * sc) - 0.5) * 2 + 0.5, 0, 1)[..., None] ** 2
        col = col * (1 - n * mottle)
    col = _shade(col, _bevel_light(Mf, max(2.0, size * 0.05 * sc), sc))
    face_img = Image.fromarray(np.dstack([col.clip(0, 255), Mf * 255]).astype(np.uint8), "RGBA")
    # --- rim (thick gold frame around every glyph)
    outer = M
    rim_img = None
    if rim:
        R = M
        for _ in range(rim * sc // 2):
            R = R.filter(ImageFilter.MaxFilter(5))
        R = R.filter(ImageFilter.GaussianBlur(0.7 * sc))
        Rf = np.asarray(R, np.float32) / 255
        rstops = _RIM_GOLD if rim_style == "gold" else _TITLE_FACES["red_chrome"]
        rc = _vgrad(h2, w2, rstops, top - rim * sc, bot + rim * sc)
        rc = _shade(rc, _bevel_light(Rf, max(2.0, rim * sc * 0.9), sc), hi=0.85, lo=0.6)
        rim_img = Image.fromarray(np.dstack([rc.clip(0, 255), Rf * 255]).astype(np.uint8), "RGBA")
        # thin dark groove between rim and face
        groove = M.filter(ImageFilter.MaxFilter(2 * sc + 1))
        gl_ = Image.new("RGBA", (w2, h2), (60, 22, 2, 0)); gl_.putalpha(groove)
        rim_img = Image.alpha_composite(rim_img, gl_)
        outer = R
    # --- extruded side
    out = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    gcol = glow_rgb or ((255, 70, 20) if face.startswith("red") else (255, 150, 40))
    g = outer.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(20 * sc))
    gl = Image.new("RGBA", (w2, h2), gcol + (0,)); gl.putalpha(g.point(lambda v: int(v * 0.85)))
    out = Image.alpha_composite(out, gl)
    shd = outer.filter(ImageFilter.MaxFilter(2 * sc + 1)).filter(ImageFilter.GaussianBlur(5 * sc))
    sl = Image.new("RGBA", (w2, h2), (20, 4, 0, 0)); sl.putalpha(shd.point(lambda v: int(v * 0.9)))
    sl = ImageChops.offset(sl, 3 * sc, (depth + 4) * sc)
    out = Image.alpha_composite(out, sl)
    if depth:
        if side == "auto":
            side = "gold" if (face.startswith("gold") or rim) else "red"
        near, far = {"gold": ((176, 112, 26), (62, 30, 2)), "red": ((150, 16, 22), (48, 0, 4))}[side]
        D = depth * sc
        side_m = Image.new("L", (w2, h2), 0)
        for k in range(D, 0, -1):
            sm = ImageChops.offset(outer, int(round(k * 0.3)), k)
            side_m = ImageChops.lighter(side_m, sm)
            fr = k / D
            c = tuple(int(near[i] + (far[i] - near[i]) * fr) for i in range(3))
            lay = Image.new("RGBA", (w2, h2), c + (0,)); lay.putalpha(sm)
            out = Image.alpha_composite(out, lay)
        edge = side_m.filter(ImageFilter.MaxFilter(2 * sc + 1))
        el = Image.new("RGBA", (w2, h2), (40, 14, 0, 0)); el.putalpha(edge)
        out = Image.alpha_composite(el, out)
    # outline
    ol = outer.filter(ImageFilter.MaxFilter(2 * sc + 1))
    oll = Image.new("RGBA", (w2, h2), (48, 18, 2, 0)); oll.putalpha(ol)
    out = Image.alpha_composite(out, oll)
    if rim_img is not None:
        out = Image.alpha_composite(out, rim_img)
    out = Image.alpha_composite(out, face_img)
    out = out.resize((w2 // sc, h2 // sc), Image.LANCZOS)
    mask = outer.resize((w2 // sc, h2 // sc), Image.LANCZOS)
    for gx, gy, gs in glints:
        st = star_glint(gs)
        x = int(pad / sc + gx * m.width / sc - gs); y = int(pad / sc + gy * m.height / sc - gs)
        out.alpha_composite(st, (max(0, x), max(0, y)))
    return out, mask


def select_label(size=64):
    """「選べる」 in the pattern-D style: chiselled gold Zen Old Mincho (no sparkle dots)."""
    return facet_text("選べる", FZEN, size, "gold", spacing=10, sparkle=False, glow=12, glow_k=0.7)


# ================================================================ twinkling stars
_STAR_CACHE = {}

def _star_np(size):
    if size not in _STAR_CACHE:
        _STAR_CACHE[size] = np.asarray(star_glint(size), np.float32) / 255
    return _STAR_CACHE[size]

def title_sparkles(box, start=0.9):
    """Twinkle points around a title bounding box (x0, y0, x1, y1): letter corners and edges.
    Each: (x, y, size, period_s, phase, start_s)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    pts = [(0.02, 0.06, 70, 2.2, 0.00), (0.99, 0.10, 64, 2.6, 0.45), (0.37, -0.02, 48, 1.9, 0.70),
           (0.63, 0.98, 46, 2.4, 0.20), (0.86, 1.00, 56, 2.0, 0.85), (0.15, 1.00, 44, 2.8, 0.55),
           (0.52, 0.03, 40, 1.7, 0.30), (0.27, 0.10, 36, 2.3, 0.10), (0.76, 0.05, 42, 2.1, 0.60),
           (0.44, 0.97, 34, 2.5, 0.95)]
    return [(x0 + fx * w, y0 + fy * h, sz, per, ph, start) for fx, fy, sz, per, ph in pts]

def apply_sparkles(acc, t, sparkles):
    """Over-composite twinkling 4-point stars (pulse in size and brightness) onto a float RGBA frame."""
    acc = acc.copy()
    for x, y, sz, per, ph, start in sparkles:
        if t < start:
            continue
        u = ((t - start) / per + ph) % 1.0
        k = max(0.0, math.sin(u * 2 * math.pi)) ** 1.3        # on for half the cycle, smooth
        k *= min(1.0, (t - start) / 0.4)
        if k < 0.03:
            continue
        s = max(6, int(sz * (0.55 + 0.45 * k)))
        st = _star_np(s)
        sh, sw = st.shape[:2]
        xa, ya = int(x - sw / 2), int(y - sh / 2)
        xb, yb = max(0, xa), max(0, ya)
        xe, ye = min(W, xa + sw), min(H, ya + sh)
        if xe <= xb or ye <= yb:
            continue
        src = st[yb - ya:ye - ya, xb - xa:xe - xa]
        a = src[..., 3:4] * k
        dst = acc[yb:ye, xb:xe]
        da = a + dst[..., 3:4] * (1 - a)
        acc[yb:ye, xb:xe, :3] = (src[..., :3] * a + dst[..., :3] * dst[..., 3:4] * (1 - a)) / np.maximum(da, 1e-6)
        acc[yb:ye, xb:xe, 3:4] = da
    return acc

def glyph_box(img, x_center, y_center, thresh=200):
    """Frame-space bbox of the solid glyph pixels of an image placed centred at (x_center, y_center)."""
    a = np.asarray(img)[..., 3] > thresh
    ys, xs = np.where(a)
    ox, oy = int(x_center - img.width / 2), int(y_center - img.height / 2)
    return (ox + xs.min(), oy + ys.min(), ox + xs.max(), oy + ys.max())
