"""初回料金プランのタイトル候補（金・赤）。make_title_options で使う。"""
from loxfx import deluxe_title

G = [(0.02, 0.08, 46), (0.985, 0.1, 38)]   # lens glints at the first / last letter
OPTIONS = {
    "G1": ("金の鏡面・立体",       dict(face="gold_chrome", rim=0, depth=9, glints=G)),
    "G2": ("金箔＋金の太縁",       dict(face="gold_leaf", rim=7, depth=9, mottle=0.25, glints=G)),
    "G3": ("金の鏡面＋赤の縁",     dict(face="gold_chrome", rim=6, rim_style="red", depth=8, side="red", glints=G)),
    "R1": ("赤の鏡面・立体",       dict(face="red_chrome", rim=0, depth=9, glints=G)),
    "R2": ("赤＋金の太縁",         dict(face="red_lacquer", rim=7, depth=9, glints=G)),
    "R3": ("金から赤のグラデ＋金の縁", dict(face="red_gold", rim=5, depth=8, glints=G)),
}

def title(key, txt="初回料金プラン", size=128):
    return deluxe_title(txt, size, spacing=4, **OPTIONS[key][1])
