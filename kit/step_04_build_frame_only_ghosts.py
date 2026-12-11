#!/usr/bin/env python3
"""step_04_build_frame_only_ghosts.py — 枠だけの4種を組む（宣伝素材用）。

本体側は枠と白一色／黒一色の中身、相方側のランプは通常版と同じ描画。
アバター素材は使わないので、手順1〜3なしで単独で実行できる。
作るのは4種（四角・丸 × 白・黒）。出力は build/。
"""

import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from step_03_apply_frame_and_lamp import (
    INK, KEY, LAMP_SCALES, compose_sys_circle, compose_sys_square, disc_mask,
    disc_ring, rounded_mask, rounded_ring,
)
from step_04_build_framed_ghosts import (
    BUILD, EXPRESSIONS, LAMP_FRAMES, LAMP_WAIT, SATORI_CONF, SATORI_SRC,
    block_of, dictionary_text, pack_nar, write_text,
)

SETS = [
    ("square", "light", "Muse Frame Square Light", "muse-frame-square-light"),
    ("square", "dark", "Muse Frame Square Dark", "muse-frame-square-dark"),
    ("circle", "light", "Muse Frame Circle Light", "muse-frame-circle-light"),
    ("circle", "dark", "Muse Frame Circle Dark", "muse-frame-circle-dark"),
]


def frame_only_main(shape, tone):
    S = 240
    fill = (255, 255, 255, 255) if tone == "light" else (0, 0, 0, 255)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    if shape == "circle":
        canvas.paste(Image.new("RGBA", (S, S), fill), (0, 0), disc_mask(S, 120))
        canvas.alpha_composite(disc_ring(S, 108, 105, KEY))
        canvas.alpha_composite(disc_ring(S, 120, 108, INK))
    else:
        canvas.paste(Image.new("RGBA", (S, S), fill), (0, 0),
                     rounded_mask(S, S, 24, 0))
        canvas.alpha_composite(rounded_ring(S, S, 12, 12, 15, 9, KEY))
        canvas.alpha_composite(rounded_ring(S, S, 0, 24, 12, 12, INK))
    return canvas


def surfaces_txt(shape):
    if shape == "square":
        body_col = "collisionex0,Window,rect,0,0,240,240"
        sys_col = "collisionex0,Window,rect,0,0,120,120"
    else:
        body_col = "collisionex0,Window,circle,120,120,120"
        sys_col = "collisionex0,Window,circle,60,60,60"
    lines = ["charset,UTF-8", "", "descript", "{", "version,1", "}", ""]

    def emit(sid, extra):
        lines.append(f"surface{sid}")
        lines.append("{")
        lines.append(f"element0,base,surface{sid}.png,0,0")
        lines.extend(extra)
        lines.append("}")
        lines.append("")

    for num in range(9):
        emit(num, [body_col])
    emit(10, [sys_col])
    anim = ["animation0.interval,always"] + [
        f"animation0.pattern{i},overlay,{block_of(11) + i},{LAMP_WAIT},0,0"
        for i in range(LAMP_FRAMES)
    ]
    emit(11, anim + [sys_col])
    for i in range(LAMP_FRAMES):
        emit(block_of(11) + i, [])
    for num in range(12, 19):
        emit(num, [sys_col])
    return "\n".join(lines)


def build_set(shape, tone, ghost_name, slug):
    print(f"=== {ghost_name} ===", flush=True)
    work = BUILD / slug
    if work.exists():
        shutil.rmtree(work)
    shell = work / "shell"
    shell.mkdir(parents=True)

    main_img = frame_only_main(shape, tone)
    for num in range(9):
        main_img.save(shell / f"surface{num}.png")
    compose_sys = compose_sys_circle if shape == "circle" else compose_sys_square
    compose_sys(tone, False).save(shell / "surface10.png")
    on_img = compose_sys(tone, True)
    on_img.save(shell / "surface11.png")
    for num in range(12, 19):
        on_img.save(shell / f"surface{num}.png")
    for i, scale in enumerate(LAMP_SCALES[:LAMP_FRAMES]):
        compose_sys(tone, True, scale).save(shell / f"surface{block_of(11) + i}.png")

    write_text(shell / "surfaces.txt", surfaces_txt(shape))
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
    rows = "\n".join(f"\\s[{n}] {EXPRESSIONS[n]}" for n in range(9))
    write_text(shell / "readme.txt",
               f"{ghost_name} のシェル\n\n"
               f"宣伝素材用の、{shape_jp}の枠だけのシェルです。"
               f"本体側 240x240 は枠と{'白' if tone == 'light' else '黒'}一色の中身、"
               "システム側 120x120 はランプです。自由配置です。\n\n"
               f"サーフェス対応（\\0 本体側）:\n{rows}\n"
               "\\1 側: \\s[10] 消灯、\\s[11] 点灯（6コマ × 500ms の脈動）、"
               "\\s[12]〜\\s[18] は \\s[11] と同じ点灯の静止画です。\n\n"
               "このシェル単体では動作しません。ゴースト本体が必要です。\n")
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
               f"宣伝素材用のゴーストです。本体側は枠と{'白' if tone == 'light' else '黒'}一色の中身、"
               "相方側はランプです。\n"
               "表示専用のゴーストです。発話の内容は外部から SSTP で送られてきます。"
               "ゴースト自身はセリフを作りません。\n"
               "本体側のダブルクリックでモーションのメニュー、相方側のダブルクリックでリンクのメニューが開きます。どちらかが喋る間ランプが点灯し、会話が終わると暗くなります。\n"
               "どちらかのキャラクターをクリックするとバルーンが閉じて待機表示（\\0 は 0、\\1 は 10）に戻ります。\n\n"
               "SHIORI は里々を使用し、ライセンス文書 satori_license.txt を同梱しています。\n")

    s1 = pack_nar(shell, BUILD / f"{slug}.nar")
    s2 = pack_nar(ghost, BUILD / f"{slug}-ghost.nar")
    nfiles = len([p for p in shell.rglob("*") if p.is_file()])
    print(f"  shell: {nfiles} files, nar {s1} bytes / ghost nar {s2} bytes", flush=True)


def main():
    if not SATORI_SRC.is_dir():
        sys.exit(f"里々のフォルダがありません: {SATORI_SRC}")
    BUILD.mkdir(exist_ok=True)
    for shape, tone, ghost_name, slug in SETS:
        build_set(shape, tone, ghost_name, slug)
    print("完了: 枠だけ4種を build/ に作成", flush=True)


if __name__ == "__main__":
    main()
