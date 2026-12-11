#!/usr/bin/env python3
"""step_04_build_framed_square.py — 枠付きの square だけを作る入口。

本体は step_04_build_one_framed_ghost.py である。
このファイルは square を先に付けて本体を呼ぶだけである。
系統の語を足した場合は、その組み合わせの1種だけを作る。
例えば light を足すと Muse Square Light だけを作る。
--list を付けた場合は作らずに一覧だけを表示する。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from step_04_build_one_framed_ghost import main

if __name__ == "__main__":
    raise SystemExit(main(["square", *sys.argv[1:]]))
