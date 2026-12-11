#!/usr/bin/env python3
"""step_04_build_framed_ghosts.py — 枠付き4種を組む（流れ作業）。

step_01_prepare_materials.py の出力（avatarfile/manifest.json）を読み、
step_02_extract_frames.py の切り出し（fps=10,scale=240:240:flags=lanczos）でコマにし、
step_03_apply_frame_and_lamp.py で枠とランプを合成し、
descript / surfaces.txt / 辞書 / install を揃えて、
シェルとゴースト一式のフォルダと nar を build/ に作る。
枠なしの自動ビルドは step_04_build_plain_ghosts.py であり、どちらか一方を選ぶ。

作るのは4種（四角・丸 × 白・黒）。ゴースト名は manifest の name から作る。
大 240x240、小 120x120。ライト本体 50コマ×100ms、ダーク本体 80コマ×100ms、
小さい方の点灯は 6コマ×500ms。番号は本体 0〜79、システム 80〜99。
"""

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from step_02_extract_frames import extract_frames

HERE = Path(__file__).resolve().parent
AVATARFILE = HERE / "avatarfile"
BUILD = HERE / "build"
SATORI_SRC = HERE / "satori"

def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "muse"


def sets_for(name):
    base = slugify(name)
    return [
        ("square", "light", f"{name} Square Light", f"{base}-square-light"),
        ("square", "dark", f"{name} Square Dark", f"{base}-square-dark"),
        ("circle", "light", f"{name} Circle Light", f"{base}-circle-light"),
        ("circle", "dark", f"{name} Circle Dark", f"{base}-circle-dark"),
    ]
VIDEO_MAP = {0: "idle", 2: "milestone_level_up", 3: "making_something",
             4: "making_something", 5: "milestone_level_up",
             7: "working", 8: "working"}
STILL_SET = {1, 6}
EXPRESSIONS = {0: "素", 1: "照れ", 2: "驚き", 3: "不安", 4: "落ち込み",
               5: "微笑み", 6: "目閉じ", 7: "怒り", 8: "冷笑"}
BODY_WAIT = 100
LAMP_WAIT = 500
LAMP_FRAMES = 6


def block_of(num):
    return 1000 + num * 100 if num <= 8 else 1080 + (num - 10) * 100


