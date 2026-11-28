# glinda-hack（仮）

レトロ PC の端末を舞台に、ネットワーク上のマシンをハッキングで乗っ取っていく 2D ゲーム。
[Dorothy](https://github.com/tombee-studio/dorothy) の Glinda Framework（SDL2）で作る。

仕様書: https://claude.ai/artifact/Tdh3mW3SxbkYds4VnC3FE3

## 必要なもの

- dorothy リポジトリ（既定は `~/Documents/CppProjects/dorothy`）
  - コンパイラはリポジトリの `dist/dorothy` を使う。`/usr/local/bin/dorothy`（10/25 版）は `pointer` 型に未対応で Glinda をコンパイルできない
  - Glinda はシンボリックリンク `lib/glinda.dorothy` で参照する
- clang、SDL2、pkg-config（`brew install sdl2 pkg-config`）

## ビルドと実行

```sh
make run
```

dorothy リポジトリが別の場所にある場合:

```sh
make run DOROTHY_DIR=/path/to/dorothy
```

ESC かウィンドウを閉じると終了する。

## 遊べること（現時点）

起動ログのあとプロンプトにコマンドを打てる。操作はキーボードのみ（マウスは使わない）。英数字・記号（ASCII）のみ入力でき、日本語入力はオフにしておく。

黒鉄電子（Kurogane Denshi）のメインフレームから Project ORPHEUS のデータを盗み出す。
自分の端末から隣のマシンを見つけて乗っ取り、それを足場に奥へ進む。最終サーバーで目的のファイルを `cat` したらクリア。
操作のたびに画面下の TRACE（追跡ゲージ）が上がり、100% で回線を切られてゲームオーバー。どちらも Enter で最初からやり直せる。

画面中央には発見済みのマシンがアイコンで並ぶ（現在地 = 黄色、乗っ取り済み = 暗い黄色、それ以外 = 暗い紺）。5 台以上になると小さくなって折り返す。

| コマンド | 動作 | TRACE |
| --- | --- | --- |
| `scan` | 現在地からつながっているマシンを見つける（隠れたマシンは出ない） | +2% |
| `probe <ip>` | セキュリティレベルと開いているポートを見る | +3% |
| `crack <ip> <port>` | パスワードを解析する（Lv1 = 3 秒、Lv2 = 6 秒。Lv3 は効かない）。実行中に打った次のコマンドは終わってから実行される | 解析中に Lv1 +8%、Lv2 +16% |
| `login <ip> [password]` | 乗っ取る。乗っ取り済みならパスワード不要 | 失敗 +10% |
| `logout` | 1 つ前のマシンに戻る | 0 |
| `ls` / `cat <file>` | 現在地のファイル一覧 / 中身を読む。手がかりや隠れた IP が書いてある | 0 |
| `rm logs` | 現在地に残った自分の痕跡を消す（自分の端末以外、各マシン 1 回） | -15% |
| `echo <text>` / `help` / `clear` | 出力 / 一覧 / 画面を消す | 0 |

`probe` / `crack` / `login` は現在地と直接つながっているマシンにしか使えない。scan に出ない隠れたマシンも、IP を知っていてつながっていれば直接指定できる。

### ステージ 1（`src/stage.dorothy`、ネタバレ注意）

```
192.168.11.3  自分（memo.txt）
  └─ 192.168.11.8  BBS（Lv1）board.txt: FM-TOWNS のパスワードの噂、ゲートウェイの IP
       ├─ 192.168.11.21  FM-TOWNS（Lv1）diary.txt: 創業年 1987
       └─ 172.16.0.1     KUROGANE-GW（Lv2）routes.txt: 社内の IP と隠れたメインフレーム
            ├─ 10.0.0.5  MX-SERVER（Lv2）inbox.txt: root パスワードの規則 <codename>-<創業年>
            └─ 10.0.0.7  DEV-WS（Lv1）todo.txt: コードネーム ORPHEUS
                 └─ 10.0.0.99  MAINFRAME（Lv3、scan に出ない）orpheus.dat を cat でクリア
```

メインフレームのパスワード `orpheus-1987` は 3 台のファイルの手がかりを組み合わせて導く。
自動入力で最短手順を通すと TRACE 約 53% でクリアできる（`rm logs` は gateway で 1 回だけ使用）。

## 開発用

- `make shot` — 120 フレーム目の画面を `build/screenshot.bmp` に保存して終了
- `make shot FRAME=300 TYPE="echo 'Hello, World!';"` — キーボードの代わりに TYPE を 1 文字ずつ入力（`;` は Enter、`#` は Backspace）。入力は SDL のイベントとして積むので、本物のキー入力と同じ経路を通る
- `GH_NOCRT=1 make run` — ブラウン管風の効果を切る
- `make check` — 下の「右結合」に引っかかる式がないか調べる（何も出なければ OK）

ブラウン管風の歪み（樽型の湾曲・周辺減光・RGB のにじみ・走査線・流れる横線・ちらつき）は `src/crt.dorothy` の `CrtRenderer` が掛けている。
強さはコンストラクタの `curvature` / `vignette` / `aberration` / `scanlineAlpha` で調整できる。

## 構成

```
src/main.dorothy        アプリの生成と Scene の組み立て
src/app.dorothy         TerminalApp（GlindaApp を継承してメインループを差し替え、キー入力を渡す）
src/input.dorothy       InputState（1 フレーム分の入力文字・Enter・Backspace）
src/terminal.dorothy    端末 Component（起動ログ・行編集・コマンド実行）
src/game.dorothy        Game（ネットワーク・追跡ゲージ・クリア / ゲームオーバー・crack の進行）
src/machine.dorothy     Machine / Network（マシンのデータ・ファイル・現在地）
src/stage.dorothy       ステージ 1 のマシン・ファイル・つながり
src/network_view.dorothy マシンのアイコン表示
src/hud.dorothy         追跡ゲージと、クリア / ゲームオーバーの表示
src/crt.dorothy         ブラウン管風の後処理（SDL_RenderGeometry で歪ませる）
src/font.dorothy        矩形で描く 5x9 ビットマップフォント
src/font_data.dorothy   フォントデータ（tools/gen_font.py が生成）
src/strings.dorothy     文字列ユーティリティ（切り出し・trim など）
src/consts.dorothy      画面サイズ・色などの定数
src/components.dorothy  共通 Component
tools/gen_font.py       フォントデータの生成スクリプト（グリフはここで編集）
tools/check_assoc.py    右結合に引っかかる式の検出（make check）
lib/glinda.dorothy      Glinda へのリンク（make が作る）
build/                  生成物
```

フォントを編集したら `python3 tools/gen_font.py > src/font_data.dorothy` で再生成する。

## Dorothy で気をつけること

- 二項演算子が右から結合される。`2 * 3 / 4` は `2 * (3 / 4)` = 0、`10 - 3 - 2` は `10 - (3 - 2)` = 9 になる。同じ優先順位の演算子を 2 つ以上並べるときは必ず括弧を付ける（`make check` で検出できる）
- 関数呼び出しの結果同士を直接 `+` でつなぐと文字列が壊れる（`f() + g()`）。一度変数に受けてから連結する
- 文字列は解放されないので、毎フレーム新しい文字列を作らない（部分描画は `drawTextRange` を使う）
- `4278190080` のような int の範囲を超える整数リテラルはコンパイルエラーになる（掛け算で作る）
