#!/usr/bin/env python3
"""optional_resize_to_240.py — 素材を 240x240 に一括加工する（任意・手動工程専用）。

使い方: python3 optional_resize_to_240.py <入力フォルダ> <出力フォルダ>

- 画像 (.webp): 400x400 に縮小し、左右 80・上 40・下 120 を切り落として
  240x240 の PNG にする（でか顔の切り取り）。
- 動画 (.mp4): 480x480 を 240x240 に縮小する（ちょうど 1/2）。
- manifest.json は静止画の拡張子を .png に書き換えて複写する。

自動ビルド（step_04）では使わない。自動ビルドはでか顔の切り取りと
動画の縮小を内部で行う。だから、この道具の出力を自動ビルドの
avatarfile として使ってはいけない。静止画が二重に切り取られてしまう。
使う場面は、step_02_extract_frames.py を単体で使う手動工程だけである。
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image


def crop_face_image(src: Path, dst: Path) -> None:
    with Image.open(src) as im:
        converted = im.convert("RGB")
    converted = converted.resize((400, 400), Image.LANCZOS)
    converted = converted.crop((80, 40, 400 - 80, 400 - 120))
    converted.save(dst)


def shrink_video(src: Path, dst: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src),
         "-vf", "scale=240:240:flags=lanczos", "-c:v", "libx264", "-crf", "18",
         "-pix_fmt", "yuv420p", "-an", str(dst)],
        check=True)


def main() -> int:
    if len(sys.argv) < 3:
        print("使い方: python3 optional_resize_to_240.py <入力フォルダ> <出力フォルダ>")
        return 1
    src_dir, dst_dir = Path(sys.argv[1]), Path(sys.argv[2])
    if not src_dir.is_dir():
        print(f"入力フォルダが見つかりません: {src_dir}", file=sys.stderr)
        return 1
    dst_dir.mkdir(parents=True, exist_ok=True)
    processed = 0
    for src in sorted(src_dir.iterdir()):
        suffix = src.suffix.lower()
        if suffix == ".webp":
            dst = dst_dir / (src.stem + ".png")
            crop_face_image(src, dst)
            print(dst.name)
            processed += 1
        elif suffix == ".mp4":
            dst = dst_dir / src.name
            shrink_video(src, dst)
            print(dst.name)
            processed += 1
        elif src.name == "manifest.json":
            data = json.loads(src.read_text(encoding="utf-8"))
            for system in data.get("systems", {}).values():
                still = system.get("still", "")
                if still.lower().endswith(".webp"):
                    system["still"] = still[:-5] + ".png"
            (dst_dir / src.name).write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            print(src.name)
            processed += 1
    if processed == 0:
        print(f"加工する素材がありませんでした: {src_dir}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
