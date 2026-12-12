"""選べる初回料金プラン — LOXデザインの4パターン.

usage:
  python3 make_variants.py <背景.mp4> <出力フォルダ> [A B C D]          # 動画
  python3 make_variants.py <背景.png> <出力フォルダ> preview [A B C D]  # 1コマ確認
  python3 make_variants.py <背景.png> <出力フォルダ> still [A B C D]    # 静止画版（PNG）
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loxfx import *
import loxfx

PLANS = [  # (分, 料金, 指名, バッジ)
    ("60", "1,000", "パネル指名無し", None),
    ("60", "3,000", "パネル指名3人", None),
    ("60＋60", "10,000", "パネル指名3人", "延長確約"),
]
LINE_HEAD = "LINE初回優先受付窓口"
LINE_REST = "から事前にご予約いただくと"
LINE_TAIL = "スムーズなご案内が可能です"
TITLE_G1 = dict(face="gold_chrome", rim=0, depth=9, spacing=4)   # glints are animated (title_sparkles)
TITLE_BOX = None
TITLE_FN = None   # set to a callable returning (RGBA, mask) to swap the B title
LINE_ID = "初回優先LINE@675puvrr"
DRINK = "60分間 缶＆ソフトドリンク、鏡月飲み放題"

def digit_bottom(txt, fpath, size, pad, features=None):
    """y of the digits' bottom edge inside an image made by lux/ornate/facet_text (pad = that function's pad)."""
    f = font(fpath, size)
    _, t, _, _ = f.getbbox(txt, features=features)
    _, _, _, b0 = f.getbbox("0", features=features)
    return pad + (b0 - t) + 2

def price(L, G, x, bottom, num, num_size, kind="lux", yen_size=None, anchor="left", center_y=None):
    """Draw 1,000円 with 円 sitting on the digits' baseline. x = left edge (or centre if anchor='center')."""
    yen_size = yen_size or int(num_size * 0.55)
    if kind == "ornate":
        nt, nm = ornate_text(num, num_size, fpath=FPLAY, features=LNUM, fat_k=0.0, cell_k=0.11); npad = 40; nf = FPLAY
    elif kind == "facet":
        nt, nm = facet_text(num, FPLAY, num_size, "deepgold", features=LNUM, glow=5, glow_k=0.45, sparkle=False, ridge_k=0.5); npad = 40; nf = FPLAY
    else:
        nt, nm = lux_text(num, num_size, fpath=FPLAY, features=LNUM); npad = 36; nf = FPLAY
    if kind == "facet":
        yt, ym = facet_text("円", FZEN, yen_size, "deepgold", glow=5, glow_k=0.45, sparkle=False, ridge_k=0.5); ypad = 40
    else:
        yt, ym = lux_text("円", yen_size); ypad = 36
    nb = digit_bottom(num, nf, num_size, npad, LNUM)
    if center_y is not None:   # centre the digits (not the hanging comma) on center_y
        f0 = font(nf, num_size); _, t0, _, b0 = f0.getbbox("0", features=LNUM)
        bottom = center_y + (b0 - t0) / 2
    nw = nt.width - 2 * npad; yw = yt.width - 2 * ypad
    total = nw + 8 + yw
    x0 = x - total / 2 if anchor == "center" else x
    put(L, G, nt, x0 - npad, bottom - nb, nm, center=False)
    put(L, G, yt, x0 + nw + 8 - ypad, bottom - (yt.height - ypad) + 2, ym, center=False)
    return total

def white(txt, size, stroke=4, glow=0, f=None, **kw):
    return fancy_text(txt, font(f or F800, size), style="white", stroke=stroke, glow=glow, **kw)

def red_strong(txt, size, f=None):
    return fancy_text(txt, font(f or F800, size), style="red", stroke=5, glow=14, stroke_rgb=(255, 236, 200), glow_rgb=(255, 60, 20))

def medallion(D, inner=(88, 40, 10)):
    med = Image.new("L", (D * SS, D * SS), 0); d = ImageDraw.Draw(med)
    d.ellipse((4 * SS, 4 * SS, (D - 4) * SS, (D - 4) * SS), outline=255, width=int(3 * SS))
    d.ellipse((12 * SS, 12 * SS, (D - 12) * SS, (D - 12) * SS), outline=255, width=int(1.3 * SS))
    med = med.resize((D, D), Image.LANCZOS)
    dd = Image.new("L", (D * SS, D * SS), 0); ImageDraw.Draw(dd).ellipse((5 * SS, 5 * SS, (D - 5) * SS, (D - 5) * SS), fill=255)
    dd = dd.resize((D, D), Image.LANCZOS)
    disc = Image.new("RGBA", (D, D), inner + (255,)); disc.putalpha(dd.point(lambda v: int(v * 0.92)))
    return Image.alpha_composite(disc, metal_layer(med, 4))

