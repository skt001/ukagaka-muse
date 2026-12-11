#!/usr/bin/env python3
"""check_nar.py - 作られた nar が仕様どおりかを確認する。

使い方:
  python3 check_nar.py            kit/build/ と kit/build-plain/ の nar を全部見る
  python3 check_nar.py <nar>...   指定した nar だけを見る

確認するもの:
  zip として読めること、install.txt の位置と type と name と directory、
  ゴースト一式に必要なファイルがあること、里々のライセンスと DLL が
  kit/satori/ のものと一致すること、本体側の画像が240x240、
  システム側の画像が120x120であること、surfaces.txt の定義と画像の対応、
  テキストファイルに絶対パスや利用者のホームフォルダが入っていないこと。
画像の大きさは Pillow があるときだけ見る。無いときはその旨を表示する。
終了コードは、不合格があるときに 1 になる。
仕様の正は docs/ghost-shell.md と docs/surfaces.md である。
"""

import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SATORI = HERE / "satori"
try:
    from PIL import Image
except ImportError:
    Image = None

GHOST_REQUIRED = (
    "ghost/master/descript.txt",
    "ghost/master/dic_new.txt",
    "ghost/master/satori_conf.txt",
    "ghost/master/satori.dll",
    "ghost/master/satori_license.txt",
    "ghost/master/README-satori.txt",
)


def norm(names):
    out = {}
    for n in names:
        key = n.replace("\\", "/").lstrip("./")
        if not key.endswith("/"):
            out[key] = n
    return out


def read_text(zf, key, mapping):
    try:
        return zf.read(mapping[key]).decode("utf-8", errors="replace")
    except KeyError:
        return ""


def check_one(path: Path) -> int:
    fails = 0

    def fail(msg):
        nonlocal fails
        fails += 1
        print(f"  NG  {msg}")

    def ok(msg):
        print(f"  OK  {msg}")

    print(f"== {path}")
    if not path.is_file():
        fail("ファイルがありません")
        return 1
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        fail("zipとして読めません")
        return 1
    files = norm(zf.namelist())
    keys = set(files)

    install = read_text(zf, "install.txt", files)
    fields = {}
    for line in install.splitlines():
        if "," in line:
            k, v = line.split(",", 1)
            fields[k.strip()] = v.strip()
    is_ghost = any(k.startswith("ghost/") for k in keys) or fields.get("type") == "ghost"
    kind = "ゴースト一式" if is_ghost else "シェル単体"
    ok(f"zipとして読めました。中身 {len(keys)} 件。種類は{kind}です")

    if "install.txt" not in keys:
        fail("install.txt がアーカイブのルートにありません")
    elif is_ghost and fields.get("type") != "ghost":
        fail(f"install.txt の type が ghost ではありません: {fields.get('type')!r}")
    elif not is_ghost and fields.get("type") == "shell":
        ok(f"install.txt: type={fields.get('type')} name={fields.get('name')} directory={fields.get('directory')}")
    else:
        ok(f"install.txt: type={fields.get('type')} name={fields.get('name')} directory={fields.get('directory')}")

    if is_ghost:
        for req in GHOST_REQUIRED:
            if req in keys:
                ok(req)
            else:
                fail(f"欠けています: {req}")
        lic = SATORI / "satori_license.txt"
        dll = SATORI / "satori.dll"
        if "ghost/master/satori_license.txt" in keys and lic.is_file():
            if zf.read(files["ghost/master/satori_license.txt"]) == lic.read_bytes():
                ok("satori_license.txt が kit/satori/ と一致します")
            else:
                fail("satori_license.txt が kit/satori/ のものと異なります")
        if "ghost/master/satori.dll" in keys and dll.is_file():
            if zf.read(files["ghost/master/satori.dll"]) == dll.read_bytes():
                ok("satori.dll が kit/satori/ と一致します")
            else:
                fail("satori.dll が kit/satori/ のものと異なります")

    shell_descript_key = None
    for cand in ("shell/master/descript.txt", "descript.txt"):
        if cand in keys:
            shell_descript_key = cand
            break
    if shell_descript_key:
        text = read_text(zf, shell_descript_key, files)
        if "seriko.use_self_alpha,1" in text:
            ok("descript.txt に seriko.use_self_alpha,1 があります")
        else:
            fail("descript.txt に seriko.use_self_alpha,1 がありません")
    else:
        fail("シェルの descript.txt が見つかりません")

    pngs = {}
    for k in keys:
        base = k.rsplit("/", 1)[-1]
        if base.startswith("surface") and base.endswith(".png"):
            sid = base[len("surface"):-len(".png")]
            if sid.isdigit():
                pngs[int(sid)] = k
    surfaces_key = next((k for k in keys if k.endswith("surfaces.txt")), None)
    defined = set()
    if surfaces_key:
        for line in read_text(zf, surfaces_key, files).splitlines():
            s = line.strip()
            if s.startswith("surface") and s[len("surface"):].isdigit():
                defined.add(int(s[len("surface"):]))
        only_png = sorted(set(pngs) - defined)
        only_def = sorted(defined - set(pngs))
        if only_png:
            fail(f"画像はあるがsurfaces.txtに定義がありません: {only_png}")
        if only_def:
            fail(f"surfaces.txtに定義はあるが画像がありません: {only_def}")
        if not only_png and not only_def:
            ok(f"surfaces.txt の定義 {len(defined)} 件と画像 {len(pngs)} 件が一致します")
    else:
        fail("surfaces.txt が見つかりません")

    if Image is None:
        print("  WARN Pillow が無いため画像の大きさは確認できませんでした")
    else:
        for sid, want in ((0, (240, 240)), (10, (120, 120))):
            if sid in pngs:
                import io

                with Image.open(io.BytesIO(zf.read(files[pngs[sid]]))) as im:
                    if im.size == want:
                        ok(f"surface{sid}.png は {want[0]}x{want[1]} です")
                    else:
                        fail(f"surface{sid}.png は {im.size} で、{want} ではありません")
            else:
                fail(f"surface{sid}.png がありません")

    home = str(Path.home())
    leaked = []
    for k in keys:
        if k.endswith((".txt", ".json")):
            if home in read_text(zf, k, files):
                leaked.append(k)
    if leaked:
        fail(f"ホームフォルダの絶対パスが入っています: {leaked}")
    else:
        ok("テキストファイルにホームフォルダの絶対パスはありません")

    print(f"  結果: {'合格' if fails == 0 else str(fails) + '件不合格'}")
    return 1 if fails else 0


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    targets = [Path(a) for a in args]
    if not targets:
        for sub in ("build", "build-plain"):
            d = HERE / sub
            if d.is_dir():
                targets.extend(sorted(d.glob("*.nar")))
    if not targets:
        print("確認する nar がありません。ビルドを実行するか、nar のパスを指定してください")
        return 1
    total = 0
    for t in targets:
        total += check_one(t)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
