# ゴーストとシェルの中身

この文書は、出力の形の仕様の正です。サーフェスの番号と見た目は docs/surfaces.md が正です。キットのスクリプトがこの仕様に従って組み立てます。

## シェルの中身

シェルのフォルダ一式は平置きで、次のものを含みます。

    descript.txt
    install.txt
    surfaces.txt
    readme.txt
    thumbnail.png（surface0 と同じ画像）
    surface0.png から surface8.png（本体側の基本サーフェス）
    surface10.png から surface18.png（システム側の基本サーフェス）
    surface1000.png から（アニメーションのコマ）

descript.txt の形は次のとおりです。name と id は、ゴースト名を小文字とハイフンにしたものです。例は muse-circle-light です。

    charset,UTF-8
    type,shell
    name,muse-circle-light
    id,muse-circle-light
    seriko.use_self_alpha,1
    seriko.alignmenttodesktop,free
    sakura.seriko.alignmenttodesktop,free
    kero.seriko.alignmenttodesktop,free
    sakura.balloon.offsetx,0
    sakura.balloon.offsety,-12
    kero.balloon.offsetx,0
    kero.balloon.offsety,-8

- seriko.use_self_alpha,1 は必須です。これがないと、丸や角丸の切り取りのアルファチャンネルが透過として使われません
- 配置は自由配置です。バルーンのオフセットは上記の初期値とし、実機で確認して必要なら descript.txt で調整します
- surfaces.txt は先頭に charset,UTF-8 と、version,1 を持つ descript ブレスを持ちます。SERIKO/2.0 の形式で、ウェイトの単位はミリ秒です
- install.txt は descript.txt と同じフォルダに置きます。name は descript.txt の name と一致させ、directory は master とします。シェル単体で nar にするときは、このフォルダの中身をそのまま zip 圧縮し、拡張子を .nar とします

## ゴースト一式の中身

ゴースト一式の nar の中身は次の構成です。

    install.txt（アーカイブのルート）
    readme.txt（アーカイブのルート）
    ghost/master/
      descript.txt
      satori.dll（SHIORI の本体）
      satori_license.txt（里々のライセンス。改変せずに含める）
      README-satori.txt（同梱する里々の出自の説明。版数、サイズ、ハッシュを記載）
      satori_conf.txt
      dic_new.txt（辞書）
    shell/master/（作成したシェル一式）

descript.txt の形は次のとおりです。例の名前は Muse Circle Light です。

    charset,UTF-8
    name,Muse Circle Light
    type,ghost
    sakura.name,Muse Circle Light
    kero.name,Lamp
    craftman,ukagaka-muse
    craftmanw,ukagaka-muse
    craftmanurl,https://www.skt001.workers.dev/
    sstp.allowunspecifiedsend,1
    shiori,satori.dll

- kero.name は Lamp とします。スコープ \1 はランプです
- sstp.allowunspecifiedsend,1 は、外部からの SSTP による発話を受け付ける指定です
- shiori,satori.dll は、SHIORI として里々を使う指定です
- install.txt はアーカイブのルートに置きます。type は ghost、name はゴースト名、directory はシェルの name と同じものとします。例は muse-circle-light です

SHIORI は里々（整備班版）とします。里々の実体は kit/satori/ にあり、自動ビルドが satori.dll、satori_license.txt、README-satori.txt を複写します。里々の再配布は、satori_license.txt を改変せずに同梱することが条件です。同梱する里々の版数と出自とハッシュは README-satori.txt に記載します。

satori_conf.txt の内容は次のとおりです。

    ＊初期化
    ＄デフォルトサーフェス0	0
    ＄デフォルトサーフェス1	10
    ＄会話時サーフェス戻し	有効

## 辞書の反応

辞書（dic_new.txt）は無言を原則とし、ランダムトークは持ちません。発話は外部からの SSTP が担います。反応は次のとおりです。

- 起動時（OnBoot）は、ランプを点け、本体側を驚きにしてしばらく見せ、待機表示へ戻します。本体側はサーフェス2、ランプはサーフェス11です。待機表示は本体側が0、ランプが10です。発話テキストは出さない
- バルーンが閉じられたら（OnBalloonClose）、両スコープを待機表示に戻します。発話はしません。これは、外部からの通知発話を既読化した際の復帰処理です
- 本体側のダブルクリックでは、モーションのメニューが相方側のバルーンに開きます。項目は素材の実体で5パターンです。「こっち来て」はでか顔でサーフェス1、「待機中を見る」は idle で0、「製造中を見る」は making_something で3、「調査中を見る」は working で7、「レベルアップ」は milestone_level_up で2です。connecting は idle と、waiting_for_subagents は working と同一素材であり、宣言外の waking は使いません
- 相方側のダブルクリックでは、リンクのメニューが開きます。項目は「muse.ai を開く」、「メールを読む」、「メールを書く」です。メールを読むは Gmail の受信トレイ、メールを書くは Gmail の新規作成を開きます。ゴーストから Muse へ指示を送る仕組みは持ちません
- メニューの会話では、ランプは喋る間だけ点灯し、会話が終わると暗くなります。外部からの通知では点けたまま残り、バルーンを閉じると待機表示に戻ります
- どちらかのキャラクターをクリックすると、バルーンが閉じて待機表示に戻ります
- 右クリックメニューのおすすめに、ホームページ、GitHub、ukagaka-muse リポジトリへのリンクが入ります
- おすすめの3項目と craftmanurl は、製作者へのサポート窓口として意図的に入れます。個人情報の混入ではありません。作ったゴーストは再配布するものではないため、消す対象ではありません

## 名前

作れるのは枠付き4種です。名前は、作成する Muse の名前（avatar.json の name）に形と系統を付けたものになります。

- Muse Square Light
- Muse Square Dark
- Muse Circle Light
- Muse Circle Dark

各種について、シェル単体の nar（例: muse-circle-light.nar、ファイル名は小文字とハイフン）と、ゴースト一式の nar（例: muse-circle-light-ghost.nar）が出ます。

系統ごとに素材を統一します。light は通常版の白背景の素材だけを使い、dark はダークモード版の黒背景の素材だけを使います。混ぜると状態によって背景色が変わります。

## 再配布

作成したゴーストの第三者への再配布について、このプロジェクトの公式見解は「やめておいてください」です。シェルがアバター由来の画像を含むためです。再配布を勧めたり、手伝ったりしません。

## 検証の基準

自動ビルドの完了表示を確認したうえで、次のことを確認します。kit/check_nar.py が機械的に確認できる部分を受け持つため、AI はその出力を利用者に伝える形で確認します。

- nar が zip として読め、中身の一覧が上記の構成と一致する
- install.txt がアーカイブのルートにあり、type と name と directory が上記の形である
- ghost/master に descript.txt、dic_new.txt、satori_conf.txt、satori.dll、satori_license.txt、README-satori.txt がある
- satori_license.txt が kit/satori/ のものと改変なく一致する
- shell/master に、本体側の surface0.png とシステム側の surface10.png があり、descript.txt に seriko.use_self_alpha,1 がある
- 本体側の画像が 240×240、システム側の画像が 120×120 である
- surfaces.txt が参照するサーフェスIDとファイル名に未定義のものがない
- 出力ファイル内にアカウント固有の値（絶対パス、ユーザー名、個人のサブドメイン等）が含まれていない
- SSP 実機での表示確認は使用者の作業であり、作成側は「表示確認済み」と書かない。起動時に OnBoot の動きが見え、発話テキストが出ないこと、ダブルクリックのメニューが開くことを、使用者に確認してもらう
