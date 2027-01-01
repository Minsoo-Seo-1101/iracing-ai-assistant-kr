# -*- coding: utf-8 -*-
"""로직 테스트 (iRacing · AI 키 · Windows 없이).
  - 가짜 레이스(SimReader)로 기록 장치가 랩 · 연료 · 다른 차 랩을 제대로 적는지
  - AI 도구 9개가 전부 오류 없이 JSON을 돌려주는지 (숫자가 말이 되는지)
  - 가짜 AI(도구를 부르는 척)로 질문 → 도구 호출 → 대답 흐름이 도는지
  - 영어 모드 번역 사전: 빠진 문장 · {0} 자리 틀린 것
실행: python tools/logic_test.py"""
import json
import os
import re
import sys
import time
import types

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.setdefault("RE_LANG", "ko")

PROBLEMS = []


def bad(msg):
    PROBLEMS.append(msg)
    print("  ❌", msg)


def ok(msg):
    print("  ✅", msg)


print("== 1. 가짜 레이스 기록")
from telemetry import SimReader          # noqa: E402
from recorder import Recorder            # noqa: E402
from tools import Toolbox, TOOLS         # noqa: E402

reader = SimReader(speed=400)            # 1랩 ≈ 1.25초
rec = Recorder(reader, poll_s=0.02).start()
time.sleep(14)
v = rec.view()
laps = v["my_laps"]
(ok if len(laps) >= 6 else bad)(f"내 랩 기록 {len(laps)}개")
clean = [l for l in laps if l["clean"]]
(ok if clean and all(300 < l["time_s"] < 700 for l in clean) else bad)(f"클린 랩 {len(clean)}개, 랩타임 범위 정상")
fu = [l["fuel_used_l"] for l in clean if l["fuel_used_l"]]
(ok if fu and all(2 < x < 8 for x in fu) else bad)(f"랩당 연료 {fu[:3]}")
(ok if len(v["car_laps"]) >= 8 else bad)(f"다른 차 랩 기록 {len(v['car_laps'])}대")
(ok if len(v["gap_hist"]) >= 3 else bad)(f"간격 기록 {len(v['gap_hist'])}개")

print("== 2. 도구")
box = Toolbox(rec, reader)
names = [t["name"] for t in TOOLS]
(ok if len(names) == len(set(names)) == 9 else bad)(f"도구 {len(names)}개: {', '.join(names)}")
calls = {"get_status": {}, "get_standings": {}, "get_nearby": {}, "get_my_laps": {"n": 5}, "get_car": {"car": "7"},
         "get_session": {}, "read_telemetry": {"names": ["Speed", "RPM", "없는변수"]},
         "list_telemetry": {"contains": "temp"}, "read_session_yaml": {"section": "WeekendInfo"}}
results = {}
for n, a in calls.items():
    r = box.run(n, a)
    results[n] = r
    try:
        json.dumps(r, ensure_ascii=False, default=str)
    except Exception as e:
        bad(f"{n}: JSON 변환 실패 {e}")
    (ok if "error" not in r else bad)(f"{n} → {str(r)[:110]}")
st = results["get_status"]
(ok if st.get("fuel_l") and st.get("fuel_per_lap_avg5_l") and st.get("laps_of_fuel_left") else bad)(
    f"상태: 연료 {st.get('fuel_l')} L, 랩당 {st.get('fuel_per_lap_avg5_l')}, {st.get('laps_of_fuel_left')}랩")
sd = results["get_standings"]
(ok if sd["rows"] and any(r["is_me"] for r in sd["rows"]) and all(r["class"] == sd["my_class"] for r in sd["rows"]) else bad)(
    f"순위표 내 클래스 {sd['my_class']} {len(sd['rows'])}대, 나 포함")
(ok if box.run("get_standings", {"scope": "all"})["cars"] > sd["cars"] else bad)("순위표 전체 > 내 클래스")
nb = results["get_nearby"]
(ok if nb.get("track_ahead") and nb.get("track_behind") and "laps_vs_me" in nb["track_ahead"] else bad)("주변 차 (트랙 위 앞뒤)")
(ok if box.run("get_car", {"car": "없는차zz"}).get("error") else bad)("없는 차 → 오류 메시지")
(ok if box.run("nope", {}).get("error") else bad)("없는 도구 → 오류 메시지")

