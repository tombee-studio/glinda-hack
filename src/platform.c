/*
 * OS ごとの処理（Dorothy から呼ぶ。Makefile が game.ll と一緒にリンクする）
 */
#ifdef _WIN32
#include <windows.h>
#include <imm.h>

static BOOL CALLBACK detach_ime(HWND hwnd, LPARAM unused)
{
    (void)unused;
    ImmAssociateContext(hwnd, NULL);
    return TRUE;
}
#endif

/*
 * このスレッドのウィンドウから IME（日本語入力など）を外す。
 *
 * Windows では、SDL がテキスト入力を始めるとき（SDL_StartTextInput と、ウィンドウにフォーカスが
 * 戻るたび）にウィンドウへ IME を付け直す。IME のオン / オフは既定でアプリ間で共有されるので、
 * 別のアプリで日本語を打ってから戻ると、英数字が IME の変換中の文字になって SDL_TEXTINPUT が
 * 来なくなる（Enter や ESC はキーのイベントなので効く）。
 * このゲームは ASCII しか使わないので、SDL が IME を付けた後にこれを呼んで外す。IME の無い
 * ウィンドウでは、キーがそのまま文字（WM_CHAR）になり、SDL_TEXTINPUT として届く。
 * （ImmDisableIME では Windows 10 以降の IME（TSF）が止まらなかった）
 *
 * macOS などでは何もしない（日本語入力はオフにして遊ぶ。README）。
 */
long long gh_detach_ime(void)
{
#ifdef _WIN32
    EnumThreadWindows(GetCurrentThreadId(), detach_ime, 0);
    return 1;
#else
    return 0;
#endif
}
