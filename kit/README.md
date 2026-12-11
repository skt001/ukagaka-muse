# ゴースト作成キット

アバター素材から伺かゴースト（シェル付き）を作るための、素材とスクリプトの一式です。

仕様の正はこのリポジトリの docs/surfaces.md と docs/ghost-shell.md です。進行手順の正は AI-GUIDE.md です。この文書は、道具の使い方だけを持ちます。

出力の形は UKADOC の仕様に沿っています。

## 必要なもの

- Python 3 と Pillow
- ffmpeg と ffprobe

Pillow が入っていない環境では、uv で伴わせて実行できます。例を後述します。出力パスの基準はスクリプトの場所であり、実行した場所には依存しません。

まず次を実行します。不足があれば、表示に従って対処してください。

    python3 kit/doctor.py

## 道具の一覧と実行順序

ファイル名の番号がそのまま工程順です。自動ビルドが部品を自動で呼びます。

1. step_01_prepare_materials.py は、avatar.json の宣言から素材を集め、規範名で avatarfile/ へ複写し、対応表 manifest.json を作ります。元の素材がある環境でのみ必要です
2. step_02_extract_frames.py は、動画を fps=10、scale=240:240 でコマ画像に切り出します。単体でも使えますが、自動ビルド（手順4）が部品として呼びます
3. step_03_apply_frame_and_lamp.py は、コマ画像に枠を合成し、小さい方のランプを描きます。枠付きの自動ビルドだけが自動で呼びます
4. 自動ビルドは、次のどちらか一方を選んで実行します。両方は順序ではなく代替です
   - step_04_build_framed_ghosts.py は、枠付き4種（四角と丸に白と黒）を作り、nar を build/ に作ります。手順2と手順3を自動で呼びます
   - step_04_build_one_framed_ghost.py は、枠付き4種から選んで作ります。形と系統の語（square、circle、light、dark。四角、丸、白、黒も可）を1つ指定すると2種、両方指定すると1種、--all で4種、--list で一覧表示します。入口は step_04_build_framed_square.py、step_04_build_framed_circle.py、step_04_build_framed_light.py、step_04_build_framed_dark.py の4本で、それぞれの軸を先に付けた形です
   - step_04_build_plain_ghosts.py は、デバッグ用です。枠なし2種（白と黒）を作り、nar を build-plain/ に作ります。手順2を自動で呼び、枠とランプは内部で描きます。通常の導入では使いません
   - step_04_build_frame_only_ghosts.py は、宣伝素材用です。枠だけの4種を作ります。アバター素材を使わないため、手順1から3なしで単独で実行できます。通常の導入では使いません

番号を持たない道具は次のとおりです。

- doctor.py は、必要なものが揃っているかを確認します
- check_nar.py は、作られた nar が仕様どおりかを確認します。引数が無い場合は build/ と build-plain/ の nar を全部見ます
- sstp_send.py は、ゴーストへ短い発話を SSTP で送ります。導入テストと、定期ジョブからの送信を兼ねます。直接つなぐ形と、HTTP プロキシを経由する CONNECT の形があります。プロキシは環境変数から自動で選びます。明示する場合は --proxy を付け、直接つなぐ場合は --no-proxy を付けます。形式と失敗時の分類は docs/direction.md が正です
- optional_resize_to_240.py は、素材一式を 240x240 に一括加工します。自動ビルドでは使いません。手動工程専用です。出力を自動ビルドの avatarfile/ として使うと静止画が二重に切り取られます

その他のものは次のとおりです。

- avatarfile/ は、手順1が作る、名前を整えた素材一式（動画と静止画、manifest.json）です。リポジトリには含めません
- avatar.json は、step_01_prepare_materials.py の入力（素材の宣言）です。作成する Muse が自分のアバター素材から用意します。雛形は avatar.example.json です。リポジトリには含めません
- satori/ は、里々（satori.dll とライセンス文書）です。自動ビルドがここから複写します

## 使い方

素材を作り直す場合（元の素材がある環境で）は、次のとおりです。

    python3 kit/step_01_prepare_materials.py kit/avatar.json kit/avatarfile

avatar.json の相対パスはホームフォルダ基準で解決します。実行した場所基準ではありません。

枠付き4種を作る場合は、次のとおりです。

    python3 kit/step_04_build_framed_ghosts.py

選んで作る場合は、次のように形と系統の語を渡します。

    python3 kit/step_04_build_one_framed_ghost.py circle light

枠なし2種を作る場合は、次のとおりです。デバッグ用です。

    python3 kit/step_04_build_plain_ghosts.py

作ったあとは、必ず検証します。

    python3 kit/check_nar.py

Pillow が入っていない環境では、例えば次のように uv で伴わせます。

    UV_CACHE_DIR=/tmp/uv-cache uv run --with Pillow python3 kit/step_04_build_plain_ghosts.py

## 部品を単体で使う手動工程

    1. python3 kit/step_01_prepare_materials.py kit/avatar.json kit/avatarfile
    2. python3 kit/optional_resize_to_240.py <入力フォルダ> <出力フォルダ>（任意。でか顔化はここで行う）
    3. python3 kit/step_02_extract_frames.py <サーフェス番号> <素材ファイル> [出力フォルダ]
    4. python3 kit/step_03_apply_frame_and_lamp.py <square|circle> <light|dark> <入力フォルダ> <出力フォルダ>
    5. descript、surfaces.txt、辞書、install を揃えて nar にまとめる

手順3は入力が欠けていれば、作れた面を書き出したうえで異常終了コードを返します。手順2はコマ数が台の容量（本体側80コマ、システム側20コマ）を超える動画をエラーにします。

## 設計の要点

- 大きい側は 240x240、小さい側は 120x120 です
- 動画素材は動画のまま使い、静止画素材はでか顔として使います
- ライト本体は50コマに100msずつで5秒、ダーク本体は80コマに100msずつで8秒であり、どちらも実時間再生です
- 小さい方の点灯は星の脈動で、6コマに500msずつで3秒です
- コマ番号は各100番台のうち本体が0から79、システムが80から99を使います
- ゴースト名は manifest.json の name から作り、形と系統で区別します。例は Muse Square Light と Muse Circle Dark です。枠なしは Muse Light と Muse Dark です
- ゴーストは表示専用であり、発話は外部から SSTP で送られてきます