def minutes(L, G, cx, cy, num, D=124, inner=(88, 40, 10)):
    put(L, G, medallion(D, inner), cx, cy)
    t, _ = white(num, int(D * (0.45 if len(num) < 3 else 0.37)))
    put(L, G, t, cx, cy - D * 0.11)
    t, _ = fancy_text("分", font(F800, int(D * 0.24)), style="cream", stroke=3, glow=0)
    put(L, G, t, cx, cy + D * 0.24)

def line_banner(L, G, txt, size, cy, width=980, style="lux"):
    if style == "lux":
        t, m = lux_text(txt, size)
    else:
        t, m = white(txt, size)
    img, lm = line_title(t, width)
    put(L, G, img, W / 2, cy)

def line_search(L, G, cy, w=900, h=74, text=None):
    bar, bm, tile = search_bar(w, h)
    put(L, G, bar, W / 2, cy, bm)
    t, _ = fancy_text(text or LINE_HEAD, font(F800, 42), style="lime", stroke=0, glow=10, glow_rgb=(120, 255, 60), shadow=False)
    put(L, G, t, W / 2 + tile / 2, cy)

def header_select(L, G, cy, size=60, style="white"):
    if style == "gold":   # pattern-D style, blends with metallic titles
        t, m = select_label(size + 4)
        put(L, G, t, W / 2, cy, m)
    else:
        t, _ = white("選べる", size, stroke=5, glow=14, spacing=8)
        put(L, G, t, W / 2, cy)
    put(L, G, metal_layer(flourish(230, int(size * 0.95))), W / 2 - 270, cy)
    put(L, G, metal_layer(flourish(230, int(size * 0.95), True)), W / 2 + 270, cy)

# ---------------------------------------------------------------- A: 金の唐草数字（10万人突破・1000円の見本）
def build_A():
    layers = []
    L, G = new_layer()
    header_select(L, G, 450)
    t, m = lux_text("初回料金プラン", 122, spacing=4)
    put(L, G, t, W / 2, 552, m)
    layers.append((L, G, 0.15))
    ys = [800, 1015, 1230]
    for i, ((mn, pr, sub, badge), cy) in enumerate(zip(PLANS, ys)):
        L, G = new_layer()
        label = f"{mn}分 ／ {sub}"
        line_banner(L, G, label, 40, cy - 112, width=960)
        price(L, G, W / 2 - (40 if badge else 0), cy + 50, pr, 150 if len(pr) < 6 else 136, kind="ornate", yen_size=80, anchor="center")
        if badge:
            t, m = red_strong("延長確約", 42); put(L, G, t, 935, cy - 20)
            t, m = red_strong("確定", 42); put(L, G, t, 935, cy + 30)
        layers.append((L, G, 0.45 + i * 0.25))
    L, G = new_layer()
    line_search(L, G, 1350)
    t, _ = white(LINE_REST + LINE_TAIL, 33, stroke=3)
    put(L, G, t, W / 2, 1412)
    t, m = lux_text(DRINK, 44)
    put(L, G, t, W / 2, 1464, m)
    layers.append((L, G, 1.2))
    return layers

# ---------------------------------------------------------------- B: 赤×金のボックス（求人の見本）
def short_rule(width=190):
    """Small centred gold rule with a jewel — used between price and designation."""
    m = Image.new("L", (width * SS, 16 * SS), 0); d = ImageDraw.Draw(m)
    y = 8 * SS; c = width * SS / 2
    d.line([(0, y), (c - 14 * SS, y)], fill=255, width=int(1.4 * SS))
    d.line([(c + 14 * SS, y), (width * SS, y)], fill=255, width=int(1.4 * SS))
    d.polygon([(c - 9 * SS, y), (c, y - 6 * SS), (c + 9 * SS, y), (c, y + 6 * SS)], fill=255)
    return metal_layer(m.resize((width, 16), Image.LANCZOS), 3)

