# Windows（MSYS2 / MinGW）か。$(OS) が渡らない環境もあるので uname でも見る
UNAME_S := $(shell uname -s 2>/dev/null)
WINDOWS := $(strip $(filter Windows_NT,$(OS))$(findstring MINGW,$(UNAME_S))$(findstring MSYS,$(UNAME_S)))

ifneq ($(WINDOWS),)
# Windows: MSYS2 の UCRT64 シェルでビルドする（README の「Windows でのビルド」）
DOROTHY_DIR ?= ../dorothy
DOROTHY     ?= $(DOROTHY_DIR)/dist/dorothy.exe
# MSYS2 の SDL2（sdl2-compat）の pkg-config は SDL2main と -mwindows を付けるが、
# Dorothy の main は SDL_main に置き換わらないので SDL2 本体だけをリンクする
SDL_FLAGS   := -lSDL2
# src/platform.c の ImmDisableIME（IME を止める）
SYS_LIBS    := -limm32
SDL_BIN     := $(or $(MINGW_PREFIX),/ucrt64)/bin
EXE         := .exe
PYTHON      ?= python
# リリース版はシンボルを落とし、コンソールの窓を出さない（GUI サブシステム）
RELEASE_LDFLAGS := -s -mwindows
PLATFORM    := windows-x64
else
DOROTHY_DIR ?= $(HOME)/Documents/CppProjects/dorothy
# /usr/local/bin/dorothy (10/25) は pointer 型に未対応のため、リポジトリのビルドを使う
DOROTHY     ?= $(DOROTHY_DIR)/dist/dorothy
SDL_FLAGS   := $(shell pkg-config --cflags --libs sdl2)
SYS_LIBS    :=
EXE         :=
PYTHON      ?= python3
RELEASE_LDFLAGS :=
PLATFORM    := $(shell uname -s | tr A-Z a-z)-$(shell uname -m)
endif
CLANG       ?= clang

