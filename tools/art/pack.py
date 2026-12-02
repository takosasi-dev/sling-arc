# tools/art/render.py が描き出した PNG を、ゲームで使う形にして assets/art/ に置く。
# 使い方: python tools/art/pack.py <render.py の出力フォルダ> [--hero <blendkit の hero.py>]
#   planet-0..4(256)・goal(300)・probe(80)・pad(256×128)・deep(720×1280、背景は透明。.import で圧縮する)→ そのまま
#   --hero を付けると、README の見出し(docs/hero.png)とアイコン(assets/art/icon.png)も組む。
#   題材は render.py の promo-hero.png・promo-icon.png、見出しの背景は奥の岩を宇宙の色に重ねた物。
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "art"
TOP = (5, 8, 20)  # ui/shaders/space.gdshader の top_color・bottom_color
BOTTOM = (13, 6, 28)
ACCENT = "#6bdbff"  # Kit.C_ACCENT


def main():
    src = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for n in ("planet-0", "planet-1", "planet-2", "planet-3", "planet-4", "goal", "probe", "pad", "deep"):
        im = Image.open(src / f"{n}.png").convert("RGBA")
        im.save(OUT / f"{n}.png", optimize=True)
        print(n, im.size, (OUT / f"{n}.png").stat().st_size)
    if "--hero" in sys.argv:
        promo(src, Path(sys.argv[sys.argv.index("--hero") + 1]))
    return 0


def promo(src, hero_py):
    deep = Image.open(src / "deep.png").convert("RGBA")
    bg = Image.new("RGBA", deep.size)
    for y in range(deep.height):
        k = y / (deep.height - 1)
        bg.paste(tuple(round(TOP[i] + (BOTTOM[i] - TOP[i]) * k) for i in range(3)) + (255,), (0, y, deep.width, y + 1))
    faint = deep.copy()
    faint.putalpha(deep.getchannel("A").point(lambda v: int(v * 0.6)))
    bg.alpha_composite(faint)
    bgimg = src / "hero-bg.png"
    bg.convert("RGB").save(bgimg)
    py = sys.executable
    subprocess.run([py, str(hero_py), "hero", str(src / "promo-hero.png"), str(ROOT / "docs" / "hero.png"),
                    "--title", "SlingArc", "--tag", "惑星の重力で、軌道を曲げて入れる", "--sub", "ブラウザで遊べる、5 ホールの打数勝負",
                    "--accent", ACCENT, "--bg", "#0a1030,#05081a", "--bgimg", str(bgimg)], check=True)
    subprocess.run([py, str(hero_py), "icon", str(src / "promo-icon.png"), str(OUT / "icon.png"),
                    "--accent", ACCENT, "--bg", "#141c48,#05081a", "--size", "256"], check=True)
    print("hero", (ROOT / "docs" / "hero.png").stat().st_size, "icon", (OUT / "icon.png").stat().st_size)


if __name__ == "__main__":
    sys.exit(main())
