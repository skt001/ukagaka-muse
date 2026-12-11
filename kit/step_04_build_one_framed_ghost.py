#!/usr/bin/env python3
"""step_04_build_one_framed_ghost.py — 枠付き4種から選んで組む（流れ作業）。

step_04_build_framed_ghosts.py を基にした04のバリエーションである。
組み立ての本体は元のスクリプトの build_set をそのまま使う。
だから出力の形は元と変わらない。
出力先は build/ であり、ゴースト名とファイル名は manifest の name から作る。

使い方:
  python3 step_04_build_one_framed_ghost.py light
  python3 step_04_build_one_framed_ghost.py dark
  python3 step_04_build_one_framed_ghost.py circle
  python3 step_04_build_one_framed_ghost.py square
  python3 step_04_build_one_framed_ghost.py circle light
  python3 step_04_build_one_framed_ghost.py --all
  python3 step_04_build_one_framed_ghost.py --list

1つの語だけを指定した場合は、その軸に合う2種を作る。
形と系統を1つずつ指定した場合は、その組み合わせの1種だけを作る。
形と系統の順序は入れ替えてもよい。
--all を指定した場合は4種すべてを作る。
--list は作らずに、組み合わせの一覧だけを表示する。

指定できる語は次のとおりである。
形は square と circle である。
系統は light と dark である。
別名として四角と丸と〇とライトとダークと白と黒も受け付ける。
lightモードのように後ろにモードを付けてもよい。

引数が無い場合はエラーにする。
知らない語がある場合もエラーにする。
同じ軸に違う値を2つ書いた場合もエラーにする。
例えば light と dark を一緒に書いた場合はエラーになる。
その場合は --all を使う。

枠なしの自動ビルドは step_04_build_plain_ghosts.py であり、こちらとは別物である。
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ゴースト名とファイル名は step_04_build_framed_ghosts.py の sets_for と同じ作り方である。
# 選択の一覧だけは Pillow が無い環境でも表示できるように、ここにも置く。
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


SETS = sets_for("Muse")

SHAPE_ALIASES = {
    "square": "square",
    "rectangle": "square",
    "四角": "square",
    "circle": "circle",
    "丸": "circle",
    "〇": "circle",
    "○": "circle",
    "◯": "circle",
}

TONE_ALIASES = {
    "light": "light",
    "ライト": "light",
    "白": "light",
    "dark": "dark",
    "ダーク": "dark",
    "黒": "dark",
}

ALL_TOKENS = {"--all", "all", "全部", "すべて", "全て"}
HELP_TOKENS = {"--help", "-h", "--list", "list", "一覧"}


def normalize(token):
    text = token.strip().lower()
    if text.endswith("モード"):
        text = text[: -len("モード")]
    return text


def parse_selection(argv):
    """指定された語から、作る組み合わせの一覧を返す。

    形と系統のどちらか一方だけが決まれば、その軸に合う2種を返す。
    両方が決まれば、その組み合わせの1種だけを返す。
    --all は単独で指定したときだけ受け付ける。
    """
    tokens = [normalize(arg) for arg in argv]
    if not tokens:
        raise ValueError("引数がありません。light、dark、circle、square のいずれかを指定してください。")
    if any(token in ALL_TOKENS for token in tokens):
        if len(tokens) != 1:
            raise ValueError("--all は単独で指定してください。他の語とは一緒に書けません。")
        return list(SETS)

    shape = None
    tone = None
    for token in tokens:
        if token in SHAPE_ALIASES:
            value = SHAPE_ALIASES[token]
            if shape is not None and shape != value:
                raise ValueError(
                    f"形を2つ指定しています: {shape} と {value}。形は1つだけ指定してください。")
            shape = value
        elif token in TONE_ALIASES:
            value = TONE_ALIASES[token]
            if tone is not None and tone != value:
                raise ValueError(
                    f"系統を2つ指定しています: {tone} と {value}。系統は1つだけ指定してください。"
                    "両方作る場合は --all を使ってください。")
            tone = value
        else:
            raise ValueError(f"知らない指定です: {token}")

    selected = [
        item for item in SETS
        if (shape is None or item[0] == shape) and (tone is None or item[1] == tone)
    ]
    return selected


def usage_text():
    lines = [
        "使い方: python3 step_04_build_one_framed_ghost.py <指定>",
        "指定は light、dark、circle、square のいずれか1つである。",
        "形と系統を1つずつ書くと、その組み合わせの1種だけを作る。",
        "例: circle light",
        "4種すべて作る場合は --all を指定する。",
        "作らずに一覧だけ見る場合は --list を指定する。",
        "",
        "作れる組み合わせは次の4種である。",
    ]
    for shape, tone, ghost_name, slug in SETS:
        lines.append(f"  {shape} {tone}: {ghost_name} ({slug})")
    return "\n".join(lines)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and any(normalize(arg) in HELP_TOKENS for arg in args):
        print(usage_text())
        return 0
    try:
        selected = parse_selection(args)
    except ValueError as err:
        print(str(err), file=sys.stderr)
        print(usage_text(), file=sys.stderr)
        return 2

    manifest_path = HERE / "avatarfile" / "manifest.json"
    if not manifest_path.exists():
        print(f"対応表がありません: {manifest_path}。先に step_01_prepare_materials.py を実行してください。",
              file=sys.stderr)
        return 1
    satori_src = HERE / "satori"
    if not satori_src.is_dir():
        print(f"里々のフォルダがありません: {satori_src}", file=sys.stderr)
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    named = {(shape, tone): item
             for item in sets_for(manifest.get("name") or "Muse")
             for shape, tone in [(item[0], item[1])]}
    selected = [named[(item[0], item[1])] for item in selected]

    # Pillow が必要な読み込みは、実際に作るときだけ行う。
    # こうすると --list と使い方の表示は Pillow が無い環境でもできる。
    sys.path.insert(0, str(HERE))
    from step_04_build_framed_ghosts import build_set

    (HERE / "build").mkdir(exist_ok=True)
    print("選択: " + ", ".join(item[2] for item in selected), flush=True)
    for shape, tone, ghost_name, slug in selected:
        build_set(shape, tone, ghost_name, slug, manifest)
    print(f"完了: {len(selected)}種を build/ に作成", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