def build_B():
    layers = []
    L, G = new_layer()
    header_select(L, G, 445, 60, style="gold")
    t, m = TITLE_FN() if TITLE_FN else deluxe_title("初回料金プラン", 128, **TITLE_G1)
    put(L, G, t, W / 2, 560, m)
    global TITLE_BOX
    TITLE_BOX = glyph_box(t, W / 2, 560)
    layers.append((L, G, 0.15))
    bw, bh, gap = 316, 480, 18
    x0 = W / 2 - (3 * bw + 2 * gap) / 2
    top = 668
    for i, (mn, pr, sub, badge) in enumerate(PLANS):
        L, G = new_layer()
        cx = x0 + bw / 2 + i * (bw + gap)
        box, bm = red_box(bw, bh, header_h=96, alpha=12, ornate=True, edge_alpha=130)
        put(L, G, box, cx, top + bh / 2, bm)
        lab = "＋".join(x + "分" for x in mn.split("＋"))
        t, m = lux_text(lab, 62 if len(lab) < 4 else 44)
        put(L, G, t, cx, top + 50, m)
        t, _ = fancy_text("FIRST VISIT", font(FCIN, 22), style="cream", stroke=0, glow=0, spacing=4)
        put(L, G, t, cx, top + 136)
        price(L, G, cx, None, pr, 76 if len(pr) < 6 else 62, kind="facet", yen_size=40, anchor="center", center_y=top + 218)
        put(L, G, short_rule(), cx, top + 284)
        t, _ = white("パネル", 34, stroke=3)
        put(L, G, t, cx, top + 320)
        t, _ = white(sub.replace("パネル", ""), 42, stroke=3)
        put(L, G, t, cx, top + 366)
        if badge:
            rl = ribbon(None, 230, 52); put(L, G, rl, cx, top + 424)
            t, _ = fancy_text(badge, font(F800, 31), style="yellow", stroke=4, glow=8)
            put(L, G, t, cx, top + 422)
        layers.append((L, G, 0.45 + i * 0.25))
    L, G = new_layer()
    t, m = facet_text(DRINK, FZEN, 44, "deepgold", glow=6, glow_k=0.5, sparkle=False, ridge_k=0.5)
    put(L, G, t, W / 2, 1200, m)
    layers.append((L, G, 1.0))
    L, G = new_layer()
    t, _ = fancy_text("CHOOSE YOUR FIRST PLAN", font(FCIN, 28), style="cream", stroke=0, glow=8, spacing=10)
    put(L, G, t, W / 2, 1258)
    line_search(L, G, 1322, text=LINE_ID)
    t, _ = white("こちらからご予約いただくと", 36, stroke=3); put(L, G, t, W / 2, 1395)
    t, _ = white(LINE_TAIL, 36, stroke=3); put(L, G, t, W / 2, 1440)
    layers.append((L, G, 1.2))
    return layers

# ---------------------------------------------------------------- C: 金の筆文字（新春・参戦の見本）
def build_C():
    layers = []
    L, G = new_layer()
    t, _ = red_strong("＼ 選べる ／", 52)
    put(L, G, t, W / 2, 440)
    t, m = brush_text("初回料金", 210, "gold", fat_k=0.02)
    put(L, G, t, W / 2, 575, m)
    t, m = brush_text("プラン", 120, "gold", fat_k=0.02)
    put(L, G, t, W / 2, 720, m)
    layers.append((L, G, 0.15))
    ys = [850, 975, 1100]
    for i, ((mn, pr, sub, badge), cy) in enumerate(zip(PLANS, ys)):
        L, G = new_layer()
        # left: 60分, centre: price, right: 指名
        t, m = lux_text(f"{mn}分", 60)
        put(L, G, t, 150, cy + 10, m)
        price(L, G, 470, cy + 46, pr, 116 if len(pr) < 6 else 100, kind="lux", yen_size=62, anchor="center")
        t, _ = white(sub.replace("パネル", "パネル\n").split("\n")[0], 30, stroke=3)
        put(L, G, t, 885, cy - 18)
        t, _ = white(sub.replace("パネル", ""), 44, stroke=4)
        put(L, G, t, 885, cy + 26)
        # thin gold rule under each row
        rule = Image.new("L", (980 * SS, 6 * SS), 0)
        ImageDraw.Draw(rule).line([(0, 3 * SS), (980 * SS, 3 * SS)], fill=255, width=int(1.6 * SS))
        put(L, G, metal_layer(rule.resize((980, 6), Image.LANCZOS), 3), W / 2, cy + 62)
        layers.append((L, G, 0.45 + i * 0.25))
    L, G = new_layer()
    t, _ = red_strong("60分＋60分は延長確約", 64)
    put(L, G, t, W / 2, 1205)
    layers.append((L, G, 1.0))
    L, G = new_layer()
    line_banner(L, G, DRINK, 38, 1290, width=1040)
    line_search(L, G, 1362)
    t, _ = white(LINE_REST + LINE_TAIL, 33, stroke=3)
    put(L, G, t, W / 2, 1430)
    layers.append((L, G, 1.3))
    return layers

