"""タイトル候補をパターンBにはめた静止画を書き出す.
usage: python3 make_title_options.py <背景の静止画.png> <出力フォルダ> [G1 G2 ...]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_variants as mv
from loxfx import render, balance_layers, Image
from title_options import OPTIONS, title

bg, outdir = sys.argv[1], sys.argv[2]
keys = sys.argv[3:] or list(OPTIONS)
os.makedirs(outdir, exist_ok=True)
for k in keys:
    mv.TITLE_FN = lambda k=k: title(k)
    layers = balance_layers(mv.build_B())
    png = f"{outdir}/title_{k}.png"
    render(layers, bg, png, preview=239, shimmer=False)
    Image.open(png).convert("RGB").save(png[:-4] + ".jpg", quality=93); os.remove(png)
    print(k, OPTIONS[k][0])
