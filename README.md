# glinda-hack（仮）

レトロ PC の端末を舞台に、ネットワーク上のマシンをハッキングで乗っ取っていく 2D ゲーム。
[Dorothy](https://github.com/tombee-studio/dorothy) の Glinda Framework（SDL2）で作る。
ゲームのルールは Munchkin（`.mck`）スクリプト `scripts/game.mck`、ステージ（マシン・LAN・ハッキング完了条件・クリア条件・ボスからのメール）は `data/*.json` に書き、Dorothy 側は JSON の読み込み・描画・入力とホスト関数を受け持つ。

仕様書: https://claude.ai/artifact/Tdh3mW3SxbkYds4VnC3FE3

## 必要なもの

- dorothy リポジトリ（既定は `~/Documents/CppProjects/dorothy`）
  - コンパイラはリポジトリの `dist/dorothy` を使う。`/usr/local/bin/dorothy`（10/25 版）は `pointer` 型に未対応で Glinda をコンパイルできない
  - Glinda と Munchkin はシンボリックリンク `lib/glinda.dorothy` / `lib/munchkin.dorothy` で参照する（make が作る）
- clang、SDL2、pkg-config（`brew install sdl2 pkg-config`）
- Windows の場合は下の「Windows でのビルド」

## ビルドと実行

```sh
make run
```

dorothy リポジトリが別の場所にある場合:

```sh
make run DOROTHY_DIR=/path/to/dorothy
```

ウィンドウを閉じると終了する（ESC はメールの表示 / 非表示）。スクリプトを相対パスで読むので、プロジェクトのフォルダから起動する。
`scripts/game.mck` や `data/*.json` を書き換えただけならビルドし直さなくてよい（起動時とステージの開始時に読み込む）。

`make bundle` は `scripts/game.mck`（コンパイル済み）と `data/*.json` を 1 つのバイナリ `build/game.dat` にまとめる。ゲーム自身が `GH_PACK=<出力先>` で作る。
先頭は Munchkin のコンパイル済みプログラム（`.mckb`）そのものなので `MunchkinRuntime.loadBinary` でそのまま読め、その後ろに JSON を入れたデータ部が続く（形式は `src/assets.dorothy`）。
起動したフォルダに `game.dat` があればそれだけを読み、無ければ（プロジェクトのフォルダで `make run` したとき）`scripts/` と `data/` を直接読む。

`make package` で、実行ファイルと `game.dat` を `build/package` にまとめる（Windows では DLL も入る。フォルダごと渡せばダブルクリックで起動できる）。

`make release` はリリース版。最適化（`-O1`）した実行ファイルで同じものを `build/release/glinda-hack` に作り、`build/glinda-hack-<版>-<OS>.zip`（版は `git describe`）にまとめる。Windows ではシンボルを落とし、コンソールの窓を出さない。
`-O2` は使わない。Dorothy の出力した IR を `-O2` で最適化すると、文字列定数を `free` して落ちる（`saveScreenshot` で起きる）。

`sh tools/playthrough.sh <ゲームのフォルダ> <保存先>` は、チュートリアルの画面とステージ 1〜4 を `tools/solution.py` の手順で通しで遊ぶ（どれかが落ちる / 画面を保存できないと失敗）。画面は PNG で保存する。`SDL_VIDEODRIVER=offscreen` を付ければ画面の無い環境でも動く。

### リリース（GitHub Actions）

`main` に push（マージ）するたびに `.github/workflows/release.yml` が Windows 版を作る。手順は次のとおり:

1. Windows のランナーに MSYS2 を入れる
2. dorothy をコミット `DOROTHY_REF` で取ってきて、`tools/dorothy-windows.patch` を当ててビルドする
3. `make release` を実行する
4. `tools/playthrough.sh` で全ステージを通す
5. リリース `build-<番号>` を作って zip を添付する

バイナリはリポジトリの Releases からダウンロードできる。Actions の画面から手動でも実行できる（workflow_dispatch）。各回の画面は Actions の成果物 `screenshots` に残る。
dorothy を新しいコミットに上げるときは、ローカルでパッチが当たることと `tools/playthrough.sh` が通ることを確かめてから、ワークフローの `DOROTHY_REF` を書き換える。

### Windows でのビルド

[MSYS2](https://www.msys2.org/) の **UCRT64** シェルでビルドする。

1. MSYS2 を入れ（`winget install MSYS2.MSYS2`）、UCRT64 シェルで道具を入れる:

   ```sh
   pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-clang mingw-w64-ucrt-x86_64-SDL2 mingw-w64-ucrt-x86_64-pkgconf make git
   ```

2. dorothy の `develop-llvm` ブランチ（Glinda / Munchkin 入り）に Windows 向けの直し `tools/dorothy-windows.patch` を当ててビルドする（パッチはコミット `2d727f5` で確かめた）:

   ```sh
   cd ../dorothy
   git apply ../glinda-hack/tools/dorothy-windows.patch
   mkdir -p obj Lib dist
   make lib
   g++ --std=c++17 -o dist/dorothy.exe cli/main.cpp Lib/libdorothy.a
   ```

   Windows 向けの直し（`src/llvm_gen.cpp`）: C ヘッダを読むときの一時ファイルを `/tmp` ではなく `%TEMP%` に置く、`2>/dev/null` を `2>NUL` にする、C の `long` を 32 ビット（LLP64）として扱う、`__size_t` や `__attribute__((cdecl))` の付いた関数型を読めるようにする

3. このフォルダで `make run`（dorothy が `../dorothy` 以外にあるときは `make run DOROTHY_DIR=...`）

Windows での違い:

- `lib/*.dorothy` はシンボリックリンクではなく、dorothy リポジトリの絶対パスを `import` するだけのファイルになる（コピーだと Munchkin の中の相対 import が辿れないため）
- MSYS2 の SDL2 は SDL3 の互換層（sdl2-compat）。SDL2main は使わず `-lSDL2` だけをリンクする。ビルド時に `SDL2.dll` / `SDL3.dll` などを `build/` にコピーするので、MSYS2 の外（PowerShell やエクスプローラー）からも起動できる
- IME を使わない: SDL はテキスト入力を始めるとき（起動時と、ウィンドウにフォーカスが戻るたび）に IME を付ける。IME のオン / オフはアプリ間で共有されるので、別のアプリで日本語を打って戻ると英数字が打てなくなっていた。SDL が付けた後に `src/platform.c` の `gh_detach_ime()` でウィンドウから IME を外す（`ImmAssociateContext(hwnd, NULL)`。`ImmDisableIME` では Windows 10 以降の IME が止まらなかった）。Makefile が `src/platform.c` を `game.ll` と一緒にリンクする（macOS などでは何もしない関数になる）
- sdl2-compat に SDL2 形式の `SDL_TEXTINPUT` を `SDL_PushEvent` すると落ちるため、`GH_TYPE` の文字は SDL のイベントを経由せず入力欄に直接入れる（キーは今までどおりイベントで送る）

## 遊べること（現時点）

起動ログのあとプロンプトにコマンドを打てる。操作はキーボードのみ（マウスは使わない）。英数字・記号（ASCII）のみ入力でき、日本語入力はオフにしておく（Windows ではゲームのウィンドウで IME を使わないので、オンのままでも英数字が入る）。

指示はボス（BOSS）からメールで届く。届くと端末に黄色で `New mail from BOSS: <件名>` と出て、画面右下の封筒に未読の数が点滅する。
**ESC** で画面下（ネットワーク図の場所）にメールのタブが開き、もう一度 ESC で閉じる。左に一覧、右に選んでいるメール。背景は半透明で、後ろのネットワーク図が透けて見える（不透明度は `src/mail_panel.dorothy` の `mail_panel_alpha()`）。開いたときは一番新しい未読を表示し、開いている間は SHIFT + ↑ / ↓ で前のメールを選べる。表示したメールは既読になる。
開いたままでもコマンドは打てる。ステージが変わる / やり直すと閉じる。

パネルには **MAIL**・**DEVICE**・**MEMO** の 3 つのタブがあり、開いている間に **SHIFT + ← / →** で切り替える（SHIFT + ↑ / ↓ で一覧から選ぶ。新しいものが上）。

- MAIL: ボスからのメール
- DEVICE: ハッキングを完了したマシン。名前・IP・種類・Lv・ポートと、ログインしたことのあるアカウントを `login <user>@<ip> <password>` の形で出す
- MEMO: `cat` で読んだファイル。どのマシンのファイルかと中身をいつでも読み返せる

DEVICE とメモはステージをやり直すと消える。

コマンドを打っている途中で **Tab** を押すと補完する。候補が 1 つならそれで埋め、複数なら共通部分まで埋めてプロンプトの下に候補を並べる（続けて Tab で順に選ぶ）。補完できるのは、1 語目のコマンド名、`probe` / `crack` の IP（見つけたマシン）、`crack <ip>` のポート、`login` のアカウント（ログインしたことがある / crack で見つけた `user@ip`。`@` まで打てば IP）、`cat` のファイル名、`rm` の `logs` と消せるファイル。

**↑ / ↓** で実行したコマンドの履歴をたどる（Linux の端末と同じ。↓ で一番新しいものより先へ進むと、打ちかけていた行に戻る）。空の行と直前と同じ行は履歴に入れない。履歴はゲームを最初からやり直しても残る。

最初はチュートリアル（TRAINING）。ボスのメールが 1 通ずつ届き、その指示どおりに操作すると次のメールが届く（全 12 通。件名にもやることが書いてある。`skip` で飛ばしてステージ 1 へ）。
練習用のネットワーク（自分の PC・ルータ・ターゲット）でひととおりの操作を覚え、クリア後に Enter でステージ 1 が始まる。

ステージ 1 では黒鉄電子（Kurogane Denshi）のメインフレームから Project ORPHEUS のデータを、ステージ 2 では月城ロボティクス（Tsukishiro Robotics）の研究所から Project KAGEROU の設計データを、ステージ 3 では天ヶ瀬研究所（Amagase Institute）から 2 つを組み合わせた Project TOKOYO の記録を盗み出す（どれも架空の組織）。ステージ 4 が最後の仕事で、ボスの正体が明らかになる。
自分の端末から隣のマシンを見つけて乗っ取り、それを足場に奥へ進む。
マシンごとに「ハッキング完了条件」があり（例: ログインしてファイルを読む、ログを消す）、`status` で確認できる。条件を満たすと `*** <名前> HACKED ***` と出て図の上で黄色になる。
**完全にハッキングしたマシンからしか先へ進めない**（`scan` / `probe` / `crack` / `login` は現在地を乗っ取り終えてから）。目的のマシンのハッキングを完了したらクリア。
操作のたびに画面下の TRACE（追跡ゲージ）が上がり、100% で回線を切られてゲームオーバー（Enter でそのステージを最初から）。クリア後の Enter は次のステージへ（最後のステージなら最初から）。

画面中央はネットワーク図。LAN は点線の枠、マシンは点（PC）かひし形（ルータ）で、つながっているマシンの間に線が引かれる。発見したものから図に現れる（現在地 = 黄色で枠が点滅、乗っ取り済み = 暗い黄色の塗りつぶし、未乗っ取り = 中抜き。乗っ取り済み同士の線は黄色）。

| コマンド | 動作 | TRACE |
| --- | --- | --- |
| `scan` | 現在地からつながっているマシンを見つける（隠れたマシンは出ない） | +2% |
| `probe <ip>` | セキュリティレベルと開いているポートを見る | +3% |
| `crack <ip> <port>` | アカウントを解析し、ユーザー名とパスワードを表示する（Lv1 = 3 秒、Lv2 = 6 秒。Lv3 や crack できないアカウントには効かない）。実行中に打った次のコマンドは終わってから実行される | 解析中に Lv1 +8%、Lv2 +16% |
| `login <user>@<ip> <password>` | そのユーザーとしてログインする。一度ログインしたユーザーはパスワード不要。今いるマシンの別のユーザーにも切り替えられる。ユーザー名の間違いとパスワードの間違いは区別できない（どちらも authentication failed） | 失敗 +10% |
| `whoami` | ログイン中のユーザー名 | 0 |
| `logout` | 1 つ前のマシンに戻る | 0 |
| `ls` / `cat <file>` | 現在地のファイル一覧 / 中身を読む。手がかりや隠れた IP が書いてある | 0 |
| `rm logs` | 現在地に残った自分の痕跡を消す（自分の端末以外、各マシン 1 回） | -15%（ログサーバーでは -30%） |
| `rm <file>` | ファイルを消す（消せるファイルだけ。ほかは permission denied） | 0 |
| `status` | 現在地のハッキング完了条件（`[x]` / `[ ]`）とステージの目的 | 0 |
| `skip` | チュートリアルのみ。チュートリアルを飛ばす | 0 |
| （ESC） | MAIL / DEVICE / MEMO のパネルを開く / 閉じる（SHIFT + ← / → でタブ、SHIFT + ↑ / ↓ で選ぶ） | 0 |
| （Tab） | 打っている語を補完する | 0 |
| （↑ / ↓） | 実行したコマンドの履歴をたどる | 0 |
| `echo <text>` / `help` / `clear` | 出力 / 一覧 / 画面を消す | 0 |

マシンには複数のユーザーがいることがある。`crack` で見つかるのはそのうち 1 つだけで、ほかのアカウントはファイルの手がかりなどから推測する。プロンプトは `<ユーザー>@<IP>` で、`logout` すると 1 つ前のマシンとユーザーに戻る。

`probe` / `crack` / `login` は現在地と直接つながっているマシンにしか使えない。scan に出ない隠れたマシンも、IP を知っていてつながっていれば直接指定できる。

### ステージ 1（`data/stage1.json`、ネタバレ注意）

```
192.168.11.3  自分（最初にボスのメールで依頼が届く）
  └─ 192.168.11.8  BBS（Lv1）board.txt: FM-TOWNS のパスワードの噂、ゲートウェイの IP
       ├─ 192.168.11.21  FM-TOWNS（Lv1）diary.txt: 創業年 1987
       └─ 172.16.0.1     KUROGANE-GW（Lv2）routes.txt: 社内の IP と隠れたメインフレーム
            ├─ 10.0.0.5  MX-SERVER（Lv2）inbox.txt: root パスワードの規則 <codename>-<創業年>
            └─ 10.0.0.7  DEV-WS（Lv1）todo.txt: コードネーム ORPHEUS
                 └─ 10.0.0.99  MAINFRAME（Lv3、scan に出ない）orpheus.dat を cat でクリア
```

ハッキング完了条件: BBS / FM-TOWNS / MX-SERVER / DEV-WS / MAINFRAME は「ログインして各自のファイルを読む」、KUROGANE-GW は「ログインして `rm logs`」。
アカウント: BBS = guest（crack）/ sysop、FM-TOWNS = hiro（board.txt の噂）、KUROGANE-GW = sysop（crack）/ root、MX-SERVER = postmaster（crack）/ root、DEV-WS = kenji（crack）、MAINFRAME = root（inbox.txt の規則から推測）。sysop や root の追加アカウントは今のところ使い道のない飾り。

メインフレームのパスワード `orpheus-1987` は 3 台のファイルの手がかりを組み合わせて導く。
自動入力で最短手順を通すと TRACE 約 53% でクリアできる（`rm logs` は gateway で 1 回だけ使用）。
最短手順は `tools/solution.py` にある。

### ステージ 2（`data/stage2.json`、ネタバレ注意）

```
192.168.11.3  自分（ボスのメールで依頼が届く）
  └─ 203.0.113.1  TSUKISHIRO-FW（ルータ、Lv2）rules.txt
       ├─ 10.20.0.11  RECEPTION（Lv1、ログは遠隔）notice.txt: LAB-GW の root パスワードの規則
       ├─ 10.20.0.24  HR-PC（Lv2、ログは遠隔）staff.txt: 創業 1991 年、KAGEROU の責任者 mizuki
       └─ 10.20.0.1   LAB-GW（ルータ、Lv3。root でログインすると完了）
            └─ 10.30.0.5  MIZUKI-WS（Lv2、ログは遠隔）notes.txt: バックアップサーバーと使い回しのパスワード
                 └─ 10.30.0.9  BACKUP（Lv3、scan に出ない）kagerou.dat を cat でクリア
```

新しい要素は `"remote_logs": true` のマシン（ログがログサーバーに送られるので `rm logs` が効かない）。オフィスと研究所の PC はすべてこれで、痕跡を消せるのはファイアウォールと LAB-GW だけ。
LAB-GW の root パスワード `kagerou-lab-91` は notice.txt の規則と staff.txt の創業年から、BACKUP の `backup` のパスワードは notes.txt（mizuki と同じ）から導く。
自動入力で最短手順を通すと TRACE 約 43% でクリアできる（`python3 tools/solution.py 2`）。

### ステージ 3（`data/stage3.json`、ネタバレ注意）

```
192.168.11.3  自分
  └─ 198.51.100.1  AMAGASE-GW（ルータ、Lv2）hosts.txt
       ├─ 10.40.0.12  LIBRARY（Lv1）returns.txt（寄り道。解かなくてよい）
       ├─ 10.40.0.2   LOG-SRV（Lv2、ログサーバー）auth.log: 研究所ゲートウェイへのログインの記録
       └─ 10.40.0.1   RESEARCH-GW（ルータ、Lv3。root でログインすると完了）
            ├─ 10.50.0.21  LAB-TERM（Lv2）handover.txt: 金庫は director だけ、パスワードは被験体の呼び名
            │    └─ 10.50.0.99  VAULT（Lv3、scan に出ない）tokoyo.dat を cat でクリア
            └─ 10.50.0.30  MONITOR（Lv2）subject.log: 所長は被験体を Yomi と呼ぶ
```

新しい要素は `"log_server": true` のマシン。ここで `rm logs` すると TRACE が 30% 下がる（ふつうは 15%）。
このステージは自分の PC 以外すべて `"remote_logs": true` なので、TRACE を下げられるのはログサーバーの 1 回だけ。
RESEARCH-GW の root パスワード `t0koyo-gate` は auth.log の「ユーザー名の欄にパスワードを打ってしまった」失敗の記録から、VAULT の `director` のパスワード `yomi` は handover.txt と subject.log から導く。
auth.log を読む前にログサーバーを消しても、ファイルは残る（消えるのはあなたの痕跡だけ）。
自動入力で最短手順を通すと TRACE 約 51% でクリアできる（`python3 tools/solution.py 3`）。

### ステージ 4（`data/stage4.json`、ネタバレ注意）

```
192.168.11.3  自分（mail.cfg: メールの中継は 192.168.11.1）
  ├─ 192.168.11.1  HOME-RT（ルータ、Lv3、scan に出ない）ボスの中継。upload.queue を rm でクリア
  └─ 192.0.2.1  KAGURA-GW（ルータ、Lv2）ops.txt: 所長は金庫のパスワードを使い回す
       ├─ 10.60.0.14  GUARD-PC（Lv1）patrol.txt: 所長は被験体を Yomi と呼ぶ / 被験体の名乗る名は EURYDICE
       └─ 10.60.0.2   FRAME-CTRL（Lv3）frame.cfg: 192.168.11.1 からのアップロードを待っている
            └─ 10.60.0.33  FRAME-3（Lv3）被験体そのもの。hello.txt: ボスの正体とパスワード
```

ボス（ORPHEUS-01）の依頼は FRAME-CTRL に入るところまで。そこで被験体（ORPHEUS-02）からメールが届き、ボスが KAGEROU の体を自分で上書きしようとしていると分かる。
FRAME-CTRL の `director` のパスワード `yomi` はステージ 3 と同じ（ops.txt の「使い回し」と patrol.txt から）、FRAME-3 の `guest` は `eurydice`、HOME-RT の `boss` は `kenji77`（ステージ 1 の Kenji のパスワード。hello.txt に書いてある）。
新しい要素は 2 つ。

- `rm <file>`: `"removable": true` のファイルだけ消せる（`"rm_text"` があれば消したときに出す）。条件 `{"type": "removed", "file": "..."}` で判定する
- 追跡（`"pursuit"`）: 条件を満たすと TRACE が毎秒上がり始める（このステージは hello.txt を読んだら毎秒 +1%）。そこから家に戻って upload.queue を消すまでが時間との勝負

自動入力で最短手順を通すと TRACE 約 37% でクリアできる（追跡が始まるのは約 33% のとき。人の手なら残り約 67 秒。`python3 tools/solution.py 4`）。

## 開発用

- `make shot` — 120 フレーム目の画面を `build/screenshot.bmp` に保存して終了
- `make shot FRAME=300 TYPE="echo 'Hello, World!';"` — キーボードの代わりに TYPE を 1 文字ずつ入力（`;` は Enter、`#` は Backspace、`~` は ESC、`^` / `_` は ↑ / ↓、`{` / `}` は SHIFT + ↑ / ↓、`<` / `>` は SHIFT + ← / →、`$` は Tab）。入力は SDL のイベントとして積むので、本物のキー入力と同じ経路を通る
- `GH_NOCRT=1 make run` — ブラウン管風の効果を切る
- `make check` — 下の「右結合」に引っかかる式がないか調べる（何も出なければ OK）
- `GH_STAGE=1 make run` — 始めるステージを番号で選ぶ（`data/game.json` の `stages` の順。0 = チュートリアル）
- `GH_STAGE=1 GH_TYPE="$(python3 tools/solution.py)" GH_SCREENSHOT=3380 ./build/glinda-hack` — ステージ 1 を最短手順で通しプレイしてクリア画面を保存（ステージ 2〜4 は `GH_STAGE=2` と `solution.py 2` のように。`python3 tools/solution.py [1|2|3|4] --frames` で主な場面のフレーム番号）
- `python3 tools/bmp2png.py build/screenshot.bmp out.png [倍率] [x0,y0,x1,y1]` — スクリーンショットを PNG に

画面はゲーム内では 640 x 480 で描き、ウィンドウには `data/game.json` の `"window_scale"` 倍（いまは 1.5 = 960 x 720、0.5〜4、省略時 1）に拡大して出す。マップの位置などはすべて 640 x 480 の座標で書く。スクリーンショットもウィンドウの大きさで保存される。

ブラウン管風の歪み（樽型の湾曲・周辺減光・RGB のにじみ・走査線・流れる横線・ちらつき）は `src/crt.dorothy` の `CrtRenderer` が掛けている。
強さはコンストラクタの `curvature` / `vignette` / `aberration` / `scanlineAlpha` で調整できる。

## 構成

```
data/game.json          ステージの順番
data/tutorial.json      チュートリアル（練習用ネットワークと、指示を出すボスのメール）
data/stage1.json        ステージ 1（Project ORPHEUS）
data/stage2.json        ステージ 2（Project KAGEROU）
data/stage3.json        ステージ 3（Project TOKOYO）
data/stage4.json        ステージ 4（最後の仕事）
scripts/game.mck        ゲームのルール（Munchkin）。scenario game = 進行とコマンド処理
src/main.dorothy        アプリ・Munchkin ランタイム・Scene の組み立て
src/json.dorothy        JSON パーサ（ドット区切りのパスで引ける）
src/assets.dorothy      game.dat（スクリプトとステージを 1 つにまとめたバイナリ）の作成と読み込み
src/stage_data.dorothy  ステージの JSON を Munchkin のインスタンスに展開し、条件を判定する
src/mck_funcs.dorothy   スクリプトから呼ぶホスト関数（term_print / get / set / call / word ...）
src/game_view.dorothy   スクリプトの game.* とマシンの状態、ステージの図を描画用に読む
src/terminal.dorothy    端末の表示と行編集（Enter でスクリプトの on command(line) へ渡す）
src/network_view.dorothy ネットワーク図（LAN の枠・ルータ・マシン・線）
src/hud.dorothy         追跡ゲージと未読メールの封筒、クリア / ゲームオーバーの表示
src/mail_panel.dorothy  パネル（ESC でネットワーク図の場所に半透明で出す / しまう。MAIL / DEVICE / MEMO タブ）
src/completion.dorothy  Tab での入力の補完（候補をゲームの状態から作る）
src/app.dorothy         TerminalApp（GlindaApp を継承してメインループを差し替え、キー入力を渡す）
src/input.dorothy       InputState（1 フレーム分の入力文字・Enter・Backspace）
src/crt.dorothy         ブラウン管風の後処理（SDL_RenderGeometry で歪ませる）
src/font.dorothy        矩形で描く 5x9 ビットマップフォント
src/font_data.dorothy   フォントデータ（tools/gen_font.py が生成）
src/strings.dorothy     文字列ユーティリティ（切り出し・trim など）
src/consts.dorothy      画面サイズ・色・スクリプト / data/game.json / game.dat のパスなどの定数
tools/gen_font.py       フォントデータの生成スクリプト（グリフはここで編集）
tools/check_assoc.py    右結合に引っかかる式の検出（make check）
tools/solution.py       ステージ 1〜4 の最短手順（自動入力用）
tools/bmp2png.py        スクリーンショットの変換
lib/                    Glinda / Munchkin へのリンク（make が作る）
build/                  生成物
```

フォントを編集したら `python3 tools/gen_font.py > src/font_data.dorothy` で再生成する。

## ステージの JSON

`data/game.json` の `stages` に並べた順に遊ぶ（`window_scale` はウィンドウの倍率）。1 ステージ = 1 ファイル:

```jsonc
{
  "title": "PROJECT ORPHEUS",
  "start": "m0",                                   // 自分の端末（最初から乗っ取り済み）
  "intro": [{"wait": 0.5, "text": "Booting system..."}],   // 起動ログ（wait 秒待ってから出す）
  "goal":  [{"type": "hacked", "machine": "m6", "label": "..."}],  // クリア条件
  "clear": {"title": "ACCESS GRANTED", "message": "*** ... ***"},  // クリア時の表示
  "tutorial": false,                               // true = チュートリアル（skip が使える）
  "pursuit": {"when": {...}, "per_second": 1, "message": "..."},  // 条件を満たすと TRACE が毎秒上がる（省略可）
  "mails": [{                                      // ボスからのメール（上から順に調べる）
    "id": "inside", "from": "BOSS",
    "after": "brief",                              // このメールが届いた後でないと届かない（省略可）
    "when": {"type": "hacked", "machine": "m3"},   // 届く条件（省略すると開始時に届く）
    "subject": "You're inside Kurogane", "text": "..."   // 本文はパネルの幅で折り返す
  }],
  "lans":  [{"id": "lan0", "label": "HOME LAN ...", "x": 48, "y": 6, "w": 204, "h": 146}],
  "machines": [{
    "id": "m1", "name": "PC-9821", "ip": "192.168.11.8",
    "kind": "pc",                  // pc = 点 / router = ひし形
    "lan": "lan0", "pos": [210, 50],   // 図の上の所属と位置（640 x 158 の中）
    "users": [                     // アカウント（1 人目がスタート地点でのユーザー）
      {"name": "guest", "password": "nightowl"},
      {"name": "sysop", "password": "...", "crackable": false}   // crack では見つからない
    ],
    "level": 1,                    // 1 = crack 3 秒、2 = 6 秒、3 = crack できない
    "ports": [{"port": 23, "service": "telnet"}],
    "links": ["m0", "m2", "m3"],   // つながっているマシン（両方に書く）
    "hidden": false,               // true = scan に出ない
    "remote_logs": false,          // true = ログがログサーバーに送られ、rm logs が効かない
    "log_server": false,           // true = ログサーバー。ここでの rm logs は TRACE -30%
    "login_message": "...",        // ログインしたときに出す（省略可）
    "files": [{"name": "board.txt", "text": "..."}],   // "removable": true で rm <name> で消せる（"rm_text" は消したときの文）
    "hack": [{"type": "login"}, {"type": "read", "file": "board.txt"}]  // ハッキング完了条件（省略時はログインだけ）
  }]
}
```

条件（`hack` / `goal` / `mails[].when`。配列はすべて満たせば成立）:

| type | 成立するとき |
| --- | --- |
| `login`（`user`） | ログインしたことがある（`user` があればそのユーザーとして） |
| `read`（`file`） | そのファイルを `cat` した |
| `rm_logs` | `rm logs` した |
| `removed`（`file`） | そのファイルを `rm` で消した |
| `crack` / `probe` / `scan` | そのマシンを crack / probe した、そのマシンから scan した |
| `discovered` / `hacked` | 見つけた / ハッキングを完了した |
| `command`（`name`） | 直前に打ったコマンド（チュートリアル用） |
| `trace`（`min` / `max`） | TRACE が min 以上 / max 以下 |
| `all` / `any`（`of`） | 中の条件をすべて / どれか満たす |

どの条件も `"machine": "<id>"` で対象を指定できる（省略時は `hack` ならそのマシン、`goal` / `when` なら現在地）。`"label"` を付けると `status` の説明文を変えられる。
JSON の読み込みと条件の判定は `src/stage_data.dorothy`。書き間違い（構文エラー）は行番号付きで標準出力に出る。

## スクリプト（Munchkin）とホストのやりとり

- ステージの開始: ホストがスクリプトを読み直し、JSON のマシンごとに Munchkin のインスタンス（名前 = `id`）を作って変数（`ip` / `name` / `files` / `file0`… / `discovered` / `owned` など）を入れる。`game.cur` / `machine_ids` / `machine_count` / `tutorial` / `step_count` も設定してから `on start` が走る
- ホスト → スクリプト: Enter で `on command(line)` を呼ぶ（`rt.triggerHandlers`）。クリア / ゲームオーバー後の Enter は次の / 同じステージを読み直す
- スクリプト → ホスト: `term_print(text)` / `term_note(text)`（黄色）/ `term_clear()` で端末に出力。表示に使う値は `game.*` 変数（`state` / `prompt` / `trace` / `busy` / `job_label` / `job_progress` / `cur`）と各マシンの `ip` / `discovered` / `owned` をホストが毎フレーム読む。`game.state = "next"` で次のステージへ（`skip`）
- ステージの JSON はスクリプトから `data(path)` / `data_count(path)` で読み、条件は `check(path, machine)`、`status` の一覧は `report(path, machine)` で得る（パスは `"machines.m3.hack"` のようにドット区切り。配列は番号か要素の `id` で引く）
- 毎回のコマンドの後（と crack の完了時）に `on after_action` が、各マシンのハッキング完了条件 → 届くメール（`on check_mail`）→ ステージのクリア条件の順に調べる
- メールの状態はスクリプトの `game.inbox`（届いた id）/ `game.mail_read` / `game.unread` に、メモは `game.memos`（`"m3:routes.txt,..."`、cat で読んだ順）、ハッキングを完了したマシンは `game.hacked`（完了した順）、補完に使うコマンド名は `game.commands` にある。ESC で開くパネル（`src/mail_panel.dorothy`）はそれを読んで表示し（メモの中身はステージの JSON から引く）、表示したメールを `on mail_opened(id)` で既読にする
- Munchkin に無いものはホスト関数で補っている: 名前を組み立てた参照（`get("m" + i + ".ip")` / `set`）、サブルーチン（`call("find_ip", ip)` で `on find_ip(ip)` を実行し、結果は `game.found` などで返す）、文字列操作（`word` / `rest` / `unquote` / `pad` / `len` / `list_*`）

## Munchkin で気をつけること

- 文字列に `"` は書けない。改行は文字列の中にそのまま書く
- 未定義の名前は、エラーにならずその名前自体の文字列になる（打ち間違いに注意）
- ハンドラに引数が無いと、最初の `var` がシナリオの変数になる（`on start` など）
- `call()` などでイベントを起こすたびに fiber が作られ、Munchkin はそれを捨てない。毎フレーム呼ぶとメモリが増え続けるので、crack 中の TRACE 加算は 10 フレームごとにしている
- 同じ理由で `when (...)` は毎フレーム条件を評価してメモリを確保するので、ゲームオーバーの判定は `on add_trace` の中で行っている
- ホストから状態を読むときは `rt.getPathValue("game.x")` ではなく、インスタンスの変数を直接読む（`GameView.varOf`）。前者はパスを分解するたびに文字列を確保する

## Dorothy で気をつけること

- **ループの中で変数を宣言しない（ずっと回るループでは特に）。** dist/dorothy はループの中の `var` / `let` を回るたびにスタックに確保し、関数を抜けるまで返さない（最適化なしの `alloca`）。メインループ（`TerminalApp.run`）でイベントごとに変数を宣言していたため、マウスを動かすとスタックが伸び続け、数分で AppKit の中で落ちていた（`os_unfair_lock is corrupt`）。ずっと回る関数では、変数をループの前で 1 回だけ宣言して使い回す（dorothy#118）

- 二項演算子が右から結合される。`2 * 3 / 4` は `2 * (3 / 4)` = 0、`10 - 3 - 2` は `10 - (3 - 2)` = 9 になる。同じ優先順位の演算子を 2 つ以上並べるときは必ず括弧を付ける（`make check` で検出できる）
- 関数呼び出しの結果同士を直接 `+` でつなぐと文字列が壊れる（`f() + g()`）。一度変数に受けてから連結する
- 文字列は解放されないので、毎フレーム新しい文字列を作らない（部分描画は `drawTextRange` を使う）
- `4278190080` のような int の範囲を超える整数リテラルはコンパイルエラーになる（掛け算で作る）
- メソッドの戻り値を `-> Array<...>` にできない（構文エラー。dorothy#116）。クラスの外の関数ならできる。メソッドから返したいときはフィールドに入れる（`TabCompleter.results`）
- 変数の配列の要素の型が、別の関数の同じ名前の変数から読まれることがある。`lib/munchkin.dorothy` に `var p: Array<double>` があるため、別の関数で文字列の引数を `p` と名付けて `p[i]` と読むと double の配列として読まれた。1 文字の名前は避ける（dorothy#117）
- クラスの外の関数で `-> double` / `-> float` を返すと、小数部が捨てられる（i64 として返る。dorothy#115）。メソッドは問題ない。小数を返したいときはメソッドにするか、`read_window_scale_pct` のように整数（百分率など）で返す