TARGET := build/glinda-hack$(EXE)
SRCS   := $(wildcard src/*.dorothy)
# OS ごとの処理（C）。game.ll と一緒にリンクする
C_SRCS := src/platform.c
# スクリプトとステージを 1 つにまとめたバイナリ（配布用）
BUNDLE := build/game.dat
ASSETS := $(wildcard scripts/*.mck) $(wildcard data/*.json)
GLINDA := lib/glinda.dorothy
MUNCHKIN := lib/munchkin.dorothy

.PHONY: all run shot check clean bundle package release

all: $(TARGET)

ifneq ($(WINDOWS),)
# Windows ではシンボリックリンクが使えない（コピーになる）ことがあり、コピーだと Munchkin の中の
# 相対 import（../glinda/glinda.dorothy）が辿れない。代わりに dorothy リポジトリの絶対パスを
# import するだけのファイルを置く
DOROTHY_ABS = $(shell cygpath -m "$(abspath $(DOROTHY_DIR))")

$(GLINDA):
	mkdir -p lib
	echo 'import "$(DOROTHY_ABS)/frameworks/glinda/glinda.dorothy";' > $@

$(MUNCHKIN):
	mkdir -p lib
	echo 'import "$(DOROTHY_ABS)/frameworks/munchkin/munchkin.dorothy";' > $@
else
# Glinda はコピーせず dorothy リポジトリへのシンボリックリンクで参照する
$(GLINDA):
	mkdir -p lib
	ln -sf $(DOROTHY_DIR)/frameworks/glinda/glinda.dorothy $@

# Munchkin（スクリプト言語）も同じくリンクで参照する
$(MUNCHKIN):
	mkdir -p lib
	ln -sf $(DOROTHY_DIR)/frameworks/munchkin/munchkin.dorothy $@
endif

$(TARGET): $(SRCS) $(C_SRCS) $(GLINDA) $(MUNCHKIN)
	mkdir -p build
	$(DOROTHY) --emit-llvm src/main.dorothy > build/game.ll
	$(CLANG) -x ir build/game.ll -x none $(C_SRCS) -o $@ -Wno-override-module $(SDL_FLAGS) $(SYS_LIBS)
ifneq ($(WINDOWS),)
	# MSYS2 のシェルの外（エクスプローラーや PowerShell）からも起動できるよう、使う DLL を横に置く
	# （SDL2.dll は sdl2-compat で、SDL3.dll を実行時に読み込むので ldd には出ない）
	cp $$( (echo $(SDL_BIN)/SDL2.dll; ldd $@ $(SDL_BIN)/SDL2.dll $(wildcard $(SDL_BIN)/SDL3.dll) | awk '$$3 ~ /^\/(ucrt64|mingw64|clang64)\// {print $$3}') | sort -u) build/
endif

run: $(TARGET)
	./$(TARGET)

# 開発用: FRAME フレーム目の画面を build/screenshot.bmp に保存して終了
#   TYPE を渡すとキーボードの代わりに入力する（';' は Enter、'#' は Backspace）
#   例: make shot FRAME=300 TYPE="echo 'Hello, World!';"
FRAME ?= 120
TYPE  ?=
shot: $(TARGET)
	GH_SCREENSHOT=$(FRAME) GH_TYPE="$(TYPE)" ./$(TARGET)

# scripts/game.mck（コンパイル済み）と data/*.json を 1 つのバイナリ build/game.dat にまとめる
# ゲーム自身が GH_PACK=<出力先> で作る（形式は src/assets.dorothy）
bundle: $(BUNDLE)

$(BUNDLE): $(TARGET) $(ASSETS)
	GH_PACK=$@ ./$(TARGET)

# 配布用: 実行ファイル（Windows では DLL も）と game.dat を build/package にまとめる
# game.dat を相対パスで読むので、このフォルダの中で起動する（ダブルクリックでよい）
package: $(TARGET) $(BUNDLE)
	rm -rf build/package
	mkdir -p build/package
	cp $(TARGET) $(BUNDLE) build/package/
	if ls build/*.dll >/dev/null 2>&1; then cp build/*.dll build/package/; fi

# リリース版: 最適化した実行ファイルを game.dat（Windows では DLL も）と一緒に
# build/release/glinda-hack にまとめ、build/glinda-hack-<版>-<OS>.zip にする（版は git describe）
# 最適化は -O1。-O2 にすると Dorothy の出力した IR のせいか、文字列定数を free して落ちる
# （saveScreenshot で確認した。-O1 なら全ステージを通しで遊べる）
VERSION     := $(shell git describe --tags --always --dirty 2>/dev/null || echo dev)
RELEASE_DIR := build/release/glinda-hack
RELEASE_ZIP := build/glinda-hack-$(VERSION)-$(PLATFORM).zip
release: $(TARGET) $(BUNDLE)
	rm -rf build/release $(RELEASE_ZIP)
	mkdir -p $(RELEASE_DIR)
	$(CLANG) -x ir build/game.ll -x none $(C_SRCS) -O1 -o $(RELEASE_DIR)/glinda-hack$(EXE) -Wno-override-module $(RELEASE_LDFLAGS) $(SDL_FLAGS) $(SYS_LIBS)
	if ls build/*.dll >/dev/null 2>&1; then cp build/*.dll $(RELEASE_DIR)/; fi
	cp $(BUNDLE) $(RELEASE_DIR)/
	if command -v zip >/dev/null 2>&1; then \
		(cd build/release && zip -qr ../$(notdir $(RELEASE_ZIP)) glinda-hack); \
	else \
		bsdtar -a -cf $(RELEASE_ZIP) -C build/release glinda-hack; \
	fi
	@echo "release: $(RELEASE_ZIP)"

# 右結合の演算子に引っかかる式がないか調べる（何も出なければ OK）
check:
	$(PYTHON) tools/check_assoc.py src

clean:
	rm -rf build