print("== 3. 가짜 AI로 질문 흐름")
import assistant as A                    # noqa: E402


class FakeCompletions:
    """첫 호출: get_status 도구를 부름 → 두 번째 호출: 결과를 보고 대답."""

    def __init__(self):
        self.n = 0
        self.seen_tool_result = None

    def create(self, model, messages, tools, max_tokens, **kw):
        self.n += 1
        last = messages[-1]
        if last["role"] == "tool":
            self.seen_tool_result = json.loads(last["content"])
            fuel = self.seen_tool_result.get("fuel_l")
            msg = types.SimpleNamespace(content=f"연료 {fuel} 리터 남았어.", tool_calls=None)
        else:
            call = types.SimpleNamespace(id="c1", function=types.SimpleNamespace(name="get_status", arguments="{}"))
            msg = types.SimpleNamespace(content="", tool_calls=[call])
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


class FakeVoice:
    def __init__(self):
        self.said = []
        self.muted = False

    def say(self, t, urgent=False):
        self.said.append(t)


fake = FakeCompletions()
vo = FakeVoice()
ai = A.Assistant({"groq_api_key": "x"}, box, vo)
ai.oa = {"groq": types.SimpleNamespace(chat=types.SimpleNamespace(completions=fake))}
ai.order = ["groq"]
got = []
ai.on_message = lambda role, text: got.append((role, text))
ai._answer("연료 얼마나 남았어?", spoken=True)
(ok if fake.n == 2 and fake.seen_tool_result and got and got[-1][0] == "assistant" else bad)(
    f"질문 → 도구 호출 → 대답: {got[-1] if got else None}")
(ok if vo.said and "리터" in vo.said[-1] else bad)(f"음성 질문은 소리로 대답: {vo.said[-1:]}")
vo.said.clear()
ai._answer("앞차 몇 초야?", spoken=False, speak=False)
(ok if not vo.said else bad)("글 질문은 (설정 꺼짐) 소리 없이")
(ok if len(ai.history) == 4 else bad)(f"대화 기록 {len(ai.history)}개 (후속 질문용)")
ai2 = A.Assistant({}, box, vo)
got2 = []
ai2.on_message = lambda role, text: got2.append((role, text))
ai2._answer("테스트", spoken=False, speak=False)
(ok if got2 and got2[-1][0] == "error" and "키" in got2[-1][1] else bad)(f"키 없음 안내: {got2[-1] if got2 else None}")
s = A.speakable("**연료** 12.3 L\n- 랩당 3.1\n- 남은 랩 4 (추정)")
(ok if "*" not in s and "-" not in s and "(" not in s else bad)(f"음성용 다듬기: {s}")

print("== 4. 영어 사전")
src = os.path.join(ROOT, "src")
keys = set()
for fn in os.listdir(src):
    if fn.endswith(".py"):
        text = open(os.path.join(src, fn), encoding="utf-8").read()
        for m in re.finditer(r"_[tf]\(\s*(['\"])((?:\\.|(?!\1).)*)\1", text):
            k = m.group(2).encode().decode("unicode_escape").encode("latin-1").decode("utf-8") if "\\" in m.group(2) else m.group(2)
            if re.search("[가-힣]", k) and "\\" not in m.group(2) and not k.startswith("@echo"):
                keys.add(k)
en = json.load(open(os.path.join(src, "i18n_en.json"), encoding="utf-8"))
missing = sorted(k for k in keys if k not in en)
(ok if not missing else bad)(f"영어 사전에 없는 문장 {len(missing)}개" + (f": {missing[:5]}" if missing else ""))
ph = lambda s: sorted(re.findall(r"\{[^{}]*\}", s))
wrong = [k for k in keys if k in en and ph(k) != ph(en[k])]
(ok if not wrong else bad)(f"{{0}} 자리 다른 번역 {len(wrong)}개" + (f": {wrong[:3]}" if wrong else ""))

rec.stop()
print()
if PROBLEMS:
    print(f"문제 {len(PROBLEMS)}개:")
    for p in PROBLEMS:
        print(" -", p)
    sys.exit(1)
print("전부 통과")
