#!/usr/bin/env python3
"""doctor.py - 作成前に必要なものが揃っているかを確認する。

使い方:
  python3 doctor.py

確認するもの:
  Python の版、Pillow、ffmpeg と ffprobe、里々のファイルとハッシュ、
  avatar.json（素材の宣言）、avatarfile/manifest.json（素材一式の対応表）。
avatar.json と manifest.json が無いことは、素材を作る段階では問題になる。
ただし道具そのものの不足とは区別して表示する。
終了コードは、道具の不足があるときに 1 になる。
"""

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    fails = 0

    def report(ok: bool, label: str, detail: str = "") -> None:
        nonlocal fails
        mark = "OK  " if ok else "NG  "
        print(f"{mark} {label}" + (f" - {detail}" if detail else ""))
        if not ok:
            fails += 1

    report(sys.version_info >= (3, 9), "Python 3.9以上", sys.version.split()[0])

    try:
        import PIL

        report(True, "Pillow", PIL.__version__)
    except ImportError:
        report(False, "Pillow", "入っていません。uv を使う場合は kit/README.md を見てください")

    for name in ("ffmpeg", "ffprobe"):
        found = shutil.which(name)
        report(found is not None, name, found or "見つかりません")

    satori = HERE / "satori"
    for fname in ("satori.dll", "satori_license.txt", "README-satori.txt"):
        report((satori / fname).is_file(), f"satori/{fname}")

    readme = satori / "README-satori.txt"
    dll = satori / "satori.dll"
    if readme.is_file() and dll.is_file():
        text = readme.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"[0-9a-f]{64}", text)
        if m:
            actual = hashlib.sha256(dll.read_bytes()).hexdigest()
            report(actual == m.group(0), "satori.dll のSHA-256", "README-satori.txt の記載と一致します" if actual == m.group(0) else f"一致しません: {actual}")
        else:
            report(False, "satori.dll のSHA-256", "README-satori.txt にハッシュが見つかりません")

    avatar = HERE / "avatar.json"
    if avatar.is_file():
        try:
            data = json.loads(avatar.read_text(encoding="utf-8"))
            states = sorted((data.get("video_variants") or {}).keys())
            report(bool(data.get("name") and data.get("image_path") and states),
                   "avatar.json", f"name={data.get('name')} 状態={','.join(states)}")
        except Exception as e:  # noqa: BLE001 - 利用者向けの表示が目的
            report(False, "avatar.json", f"読み込めません: {e}")
    else:
        print("WARN avatar.json がまだありません。素材の宣言を作る段階で必要です。書き方は avatar.example.json を見てください")

    manifest = HERE / "avatarfile" / "manifest.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            systems = data.get("systems") or {}
            report("light" in systems and "dark" in systems,
                   "avatarfile/manifest.json", f"系統={','.join(sorted(systems))} 別名={data.get('aliases') or 'なし'}")
        except Exception as e:  # noqa: BLE001
            report(False, "avatarfile/manifest.json", f"読み込めません: {e}")
    else:
        print("WARN avatarfile/manifest.json がまだありません。step_01_prepare_materials.py の実行後にできます")

    print(f"\n結果: {'すべてOK' if fails == 0 else str(fails) + '件の不足'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