def run_command(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        sys.exit(f"失敗: {' '.join(str(c) for c in cmd)}")
    print(r.stdout, end="")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def face_image(still_path):
    im = Image.open(still_path).convert("RGB")
    im = im.resize((400, 400), Image.LANCZOS)
    return im.crop((80, 40, 400 - 80, 400 - 120))


def surfaces_txt(shape, frame_counts):
    if shape == "square":
        body_col = "collisionex0,Window,rect,0,0,240,240"
        sys_col = "collisionex0,Window,rect,0,0,120,120"
    else:
        body_col = "collisionex0,Window,circle,120,120,120"
        sys_col = "collisionex0,Window,circle,60,60,60"
    lines = ["charset,UTF-8", "", "descript", "{", "version,1", "}", ""]

    def emit_surface(sid, extra):
        lines.append(f"surface{sid}")
        lines.append("{")
        lines.append(f"element0,base,surface{sid}.png,0,0")
        lines.extend(extra)
        lines.append("}")
        lines.append("")

    def animation_patterns(block_start, n, wait):
        out = ["animation0.interval,always"]
        for i in range(n):
            out.append(f"animation0.pattern{i},overlay,{block_start + i},{wait},0,0")
        return out

    for num in range(9):
        if num in VIDEO_MAP:
            n = frame_counts[num]
            emit_surface(num, animation_patterns(block_of(num), n, BODY_WAIT) + [body_col])
            for i in range(n):
                emit_surface(block_of(num) + i, [])
        else:
            emit_surface(num, [body_col])
    emit_surface(10, [sys_col])
    emit_surface(11, animation_patterns(block_of(11), LAMP_FRAMES, LAMP_WAIT) + [sys_col])
    for i in range(LAMP_FRAMES):
        emit_surface(block_of(11) + i, [])
    for num in range(12, 19):
        emit_surface(num, [sys_col])
    return "\n".join(lines)


def dictionary_text():
    # 本体側のダブルクリックは素材の実体で5パターンのモーション。
    # でか顔は性質が違うので最初に置く。
    # connecting は idle と、waiting_for_subagents は working と同一素材。
    # waking は宣言外で使っていないので入れない。
    # 相方側のダブルクリックはリンク。メールを書くは Gmail の新規作成を開く。
    # ランプは、どちらかが喋る間だけ点灯し、会話が終わると暗くなる。
    # メニューは相方側のバルーンに出す。選択肢は \q で書き、
    # スコープ切り替えだけの行による空行を避ける。
    motion_items = [
        ("こっち来て", "ComeHere", 1),
        ("待機中を見る", "ViewIdle", 0),
        ("製造中を見る", "ViewMaking", 3),
        ("調査中を見る", "ViewWorking", 7),
        ("レベルアップ", "LevelUp", 2),
    ]
    link_items = [
        ("muse.aiを開く", "OpenMuse", "https://muse.ai/"),
        ("メールを読む", "ReadMail", "https://mail.google.com/mail/u/0/#inbox"),
        ("メールを書く", "WriteMail", "https://mail.google.com/mail/u/0/#compose"),
    ]
    parts = [
        "＊OnBoot\n"
        "\\1\\s[11]\\0\\s[2]\\_w[2500]\\1\\s[10]\\0\\s[0]\\e\n",
        "＊OnBalloonClose\n"
        "\\0\\s[0]\\1\\s[10]\\e\n",
        "＊OnMouseClick\n"
        "＞CloseBalloon\t（R5）＝＝０\n",
        "＊CloseBalloon\n"
        "\\0\\c\\b[-1]\\s[0]\\1\\c\\b[-1]\\s[10]\\e\n",
        "＊OnMouseDoubleClick\n"
        "＞MotionMenu\t（R3）＝＝０\n"
        "＞LinkMenu\t（R3）＝＝１\n",
    ]
    motion_menu = "\\1\\b[0]\\s[11]" + "\\n".join(
        f"\\q[{label},{ident}]" for label, ident, _num in motion_items
    )
    parts.append(f"＊MotionMenu\n{motion_menu}\n")
    link_menu = "\\1\\b[0]\\s[11]" + "\\n".join(
        f"\\q[{label},{ident}]" for label, ident, _url in link_items
    )
    parts.append(f"＊LinkMenu\n{link_menu}\n")
    for _label, ident, num in motion_items:
        parts.append(f"＊{ident}\n\\0\\s[{num}]\\1\\s[10]\\e\n")
    for _label, ident, url in link_items:
        parts.append(f"＊{ident}\n\\1\\s[10]\\j[{url}]\\e\n")
    # おすすめは1項目ごとに同じ名前のトークを書く。メニューの並びは辞書の順になる。
    parts.append("＊sakura.recommendsites\nホームページ\nhttps://www.skt001.workers.dev/\n\n：\n")
    parts.append("＊sakura.recommendsites\nGitHub\nhttps://github.com/skt001\n\n：\n")
    parts.append("＊sakura.recommendsites\nukagaka-muse\nhttps://github.com/skt001/ukagaka-muse\n\n：\n")
    parts.append("＊kero.recommendsites\nホームページ\nhttps://www.skt001.workers.dev/\n\n：\n")
    parts.append("＊kero.recommendsites\nGitHub\nhttps://github.com/skt001\n\n：\n")
    parts.append("＊kero.recommendsites\nukagaka-muse\nhttps://github.com/skt001/ukagaka-muse\n\n：\n")
    return "\n".join(parts)


SATORI_CONF = (
    "＊初期化\n"
    "＄デフォルトサーフェス0\t0\n"
    "＄デフォルトサーフェス1\t10\n"
    "＄会話時サーフェス戻し\t有効\n"
)


def pack_nar(srcdir, narpath):
    with zipfile.ZipFile(narpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(srcdir.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(srcdir).as_posix())
    return narpath.stat().st_size


def build_set(shape, tone, ghost_name, slug, manifest):
    print(f"=== {ghost_name} ===", flush=True)
    work = BUILD / slug
    if work.exists():
        shutil.rmtree(work)
    frames = work / "frames"
    shell = work / "shell"
    frames.mkdir(parents=True)
    mats = manifest["systems"][tone]

    frame_counts = {}
    for num, state in sorted(VIDEO_MAP.items()):
        n = extract_frames(AVATARFILE / mats["videos"][state], frames, block_of(num))
        frame_counts[num] = n
        print(f"  surface{num}: {state} {n}コマ", flush=True)
    face = face_image(AVATARFILE / mats["still"])
    for num in sorted(STILL_SET):
        face.save(frames / f"surface{num}.png")

    run_command([sys.executable, str(HERE / "step_03_apply_frame_and_lamp.py"), shape, tone, str(frames), str(shell)])

    write_text(shell / "surfaces.txt", surfaces_txt(shape, frame_counts))
    write_text(shell / "descript.txt",
               "charset,UTF-8\ntype,shell\n"
               f"name,{slug}\nid,{slug}\n"
               "seriko.use_self_alpha,1\n"
               "seriko.alignmenttodesktop,free\n"
               "sakura.seriko.alignmenttodesktop,free\n"
               "kero.seriko.alignmenttodesktop,free\n"
               "sakura.balloon.offsetx,0\nsakura.balloon.offsety,-12\n"
               "kero.balloon.offsetx,0\nkero.balloon.offsety,-8\n")
    write_text(shell / "install.txt",
               f"charset,UTF-8\ntype,shell\nname,{slug}\ndirectory,master\n")
    shape_jp = "四角" if shape == "square" else "丸"
    tone_jp = "昼・白背景素材" if tone == "light" else "夜・黒背景素材"
    rows = "\n".join(
        f"\\s[{n}] {EXPRESSIONS[n]}（{VIDEO_MAP.get(n, 'でか顔・静止画')}）"
        for n in range(9))
    write_text(shell / "readme.txt",
               f"{ghost_name} のシェル（{tone_jp}）\n\n"
               f"{shape_jp}の枠のシェルです。本体側 240x240、システム側 120x120、"
               "自由配置です。\n\n"
               f"サーフェス対応（\\0 本体側）:\n{rows}\n"
               "\\1 側: \\s[10] 消灯、\\s[11] 点灯（6コマ × 500ms の脈動）、"
               "\\s[12]〜\\s[18] は \\s[11] と同じ点灯の静止画です。\n\n"
               "このシェル単体では動作しません。ゴースト本体が必要です。\n"
               "このシェルは作成した環境で使うためのものです。再配布はやめておいてください。\n")
    shutil.copyfile(shell / "surface0.png", shell / "thumbnail.png")

    ghost = work / "ghost"
    master = ghost / "ghost" / "master"
    smaster = ghost / "shell" / "master"
    master.mkdir(parents=True)
    smaster.mkdir(parents=True)
    write_text(master / "descript.txt",
               "charset,UTF-8\n"
               f"name,{ghost_name}\ntype,ghost\n"
               f"sakura.name,{ghost_name}\nkero.name,Lamp\n"
               "craftman,ukagaka-muse\n"
               "craftmanw,ukagaka-muse\n"

               "craftmanurl,https://www.skt001.workers.dev/\n"

               "githubrepo,https://github.com/skt001/ukagaka-muse\n"
               "sstp.allowunspecifiedsend,1\nshiori,satori.dll\n")
    write_text(master / "dic_new.txt", dictionary_text())
    write_text(master / "satori_conf.txt", SATORI_CONF)
    for fname in ("satori.dll", "satori_license.txt", "README-satori.txt"):
        shutil.copyfile(SATORI_SRC / fname, master / fname)
    for src in sorted(shell.iterdir()):
        if src.is_file():
            shutil.copyfile(src, smaster / src.name)
    write_text(ghost / "install.txt",
               f"charset,UTF-8\ntype,ghost\nname,{ghost_name}\ndirectory,{slug}\n")
    write_text(ghost / "readme.txt",
               f"{ghost_name}\n\n"
               "表示専用のゴーストです。発話の内容は外部から SSTP で送られてきます。"
               "ゴースト自身はセリフを作りません。\n"
               "本体側のダブルクリックでモーションのメニュー、相方側のダブルクリックでリンクのメニューが開きます。どちらかが喋る間ランプが点灯し、会話が終わると暗くなります。"
               "素材の状態の表示とリンクを開くことができます。\n"
               "どちらかのキャラクターをクリックするとバルーンが閉じて待機表示（\\0 は 0、\\1 は 10）に戻ります。\n\n"
               "SHIORI は里々を使用し、ライセンス文書 satori_license.txt を同梱しています。\n"
               "このゴーストは作成した環境で使うためのものです。再配布はやめておいてください。\n")

    s1 = pack_nar(shell, BUILD / f"{slug}.nar")
    s2 = pack_nar(ghost, BUILD / f"{slug}-ghost.nar")
    nfiles = len([p for p in shell.rglob("*") if p.is_file()])
    print(f"  shell: {nfiles} files, nar {s1} bytes / ghost nar {s2} bytes", flush=True)


def main():
    manifest_path = AVATARFILE / "manifest.json"
    if not manifest_path.exists():
        sys.exit(f"対応表がありません: {manifest_path}。先に step_01_prepare_materials.py を実行してください。")
    if not SATORI_SRC.is_dir():
        sys.exit(f"里々のフォルダがありません: {SATORI_SRC}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    BUILD.mkdir(exist_ok=True)
    for shape, tone, ghost_name, slug in sets_for(manifest.get("name") or "Muse"):
        build_set(shape, tone, ghost_name, slug, manifest)
    print("完了: 基本セット4種を build/ に作成", flush=True)


if __name__ == "__main__":
    main()
