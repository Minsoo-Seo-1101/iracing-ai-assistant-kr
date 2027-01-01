# -*- coding: utf-8 -*-
"""iRacing AI Assistant KR — 시작 파일.

  python main.py            진짜 iRacing
  python main.py --sim      iRacing 없이 가짜 레이스로 테스트
  python main.py --ask "질문"  창 없이 질문 하나만 하고 끝 (테스트용)"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time

from paths import APP_DIR, ensure_config, update_config


def load_config():
    p = ensure_config()
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as e:
        print(f"[설정] config.json 읽기 실패 ({e}) → 기본값으로")
        return {}


def main():
    if getattr(sys, "frozen", False) and (sys.stdout is None or "--console" not in sys.argv):
        # EXE는 검은 창 없이 켜짐 → 메시지는 data/log.txt에 (문제 생기면 이 파일을 보내 달라고 하기)
        try:
            (APP_DIR / "data").mkdir(exist_ok=True)
            log = open(APP_DIR / "data" / "log.txt", "w", encoding="utf-8", buffering=1)
            sys.stdout = sys.stderr = log
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    p = argparse.ArgumentParser(description="iRacing AI Assistant KR")
    p.add_argument("--sim", action="store_true", help="iRacing 없이 가짜 레이스")
    p.add_argument("--speed", type=float, default=10.0, help="가짜 레이스 배속")
    p.add_argument("--ask", help="창 없이 질문 하나 (테스트용)")
    p.add_argument("--warmup", type=float, default=0.0, help="--ask 전에 기다릴 초 (가짜 레이스 기록 쌓기)")
    p.add_argument("--no-voice", action="store_true")
    p.add_argument("--console", action="store_true", help="메시지를 파일 대신 화면에")
    p.add_argument("--tk", action="store_true", help="기본 창(tkinter)으로")
    args = p.parse_args()

    cfg = load_config()
    import i18n                                  # 언어는 config.json "language" (import 할 때 읽음)
    from credits import APP_NAME, VERSION
    print(f"{APP_NAME} v{VERSION} · language={i18n.LANG}")

    from telemetry import IRacingReader, SimReader
    if args.sim:
        reader = SimReader(speed=args.speed)
    else:
        try:
            reader = IRacingReader()
        except Exception as e:
            print(f"[iRacing] pyirsdk를 못 불러옴 ({e}) → 가짜 레이스로")
            reader = SimReader(speed=args.speed)
    from recorder import Recorder
    rec = Recorder(reader).start()
    from tools import Toolbox
    box = Toolbox(rec, reader)
    from voice import Voice
    voice = Voice(cfg, enabled=not args.no_voice)
    voice.muted = not cfg.get("voice_enabled", True)
    from assistant import Assistant
    ai = Assistant(cfg, box, voice)

    def save(values):
        update_config(values)

    if args.ask:                                 # 테스트: 질문 하나
        time.sleep(max(args.warmup, 1.0))
        done = threading.Event()
        ai.on_message = lambda role, text: (print(f"[{role}] {text}", flush=True),
                                            done.set() if role in ("assistant", "error") else None)
        ai.ask_text(args.ask, speak=False)
        done.wait(90)
        time.sleep(0.5)
        os._exit(0)

    def restart():
        frozen = getattr(sys, "frozen", False)
        me = [sys.executable] + ([] if frozen else [os.path.abspath(__file__)]) + sys.argv[1:]
        try:
            if sys.platform == "win32":
                subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & start "" {subprocess.list2cmdline(me)}',
                                 creationflags=0x08000000, close_fds=True)
            else:
                subprocess.Popen(["sh", "-c", 'sleep 2; exec "$0" "$@"'] + me, close_fds=True)
        except Exception as e:
            print(f"[재시작] 실패: {e}")
        os._exit(0)

    # 휠 버튼 (지정했을 때만 켬)
    WHEEL = [None]

    def get_wheel():
        if WHEEL[0] is None:
            try:
                from wheel import WheelInput
                WHEEL[0] = WheelInput(cfg, {"ask": ai.voice_button}, wait=False)
            except Exception as e:
                print(f"[휠] 휠 버튼 기능을 켤 수 없음: {e}")
        return WHEEL[0]
    if (cfg.get("wheel_buttons") or {}).get("ask"):
        get_wheel()

    def rebind_hotkeys():
        try:
            import keyboard
        except Exception as e:
            print(f"[단축키] keyboard 모듈 없음: {e}")
            return
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass                                # 아직 등록한 키가 없으면 나는 오류 (무시)
        key = (cfg.get("hotkeys") or {}).get("ask", "F5")
        if key:
            try:
                keyboard.add_hotkey(key, lambda: threading.Thread(target=ai.voice_button, daemon=True).start())
                print(f"[단축키] 음성 질문 = {key}")
            except Exception as e:
                print(f"[단축키] '{key}' 등록 실패: {e}")
        if WHEEL[0] is not None:
            WHEEL[0].set_actions({"ask": ai.voice_button})

    rebind_hotkeys()
    # 화면: WebView2 창 (예쁜 화면) → 안 되면 기본 창(tkinter)
    from ui import Api, run as run_ui
    api = Api(cfg, rec, ai, voice, save, restart, get_wheel, rebind_hotkeys, sim=args.sim)
    if cfg.get("check_updates", True) and getattr(sys, "frozen", False):
        import updater
        updater.check_async(api.set_update)
    if not args.tk and run_ui(api, cfg, str(APP_DIR / "data")):
        os._exit(0)
    from app import App
    app = App(cfg, rec, ai, voice, save, restart, wheel_getter=get_wheel, sim=args.sim)
    app.rebind_hotkeys = rebind_hotkeys
    app.root.after(300, app.first_run)
    app.run()
    os._exit(0)


if __name__ == "__main__":
    main()
