#!/usr/bin/env python3
"""step_03_apply_frame_and_lamp.py — コマ画像に外側（枠）を合成して、シェルの画像にする。

使い方:
  python3 step_03_apply_frame_and_lamp.py <形> <系統> <入力フォルダ> <出力フォルダ>
  形:   square（四角） / circle（丸）
  系統: light / dark

枠付きの自動ビルド（step_04_build_framed_ghosts.py）が、この道具を自動で呼ぶ。
枠なしの自動ビルドはこの道具を呼ばない。

大（本体側）240x240、小（システム側）120x120。
絵は 240 全面に置き、枠は絵の縁に重ねる（絵の倍率 1/2 を保つ）。
意匠は紺（INK）の帯、その内側に
水色（KEY）の細線。銘板は付けない。

  大・丸:   INK リング半径 108〜120、KEY リング 105〜108
  大・四角: INK 帯 12（角半径 24/12）、KEY 線 12〜15
  小・丸:   INK リング半径 50〜60、KEY リング 47〜50、背景円 47
  小・四角: INK 帯 10（角半径 16/6）、KEY 線 10〜13、背景は内側 13 から

入力フォルダには step_02_extract_frames.py の出力（240x240 のコマ surface<番号>.png と、
でか顔の面 surface1.png / surface6.png）が入っている前提。
本体側0〜8の入力が1つでも欠ければ、作れた面は書き出すが最後にエラーを返す。
基本サーフェス（surface0.png など）は、各面の先頭コマの合成で作る。

システム側（10〜18）は素材が無いので、この道具が描く。
  10: 消灯（ランプの星・沈んだ状態）
  11: 点灯（星の脈動 6コマ、コマは 1180〜1185）
  12〜18: 11 と同じ（点灯の静止画）
"""

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

SS = 4
INK = (20, 38, 60, 255)
KEY = (168, 216, 234, 255)
LAMP_SCALES = [0.85, 1.0, 1.15, 1.0, 0.85, 1.0]

SYS_BG = {"light": (238, 244, 248, 255), "dark": (10, 20, 31, 255)}
SYS_STAR = {
    "light": {"off_core": (125, 153, 173, 255), "off_arm": (160, 182, 199, 255),
              "on_core": (191, 233, 247, 255), "on_arm": (87, 182, 217, 255)},
    "dark": {"off_core": (51, 80, 107, 255), "off_arm": (38, 62, 86, 255),
             "on_core": (159, 216, 242, 255), "on_arm": (61, 126, 166, 255)},
}


def block_of(num: int) -> int:
    return 1000 + num * 100 if num <= 8 else 1080 + (num - 10) * 100


# ---------- マスクとリング ----------

def rounded_mask(w, h, radius, inset=0, ss=SS):
    W, H = w * ss, h * ss
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    i = inset * ss
    r = radius * ss
    d.rounded_rectangle([i, i, W - i - 1, H - i - 1], radius=r, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def rounded_ring(w, h, o_inset, o_r, i_inset, i_r, color):
    ring = ImageChops.subtract(
        rounded_mask(w, h, o_r, o_inset), rounded_mask(w, h, i_r, i_inset))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (w, h), color), (0, 0), ring)
    return layer


def disc_mask(size, radius, ss=SS):
    W = size * ss
    m = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(m)
    r = radius * ss
    c = W // 2
    d.ellipse([c - r, c - r, c + r - 1, c + r - 1], fill=255)
    return m.resize((size, size), Image.LANCZOS)


def disc_ring(size, outer_r, inner_r, color):
    ring = ImageChops.subtract(disc_mask(size, outer_r), disc_mask(size, inner_r))
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (size, size), color), (0, 0), ring)
    return layer


