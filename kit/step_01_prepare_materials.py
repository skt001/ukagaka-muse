#!/usr/bin/env python3
"""step_01_prepare_materials.py — アバター素材を集めて名前を整え、対応表を出す。

使い方:
  python3 step_01_prepare_materials.py <avatar.json> <出力フォルダ>

avatar.json（name / image_path / video_variants）で宣言された素材と、
同じフォルダにある黒背景版の素材を、出力フォルダへ規範名でコピーする。
元のフォルダには触らない。
avatar.json の相対パスはホームフォルダ基準で解決する（実行した場所基準ではない）。

規範名:
  静止画:   <stem>.webp / <stem>-darkmode.webp（元の名前のまま）
  動画:     <stem>-<状態名>.mp4 / <stem>-darkmode-<状態名>.mp4
            （-attempt-<ハッシュ> の部分を落とす）

黒背景版は avatar.json に無いので、命名規則から探す。
宣言された状態と同一ファイルの関係（例: connecting は idle と同一）は、
通常版のパスの一致で判定し、黒背景版にもそのまま引き継ぐ。

宣言に無い単語の動画（例: -darkmode-waking-attempt-*.mp4）が
フォルダにあれば、「宣言外」として manifest に明記したうえで
規範名でコピーする。拾うかどうかは manifest を見る側が決める。

出力フォルダに manifest.json を書く。これが後段の対応表になる。
"""

import json
import re
import shutil
import sys
from pathlib import Path


def resolve_material_path(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else Path.home() / p


def find_one_file(directory: Path, pattern: str) -> Path:
    hits = sorted(directory.glob(pattern))
    if not hits:
        sys.exit(f"素材が見つかりません: {directory}/{pattern}")
    if len(hits) > 1:
        sys.exit(f"素材が複数あり、1つに定まりません: {directory}/{pattern}")
    return hits[0]


def main() -> int:
    if len(sys.argv) < 3:
        print("使い方: python3 step_01_prepare_materials.py <avatar.json> <出力フォルダ>")
        return 1

    avatar_json = Path(sys.argv[1])
    outdir = Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)

    data = json.loads(avatar_json.read_text(encoding="utf-8"))
    name = data.get("name")
    if not name:
        sys.exit("avatar.json に \"name\" がありません。")
    if "image_path" not in data or "video_variants" not in data:
        sys.exit("avatar.json に image_path と video_variants が必要です。")
    variants = data["video_variants"]
    if not isinstance(variants, dict) or not variants:
        sys.exit("avatar.json の video_variants が空、または辞書ではありません。")
    states = list(variants.keys())

    still = resolve_material_path(data["image_path"])
    if not still.exists():
        sys.exit(f"静止画が見つかりません: {still}")
    stem = still.name[: -len(still.suffix)]  # 例: avatar-<id>-0
    folder = still.parent

    manifest = {"name": name, "stem": stem, "systems": {}, "aliases": {}, "undeclared": []}

    def copy_as_canonical(src: Path, canonical: str) -> str:
        shutil.copy2(src, outdir / canonical)
        return canonical

    # ---- 通常版（宣言どおり） ----
    light_videos = {}
    for state in states:
        src = resolve_material_path(variants[state])
        if not src.exists():
            sys.exit(f"動画が見つかりません: {src}")
        light_videos[state] = copy_as_canonical(src, f"{stem}-{state}.mp4")
    manifest["systems"]["light"] = {
        "still": copy_as_canonical(still, still.name),
        "videos": light_videos,
    }

    # 別名（同一ファイル）の記録。本体は「ファイル名に名前が出ている状態」、
    # それが無ければ必須状態の側とする（順序には依存しない）。
    required = ("idle", "making_something", "milestone_level_up",
                "waiting_for_subagents", "working")
    by_path = {}
    for state in states:
        by_path.setdefault(str(resolve_material_path(variants[state])), []).append(state)
    for path_str, group in by_path.items():
        if len(group) < 2:
            continue
        fname = Path(path_str).name
        owner = next((s for s in group if f"-{s}-attempt-" in fname), None)
        if owner is None:
            owner = next((s for s in group if s in required), group[0])
        for state in group:
            if state != owner:
                manifest["aliases"][state] = owner

    # ---- 黒背景版（命名規則から） ----
    dark_still = folder / f"{stem}-darkmode.webp"
    if not dark_still.exists():
        sys.exit(f"黒背景版の静止画が見つかりません: {dark_still}")
    dark_videos = {}
    for state in states:
        dark_owner = manifest["aliases"].get(state, state)
        src = find_one_file(folder, f"{stem}-darkmode-{dark_owner}-attempt-*.mp4")
        dark_videos[state] = copy_as_canonical(src, f"{stem}-darkmode-{state}.mp4")
    manifest["systems"]["dark"] = {
        "still": copy_as_canonical(dark_still, dark_still.name),
        "videos": dark_videos,
    }

    # ---- 宣言外の動画（フォルダにあるが宣言に無い単語） ----
    pat = re.compile(rf"^{re.escape(stem)}(-darkmode)?-([a-z_]+)-attempt-.+\.mp4$")
    for f in sorted(folder.glob(f"{stem}*.mp4")):
        m = pat.match(f.name)
        if not m:
            continue  # 形の違うファイル（例: 状態名なしの idle 本体）は対象外
        system = "dark" if m.group(1) else "light"
        word = m.group(2)
        if word in states:
            continue
        canonical = f"{stem}{m.group(1) or ''}-{word}.mp4"
        copy_as_canonical(f, canonical)
        manifest["undeclared"].append(
            {"word": word, "system": system, "file": canonical}
        )

    (outdir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    n_declared = len(states)
    print(f"name: {name}")
    print(f"宣言された状態: {n_declared}（light/dark 各 {n_declared} 本＋静止画）")
    print(f"別名: {manifest['aliases'] or 'なし'}")
    print(f"宣言外: {[u['word'] + '(' + u['system'] + ')' for u in manifest['undeclared']] or 'なし'}")
    print(f"出力: {outdir}（manifest.json を含む）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
