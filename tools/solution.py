#!/usr/bin/env python3
"""ステージ 1 の最短手順を GH_TYPE 用の文字列にして出す（ネタバレ注意）。

  ';' は Enter、'#' は Backspace（crack の間の時間待ちに使う）、'~' は ESC（'~~' でメールを開いて閉じる）。
  1 文字 4 フレーム、入力は 150 フレーム目から始まる。

使い方:
  GH_STAGE=1 GH_TYPE="$(python3 tools/solution.py)" GH_SCREENSHOT=3240 ./build/glinda-hack
  （GH_STAGE=1 でチュートリアルを飛ばしてステージ 1 から始める）
  python3 tools/solution.py --frames   # 主な場面のフレーム番号を表示
"""
import sys

WAIT_LV1 = "#" * 50   # crack Lv1 = 180 フレーム
WAIT_LV2 = "#" * 95   # crack Lv2 = 360 フレーム

STEPS = [
    "~~", "scan;", "probe 192.168.11.8;", "crack 192.168.11.8 23;", WAIT_LV1,
    "login guest@192.168.11.8 nightowl;", "cat board.txt;", "scan;",
    "login hiro@192.168.11.21 fm-towns;", "cat diary.txt;", "logout;",
    "probe 172.16.0.1;", "crack 172.16.0.1 22;", WAIT_LV2, "login sysop@172.16.0.1 gate2000;",
    "rm logs;", "cat routes.txt;", "scan;",
    "probe 10.0.0.5;", "crack 10.0.0.5 22;", WAIT_LV2, "login postmaster@10.0.0.5 mx2000;", "cat inbox.txt;", "logout;",
    "probe 10.0.0.7;", "crack 10.0.0.7 22;", WAIT_LV1, "login kenji@10.0.0.7 kenji77;", "cat todo.txt;",
    "probe 10.0.0.99;", "crack 10.0.0.99 22;", "login root@10.0.0.99 orpheus-1987;", "ls;", "cat orpheus.dat;",
]

START, PER_CHAR = 150, 4


def main() -> None:
    s = "".join(STEPS)
    if "--frames" in sys.argv:
        def after(marker: str) -> int:
            return START + PER_CHAR * (s.index(marker) + len(marker)) + 8
        print("brief    ", after("~~"))
        print("routes   ", after("cat routes.txt;scan;"))
        print("mainframe", after("login root@10.0.0.99 orpheus-1987;ls;"))
        print("end      ", START + PER_CHAR * len(s) + 20)
        return
    sys.stdout.write(s)


if __name__ == "__main__":
    main()