def draw_star(d, cx, cy, scale, core_color, arm_color, ss=SS):
    L = int(30 * scale) * ss
    T = 12 * ss
    C = 10 * ss
    d.rectangle([cx - L, cy - T // 2, cx + L, cy + T // 2], fill=arm_color)
    d.rectangle([cx - T // 2, cy - L, cx + T // 2, cy + L], fill=arm_color)
    diag = int(15 * scale) * ss
    ds = 4 * ss
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * diag, cy + sy * diag
            d.rectangle([x - ds, y - ds, x + ds, y + ds], fill=arm_color)
    d.rectangle([cx - C, cy - C, cx + C, cy + C], fill=core_color)


# ---------- 本体側の合成（240x240） ----------

def compose_main_circle(src_img):
    S = 240
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    canvas.paste(src_img.convert("RGB").convert("RGBA"), (0, 0), disc_mask(S, 120))
    canvas.alpha_composite(disc_ring(S, 108, 105, KEY))
    canvas.alpha_composite(disc_ring(S, 120, 108, INK))
    return canvas


def compose_main_square(src_img):
    S = 240
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    canvas.paste(src_img.convert("RGB").convert("RGBA"), (0, 0),
                 rounded_mask(S, S, 24, 0))
    canvas.alpha_composite(rounded_ring(S, S, 12, 12, 15, 9, KEY))
    canvas.alpha_composite(rounded_ring(S, S, 0, 24, 12, 12, INK))
    return canvas


# ---------- システム側の描画（120x120） ----------

def _sys_star(canvas, tone, on, scale):
    cols = SYS_STAR[tone]
    core = cols["on_core"] if on else cols["off_core"]
    arm = cols["on_arm"] if on else cols["off_arm"]
    if not on:
        scale = 1.0
    d = ImageDraw.Draw(canvas)
    c = canvas.width // 2
    draw_star(d, c, c, scale, core, arm)


def compose_sys_circle(tone, on, scale=1.0):
    S = 120
    W = S * SS
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg.paste(Image.new("RGBA", (S, S), SYS_BG[tone]), (0, 0), disc_mask(S, 47))
    canvas.alpha_composite(bg.resize((W, W), Image.LANCZOS))
    canvas.alpha_composite(disc_ring(S, 50, 47, KEY).resize((W, W), Image.LANCZOS))
    canvas.alpha_composite(disc_ring(S, 60, 50, INK).resize((W, W), Image.LANCZOS))
    _sys_star(canvas, tone, on, scale)
    return canvas.resize((S, S), Image.LANCZOS)


def compose_sys_square(tone, on, scale=1.0):
    S = 120
    W = S * SS
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg.paste(Image.new("RGBA", (S, S), SYS_BG[tone]), (0, 0),
             rounded_mask(S, S, 3, 13))
    canvas.alpha_composite(bg.resize((W, W), Image.LANCZOS))
    canvas.alpha_composite(
        rounded_ring(S, S, 10, 6, 13, 3, KEY).resize((W, W), Image.LANCZOS))
    canvas.alpha_composite(
        rounded_ring(S, S, 0, 16, 10, 6, INK).resize((W, W), Image.LANCZOS))
    _sys_star(canvas, tone, on, scale)
    return canvas.resize((S, S), Image.LANCZOS)


# ---------- 本体 ----------

def main() -> int:
    if len(sys.argv) < 5:
        print("使い方: python3 step_03_apply_frame_and_lamp.py <square|circle> <light|dark> <入力フォルダ> <出力フォルダ>")
        return 1
    shape, tone = sys.argv[1], sys.argv[2]
    indir, outdir = Path(sys.argv[3]), Path(sys.argv[4])
    if not indir.is_dir():
        print(f"入力フォルダが見つかりません: {indir}")
        return 1
    if shape not in ("square", "circle") or tone not in ("light", "dark"):
        print("形は square / circle、系統は light / dark で指定してください。")
        return 1
    outdir.mkdir(parents=True, exist_ok=True)
    compose_main = compose_main_square if shape == "square" else compose_main_circle
    compose_sys = compose_sys_square if shape == "square" else compose_sys_circle

    made, missing = [], []
    for num in range(9):
        block = block_of(num)
        frames = sorted(
            (p for p in indir.glob("surface*.png")
             if p.stem[7:].isdigit() and block <= int(p.stem[7:]) < block + 80),
            key=lambda p: int(p.stem[7:]))
        still = indir / f"surface{num}.png"
        if frames:
            for src in frames:
                with Image.open(src) as im:
                    compose_main(im).save(outdir / src.name)
            with Image.open(frames[0]) as im:
                compose_main(im).save(outdir / f"surface{num}.png")
            made.append(f"{num}（動画 {len(frames)} コマ＋基本）")
        elif still.exists():
            with Image.open(still) as im:
                compose_main(im).save(outdir / f"surface{num}.png")
            made.append(f"{num}（でか顔）")
        else:
            missing.append(num)

    compose_sys(tone, False).save(outdir / "surface10.png")
    on_img = compose_sys(tone, True, 1.0)
    on_img.save(outdir / "surface11.png")
    for i, scale in enumerate(LAMP_SCALES):
        compose_sys(tone, True, scale).save(outdir / f"surface{block_of(11) + i}.png")
    for num in range(12, 19):
        shutil.copyfile(outdir / "surface11.png", outdir / f"surface{num}.png")
    made.append("10（消灯）, 11（点灯＋脈動6コマ）, 12〜18（11と同じ）")

    print(f"step_03_apply_frame_and_lamp: {shape} / {tone}")
    print(f"  作った面: {', '.join(made)}")
    if missing:
        print(f"  入力が無く作れなかった本体側: {missing}")
    print(f"  出力: {outdir}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
