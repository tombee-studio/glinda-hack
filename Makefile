DOROTHY_DIR ?= $(HOME)/Documents/CppProjects/dorothy
# /usr/local/bin/dorothy (10/25) は pointer 型に未対応のため、リポジトリのビルドを使う
DOROTHY     ?= $(DOROTHY_DIR)/dist/dorothy
CLANG       ?= clang
SDL_FLAGS   := $(shell pkg-config --cflags --libs sdl2)

TARGET := build/glinda-hack
SRCS   := $(wildcard src/*.dorothy)
GLINDA := lib/glinda.dorothy
MUNCHKIN := lib/munchkin.dorothy

.PHONY: all run shot check clean

all: $(TARGET)

# Glinda はコピーせず dorothy リポジトリへのシンボリックリンクで参照する
$(GLINDA):
	mkdir -p lib
	ln -sf $(DOROTHY_DIR)/frameworks/glinda/glinda.dorothy $@

# Munchkin（スクリプト言語）も同じくリンクで参照する
$(MUNCHKIN):
	mkdir -p lib
	ln -sf $(DOROTHY_DIR)/frameworks/munchkin/munchkin.dorothy $@

$(TARGET): $(SRCS) $(GLINDA) $(MUNCHKIN)
	mkdir -p build
	$(DOROTHY) --emit-llvm src/main.dorothy > build/game.ll
	$(CLANG) -x ir build/game.ll -o $@ $(SDL_FLAGS)

run: $(TARGET)
	./$(TARGET)

# 開発用: FRAME フレーム目の画面を build/screenshot.bmp に保存して終了
#   TYPE を渡すとキーボードの代わりに入力する（';' は Enter、'#' は Backspace）
#   例: make shot FRAME=300 TYPE="echo 'Hello, World!';"
FRAME ?= 120
TYPE  ?=
shot: $(TARGET)
	GH_SCREENSHOT=$(FRAME) GH_TYPE="$(TYPE)" ./$(TARGET)

# 右結合の演算子に引っかかる式がないか調べる（何も出なければ OK）
check:
	python3 tools/check_assoc.py src

clean:
	rm -rf build
