# -*- coding: utf-8 -*-
"""Windows EXE 테스트 (GitHub Actions에서): 만든 EXE가 켜지고, 창이 뜨고, 오류 없이 버티는지.
  1) 한국어 · 가짜 레이스로 켜기 → 창 찾기 → 20초 버티기 → 로그에 오류 없는지 · 기록이 쌓이는지
  2) 영어로 켜기 → 로그에 language=en
사용: python tools/win_test.py dist/iRacing_AI_Assistant/iRacing_AI_Assistant.exe"""
import ctypes
import json
import os
import subprocess
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

exe = os.path.abspath(sys.argv[1])
app_dir = os.path.dirname(exe)
log = os.path.join(app_dir, "data", "log.txt")
PROBLEMS = []


def bad(m):
    PROBLEMS.append(m)
    print("  ❌", m, flush=True)


def ok(m):
    print("  ✅", m, flush=True)


def windows_with(text):
    found = []
    user32 = ctypes.windll.user32
    proto = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        n = user32.GetWindowTextLengthW(h)
        if n and user32.IsWindowVisible(h):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(h, buf, n + 1)
            if text in buf.value:
                found.append(buf.value)
        return True
    user32.EnumWindows(proto(cb), 0)
    return found


def run(lang, seconds):
    cfg = {"language": lang, "check_updates": False, "voice_enabled": False}
    with open(os.path.join(app_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    p = subprocess.Popen([exe, "--sim", "--speed", "100", "--no-voice"])
    time.sleep(seconds)
    alive = p.poll() is None
    wins = windows_with("iRacing AI Assistant")
    p.kill()
    time.sleep(1)
    text = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else ""
    return alive, wins, text


print("== 1. 한국어 · 가짜 레이스", flush=True)
alive, wins, text = run("ko", 25)
(ok if alive else bad)("EXE가 25초 동안 켜져 있음")
(ok if wins else bad)(f"창 찾음: {wins}")
(ok if "Traceback" not in text else bad)("로그에 오류 없음" if "Traceback" not in text else text[-1500:])
(ok if "language=ko" in text else bad)("한국어로 켜짐")
(ok if "[단축키] 음성 질문 = F5" in text else bad)("단축키 F5 등록됨")
(ok if "WebView2 창을 못 띄움" not in text and "pywebview 없음" not in text else bad)("새 화면(WebView2)으로 켜짐")
(ok if "[화면] 화면 연결됨" in text and "[화면] 상태 받아 가는 중" in text else bad)("화면 ↔ 프로그램 연결 (JS가 파이썬을 부름)")
(ok if "recursion" not in text and "Error" not in text else bad)("화면 연결 오류 없음")
print("--- log ---\n" + text[-1200:], flush=True)

print("== 2. 영어", flush=True)
alive, wins, text = run("en", 15)
(ok if alive and wins else bad)(f"영어로 켜짐 · 창 {wins}")
(ok if "language=en" in text and "Traceback" not in text else bad)("로그: language=en, 오류 없음")

# 테스트가 만든 설정 · 기록은 지움 (안 지우면 zip에 섞여 들어가서 사용자 설정이 '음성 끔 · 업데이트 확인 끔'으로 시작함)
import shutil
for f in ("config.json",):
    try:
        os.remove(os.path.join(app_dir, f))
    except OSError:
        pass
shutil.rmtree(os.path.join(app_dir, "data"), ignore_errors=True)
(ok if not os.path.exists(os.path.join(app_dir, "config.json")) else bad)("테스트 설정 파일 지움 (배포 zip에 안 들어감)")

print()
if PROBLEMS:
    print(f"문제 {len(PROBLEMS)}개")
    sys.exit(1)
print("문제 없음")
