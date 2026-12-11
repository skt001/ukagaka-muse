#!/usr/bin/env python3
"""step_02_extract_frames.py — 素材を1サーフェス分の画像にばらばらにする。

使い方:
  python3 step_02_extract_frames.py <サーフェス番号> <素材ファイル> [出力フォルダ]

この道具は単体でも使うが、自動ビルド（step_04）から部品として呼ぶのが標準である。

素材が動画なら、ffmpeg の fps=10,scale=240:240:flags=lanczos で
コマを切り出す。10fps 切り出しと 100ms の wait が対応し、
再生速度は元の動画の実時間になる。
コマ数は動画の長さで決まる（ライト 5.00 秒 → 50 コマ、
ダーク 8.00 秒 → 80 コマ）。
ただし台の容量は本体側が80コマ、システム側が20コマまでであり、
これを超える動画はエラーにして書き出さない。
切り出したコマは surface<コマ番号>.png として出力フォルダに書き出し、
あわせて surfaces.txt に貼るアニメーション定義の断片を表示する。
素材が静止画なら、大きさを変えずに surface<番号>.png として書き出す。
でか顔への切り抜きはこの道具では行わない。自動ビルドの face_image か、
手動工程の optional_resize_to_240.py が行う。

サーフェス番号で変わるのはコマ番号の台だけであり、作り方は全部同じ。
各100番台のうち、本体側（0〜8）は 0〜79 の80枠、システム側（10〜18）は
80〜99 の20枠を使う。
  0→1000、 1→1100、 2→1200、 3→1300、 4→1400、 5→1500、 6→1600、 7→1700、 8→1800
  10→1080、11→1180、12→1280、13→1380、14→1480、15→1580、16→1680、17→1780、18→1880
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

WAIT_MS = 100
IMAGE_SUFFIXES = {".png", ".webp", ".jpg", ".jpeg", ".bmp"}


def extract_frames(video: Path, outdir: Path, block: int) -> int:
    """動画から fps=10,scale=240:240 でコマを切り出し、台番号で並べる。"""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(video),
             "-vf", "fps=10,scale=240:240:flags=lanczos",
             "-q:v", "1", "-y", str(Path(tmp) / "frame_%03d.png")],
            check=True,
        )
        frames = sorted(
            Path(tmp).glob("frame_*.png"),
            key=lambda p: int(p.stem.rsplit("_", 1)[1]))
        capacity = 20 if block % 100 == 80 else 80
        if not frames:
            raise ValueError(
                f"動画からコマを切り出せませんでした: {video}（台 {block}）")
        if len(frames) > capacity:
            raise ValueError(
                f"コマ数が台の容量を超えました: {len(frames)} コマ中 {capacity} コマまで、"
                f"台 {block}、動画 {video}")
        for i, frame in enumerate(frames):
            shutil.move(frame, outdir / f"surface{block + i}.png")
    return len(frames)


def main() -> int:
    if len(sys.argv) < 3:
        print("使い方: python3 step_02_extract_frames.py <サーフェス番号> <素材ファイル> [出力フォルダ]")
        return 1

    try:
        num = int(sys.argv[1])
    except ValueError:
        print("サーフェス番号は整数で指定してください。")
        return 1
    material = Path(sys.argv[2])
    outdir = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(".")
    outdir.mkdir(parents=True, exist_ok=True)

    if not (0 <= num <= 8 or 10 <= num <= 18):
        print(f"サーフェス {num} は範囲外です。定義済み: 0..8, 10..18")
        return 1

    if not material.exists():
        print(f"素材が見つかりません: {material}")
        return 1

    if material.suffix.lower() in IMAGE_SUFFIXES:
        out = outdir / f"surface{num}.png"
        with Image.open(material) as im:
            im.convert("RGB").save(out)
        print(f"surface{num}: 静止画 -> {out}")
        return 0

    if num <= 8:
        block = 1000 + num * 100
    else:
        block = 1080 + (num - 10) * 100
    n = extract_frames(material, outdir, block)

    print(f"surface{num}: {material.name} から {n} コマ（always, {WAIT_MS}ms）")
    print(f"  出力: surface{block}.png .. surface{block + n - 1}.png （{outdir}）")
    print("--- surfaces.txt 断片 ---")
    print("animation0.interval,always")
    for i in range(n):
        print(f"animation0.pattern{i},overlay,{block + i},{WAIT_MS},0,0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
