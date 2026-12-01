#!/usr/bin/env python3
"""ステージの最短手順を GH_TYPE 用の文字列にして出す（ネタバレ注意）。

  ';' は Enter、'#' は Backspace（crack の間の時間待ちに使う）、'~' は ESC（'~~' でメールを開いて閉じる）。
  1 文字 4 フレーム、入力は 150 フレーム目から始まる。

使い方:
  GH_STAGE=1 GH_TYPE="$(python3 tools/solution.py)" GH_SCREENSHOT=3240 ./build/glinda-hack
  GH_STAGE=2 GH_TYPE="$(python3 tools/solution.py 2)" GH_SCREENSHOT=<end> ./build/glinda-hack
  GH_STAGE=3 GH_TYPE="$(python3 tools/solution.py 3)" GH_SCREENSHOT=<end> ./build/glinda-hack
  GH_STAGE=4 GH_TYPE="$(python3 tools/solution.py 4)" GH_SCREENSHOT=<end> ./build/glinda-hack
  （GH_STAGE=<n> でそのステージから始める。0 = チュートリアル）
  python3 tools/solution.py [1|2|3|4] --frames   # 主な場面のフレーム番号を表示
"""
import sys

WAIT_LV1 = "#" * 50   # crack Lv1 = 180 フレーム
WAIT_LV2 = "#" * 95   # crack Lv2 = 360 フレーム

STEPS = {
    1: [
        "~~", "scan;", "probe 192.168.11.8;", "crack 192.168.11.8 23;", WAIT_LV1,
        "login guest@192.168.11.8 nightowl;", "cat board.txt;", "scan;",
        "login hiro@192.168.11.21 fm-towns;", "cat diary.txt;", "logout;",
        "probe 172.16.0.1;", "crack 172.16.0.1 22;", WAIT_LV2, "login sysop@172.16.0.1 gate2000;",
        "rm logs;", "cat routes.txt;", "scan;",
        "probe 10.0.0.5;", "crack 10.0.0.5 22;", WAIT_LV2, "login postmaster@10.0.0.5 mx2000;", "cat inbox.txt;", "logout;",
        "probe 10.0.0.7;", "crack 10.0.0.7 22;", WAIT_LV1, "login kenji@10.0.0.7 kenji77;", "cat todo.txt;",
        "probe 10.0.0.99;", "crack 10.0.0.99 22;", "login root@10.0.0.99 orpheus-1987;", "ls;", "cat orpheus.dat;",
    ],
    2: [
        "~~", "scan;", "probe 203.0.113.1;", "crack 203.0.113.1 22;", WAIT_LV2,
        "login netadmin@203.0.113.1 fw-gate-77;", "rm logs;", "scan;",
        "probe 10.20.0.11;", "crack 10.20.0.11 23;", WAIT_LV1,
        "login reception@10.20.0.11 sakura;", "cat notice.txt;", "logout;",
        "probe 10.20.0.24;", "crack 10.20.0.24 22;", WAIT_LV2,
        "login hr@10.20.0.24 hr-0401;", "cat staff.txt;", "logout;",
        "login root@10.20.0.1 kagerou-lab-91;", "rm logs;", "scan;",
        "probe 10.30.0.5;", "crack 10.30.0.5 22;", WAIT_LV2,
        "login mizuki@10.30.0.5 hoshizora;", "cat notes.txt;",
        "login backup@10.30.0.9 hoshizora;", "ls;", "cat kagerou.dat;",
    ],
    3: [
        "~~", "scan;", "probe 198.51.100.1;", "crack 198.51.100.1 22;", WAIT_LV2,
        "login gate@198.51.100.1 amagase-1999;", "cat hosts.txt;", "~~", "scan;",
        "probe 10.40.0.2;", "crack 10.40.0.2 22;", WAIT_LV2,
        "login syslog@10.40.0.2 rotate-daily;", "cat auth.log;", "rm logs;", "logout;",
        "login root@10.40.0.1 t0koyo-gate;", "scan;",
        "probe 10.50.0.21;", "crack 10.50.0.21 22;", WAIT_LV2,
        "login kai@10.50.0.21 kai-nightshift;", "cat handover.txt;", "logout;",
        "probe 10.50.0.30;", "crack 10.50.0.30 23;", WAIT_LV2,
        "login monitor@10.50.0.30 watch;", "cat subject.log;", "logout;",
        "login kai@10.50.0.21 x;", "login director@10.50.0.99 yomi;", "ls;", "cat tokoyo.dat;",
    ],
    4: [
        "~~", "scan;", "probe 192.0.2.1;", "crack 192.0.2.1 22;", WAIT_LV2,
        "login site@192.0.2.1 kagura-gate;", "cat ops.txt;", "~~", "scan;",
        "probe 10.60.0.14;", "crack 10.60.0.14 23;", WAIT_LV1,
        "login guard@10.60.0.14 yakin-3;", "cat patrol.txt;", "logout;",
        "login director@10.60.0.2 yomi;", "cat frame.cfg;", "~~",
        "login guest@10.60.0.33 eurydice;", "cat hello.txt;",
        "logout;", "logout;", "logout;", "login boss@192.168.11.1 kenji77;", "ls;", "rm upload.queue;",
    ],
}

# --frames で出す場面（その文字列を打ち終えた直後）
MARKERS = {
    1: [("brief", "~~"), ("routes", "cat routes.txt;scan;"), ("mainframe", "login root@10.0.0.99 orpheus-1987;ls;")],
    2: [("brief", "~~"), ("office", "rm logs;scan;"), ("lab", "login root@10.20.0.1 kagerou-lab-91;rm logs;scan;"),
        ("backup", "login backup@10.30.0.9 hoshizora;ls;")],
    3: [("brief", "~~"), ("office", "cat hosts.txt;~~scan;"), ("logsrv", "cat auth.log;rm logs;"),
        ("lab", "login root@10.40.0.1 t0koyo-gate;scan;"), ("monitor", "cat subject.log;"),
        ("vault", "login director@10.50.0.99 yomi;ls;")],
    4: [("brief", "~~"), ("site", "cat ops.txt;~~scan;"), ("frame", "cat frame.cfg;~~"),
        ("hello", "cat hello.txt;"), ("home", "login boss@192.168.11.1 kenji77;ls;")],
}

START, PER_CHAR = 150, 4


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    stage = int(args[0]) if args else 1
    s = "".join(STEPS[stage])
    if "--frames" in sys.argv:
        for name, marker in MARKERS[stage]:
            print(f"{name:10}", START + PER_CHAR * (s.index(marker) + len(marker)) + 8)
        print(f"{'end':10}", START + PER_CHAR * len(s) + 20)
        return
    sys.stdout.write(s)


if __name__ == "__main__":
    main()