# ---------------------------------------------------------------- D: ルビーのクリスタル（Special Highlight・卒業の見本）
def build_D():
    layers = []
    L, G = new_layer()
    t, m = facet_text("選べる", FZEN, 64, "gold", spacing=10)
    put(L, G, t, W / 2, 448, m)
    put(L, G, metal_layer(flourish(230, 60)), W / 2 - 270, 448)
    put(L, G, metal_layer(flourish(230, 60, True)), W / 2 + 270, 448)
    t, m = facet_text("初回料金プラン", FZEN, 132, "ruby", spacing=2)
    put(L, G, t, W / 2, 560, m)
    layers.append((L, G, 0.15))
    ys = [745, 905, 1075]
    for i, ((mn, pr, sub, badge), cy) in enumerate(zip(PLANS, ys)):
        L, G = new_layer()
        ch = 140 if not badge else 170
        pl, pm, pad = plaque(950, ch, notch=28, fill_alpha=200, accent=bool(badge))
        put(L, G, pl, W / 2, cy, pm)
        minutes(L, G, 160, cy, mn, D=118, inner=(150, 10, 25))
        price(L, G, 250, None, pr, 104 if len(pr) < 6 else 92, kind="facet", yen_size=58, center_y=cy)
        t, _ = white(sub, 38, stroke=4)
        if badge:
            put(L, G, t, 860, cy - 34)
            t, m = facet_text(badge, FZEN, 46, "ruby")
            put(L, G, t, 860, cy + 32, m)
        else:
            put(L, G, t, 860, cy)
        layers.append((L, G, 0.45 + i * 0.25))
    L, G = new_layer()
    pl, pm, pad = plaque(950, 250, notch=44, fill_alpha=205)
    put(L, G, pl, W / 2, 1345, pm)
    a, _ = fancy_text(LINE_HEAD, font(F800, 40), style="yellow", stroke=4, glow=0)
    b, _ = white("から事前にご予約", 40)
    tot = a.width + b.width - 2 * 22
    xa = W / 2 - tot / 2
    put(L, G, a, xa - 22, 1268 - a.height / 2, center=False)
    put(L, G, b, xa + a.width - 22 - 22, 1268 - b.height / 2, center=False)
    t, _ = white("いただくとスムーズなご案内が可能です", 40)
    put(L, G, t, W / 2, 1323)
    t, m = facet_text(DRINK, FZEN, 44, "gold")
    put(L, G, t, W / 2, 1405, m)
    layers.append((L, G, 1.2))
    return layers

SPARKLE = {"B"}    # twinkling stars around the title
BALANCED = {"B"}   # centred between the logo and "#ミナミの中心地"
BUILDERS = {"A": build_A, "B": build_B, "C": build_C, "D": build_D}
NAMES = {"A": "gold_filigree", "B": "red_boxes", "C": "gold_brush", "D": "ruby_crystal"}

if __name__ == "__main__":
    bg, outdir = sys.argv[1], sys.argv[2]
    prev = len(sys.argv) > 3 and sys.argv[3] == "preview"
    still = len(sys.argv) > 3 and sys.argv[3] == "still"
    which = sys.argv[4:] if (prev or still) else sys.argv[3:]
    which = which or list(BUILDERS)
    os.makedirs(outdir, exist_ok=True)
    for k in which:
        layers = BUILDERS[k]()
        if k in BALANCED:
            layers = balance_layers(layers)
        sparkles = ()
        if k in SPARKLE and TITLE_BOX:
            dy = loxfx.LAST_SHIFT if k in BALANCED else 0
            x0, y0, x1, y1 = TITLE_BOX
            sparkles = title_sparkles((x0, y0 + dy, x1, y1 + dy))
        name = f"lox_first_price_{k}_{NAMES[k]}"
        if prev:
            render(layers, bg, f"{outdir}/{name}.png", preview=100, sparkles=sparkles)
        elif still:   # 静止画版: last frame of the background, no shimmer
            render(layers, bg, f"{outdir}/{name}_still.png", preview=int(DUR * FPS) - 1, shimmer=False, sparkles=sparkles)
        else:
            render(layers, bg, f"{outdir}/{name}.mp4", sparkles=sparkles)
