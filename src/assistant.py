# -*- coding: utf-8 -*-
"""AI 비서: 질문(음성 또는 글) → AI가 도구로 iRacing 데이터를 직접 꺼내 보고 → 대답(글 + 음성).

  음성: 버튼/단축키 → 녹음(말이 끝나면 자동 종료) → 음성인식(Groq Whisper, 안 되면 내 PC) → 질문
  AI:   Groq · Gemini · OpenRouter (무료) / Claude · ChatGPT (유료, 선택) — 키가 있는 것을 순서대로,
        하나가 막히면 다음 AI로
  도구: tools.py (AI가 필요한 데이터를 골라서 부름)"""
from i18n import _t, _f, is_en  # noqa: E402  (언어: 한국어/English)

import json
import os
import re
import threading
import time

from tools import TOOLS

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
PROVIDERS = {
    "groq": {"label": "Groq", "base_url": "https://api.groq.com/openai/v1", "key": "groq_api_key",
             "env": "GROQ_API_KEY", "models": ["openai/gpt-oss-120b", "openai/gpt-oss-20b"], "effort": "low", "rpm": 30},
    "gemini": {"label": "Gemini", "base_url": GEMINI_URL, "key": "gemini_api_key", "env": "GEMINI_API_KEY",
               "models": ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3-flash-preview"],
               "effort": "none", "rpm": 5},
    "openrouter": {"label": "OpenRouter", "base_url": "https://openrouter.ai/api/v1", "key": "openrouter_api_key",
                   "env": "OPENROUTER_API_KEY", "models": ["openrouter/free"], "effort": None, "rpm": 20},
    "openai": {"label": "ChatGPT", "base_url": "https://api.openai.com/v1", "key": "openai_api_key",
               "env": "OPENAI_API_KEY", "models": ["gpt-6-luna", "gpt-6.1-terra"], "effort": "none", "rpm": 60},
}
DEFAULT_ORDER = ["groq", "gemini", "openrouter", "claude", "openai"]
PREMIUM = ("claude", "openai")
GROQ_STT_MODEL = "whisper-large-v3-turbo"
MAX_TOOL_ROUNDS = 5

STT_PROMPT_KO = "라디오 체크. 앞차랑 몇 초야? 연료 몇 랩 남았어? 피트 언제 들어가? 내 페이스 어때? 타이어 온도 알려줘. 인시던트 몇 개야?"
STT_PROMPT_EN = "Radio check. Gap to the car ahead? How many laps of fuel left? When do I pit? How's my pace? Tire temps? Incidents?"

SYSTEM_KO = """너는 iRacing 드라이버 옆에 있는 AI 비서(레이스 엔지니어)야. 드라이버가 음성이나 글로 물어봐.
도구로 iRacing 데이터를 직접 읽을 수 있어. 숫자가 필요한 질문은 꼭 도구로 확인하고, 기억이나 추측으로 숫자를 지어내지 마.
데이터가 없거나 iRacing이 꺼져 있으면 그렇다고 솔직히 말해.
계산(평균, 남은 랩, 간격 차이, 연료가 끝날 랩 등)은 도구 결과 숫자로 직접 해.
단위: 속도 m/s는 km/h로 바꿔 말해. 연료는 리터 소수 둘째 자리, 간격은 초 소수 첫째 자리, 랩타임은 "8분 21초 4"처럼.
말투: 한국어 반말, 결론 먼저, 물어본 것만.
음성 질문이면 귀로 듣는 대답이라 1~3문장으로 짧게, 이모지 · 별표 · 목록 · 표 · 괄호 · 영어 데이터 이름 금지.
글 질문이면 조금 길어도 되고 목록을 써도 돼."""

SYSTEM_EN = """You are an AI assistant (race engineer) next to an iRacing driver, who asks by voice or text.
You can read iRacing data directly with tools. Always check numbers with tools; never make numbers up from memory.
If there's no data or iRacing isn't running, say so honestly.
Do the math yourself from tool results (averages, laps left, gap changes, the lap the fuel runs out, ...).
Units: convert m/s to km/h. Fuel in liters with 2 decimals, gaps in seconds with 1 decimal, lap times like "8:21.4".
Style: casual English, conclusion first, only what was asked.
For voice questions the answer is heard, so 1-3 short sentences, no emoji, asterisks, lists, tables, brackets or data key names.
For text questions it can be a bit longer and use lists."""


def _err_detail(e):
    text = str(e)
    resp = getattr(e, "response", None)
    try:
        body = resp.text if resp is not None else ""
    except Exception:
        body = ""
    if body and body not in text:
        text = f"{text} | {body}"
    return text.replace("\n", " ")


def clean_transcript(text):
    t = re.sub(r"\s*[,，、]\s*", " ", text or "")
    t = re.sub(r"(?<=[가-힣a-zA-Z])\.\s+(?=\S)", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def speakable(text, max_chars=320):
    """음성으로 읽기 좋게: 별표 · 목록 기호 · 괄호 · 이모지 빼고 너무 길면 자름."""
    from voice import strip_emoji
    t = strip_emoji(text or "")
    t = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", t)
    t = re.sub(r"[*`~#|]+", "", t)
    t = re.sub(r"(?m)^\s*(?:[-•·>]+|\d+[.)])\s*", "", t)
    t = re.sub(r"([^.!?\s])\s*\n+\s*", r"\1. ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > max_chars:
        cut = t[:max_chars]
        p = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        t = cut[:p + 1] if p > 80 else cut.rstrip(" ,") + "…"
    return t


# ---------------------------------------------------------------- 녹음 · 음성인식
class MicRecorder:
    """버튼 한 번 누르면 녹음 시작, 말이 끝나면(조용해지면) 자동 종료. 다시 누르면 즉시 종료."""

    def __init__(self, cfg):
        self.cfg = cfg
        self._stop = threading.Event()
        self.recording = False

    def stop(self):
        self._stop.set()

    def record(self):
        import numpy as np
        import sounddevice as sd
        rate = 16000
        silence_s = float(self.cfg.get("mic_silence_seconds", 0.9))
        max_s = float(self.cfg.get("mic_max_seconds", 15))
        self._stop.clear()
        self.recording = True
        chunks, started, quiet_since = [], None, None
        t0 = time.time()
        block = int(rate * 0.1)
        try:
            from audio_devices import resolve
            dev = resolve(self.cfg.get("audio_input_device"), "input")
            with sd.InputStream(samplerate=rate, channels=1, dtype="float32", blocksize=block, device=dev) as st:
                while not self._stop.is_set() and time.time() - t0 < max_s:
                    data, _ = st.read(block)
                    chunks.append(data[:, 0].copy())
                    level = float(np.sqrt(np.mean(data ** 2)))
                    if level > 0.02:
                        started, quiet_since = started or time.time(), None
                    elif started:
                        quiet_since = quiet_since or time.time()
                        if time.time() - quiet_since > silence_s:
                            break
                    elif time.time() - t0 > 5:
                        break
        finally:
            self.recording = False
        if not started and not self._stop.is_set():
            return None
        return np.concatenate(chunks) if chunks else None


class SpeechToText:
    """Groq 키가 있으면 Groq Whisper(빠르고 정확), 없거나 실패하면 내 PC의 faster-whisper."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.groq = None
        self.local = None
        self._local_lock = threading.Lock()
        key = cfg.get("groq_api_key") or os.environ.get("GROQ_API_KEY", "")
        if cfg.get("stt_engine", "auto") in ("auto", "groq") and key:
            try:
                from openai import OpenAI
                self.groq = OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1", timeout=8, max_retries=0)
            except Exception as e:
                print(f"[음성인식] Groq 준비 실패: {e}")

    @staticmethod
    def _wav(audio, rate=16000):
        import io
        import wave
        import numpy as np
        pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm)
        return buf.getvalue()

    def _local_model(self):
        with self._local_lock:
            if self.local is None:
                from faster_whisper import WhisperModel
                dev = self.cfg.get("whisper_device", "cpu")
                self.local = WhisperModel(self.cfg.get("whisper_model", "small"), device=dev,
                                          compute_type="float16" if dev == "cuda" else "int8")
            return self.local

    def __call__(self, audio):
        lang = "en" if is_en() else "ko"
        prompt = STT_PROMPT_EN if is_en() else STT_PROMPT_KO
        if self.groq is not None:
            t0 = time.time()
            try:
                r = self.groq.audio.transcriptions.create(
                    model=self.cfg.get("groq_stt_model", GROQ_STT_MODEL), file=("q.wav", self._wav(audio)),
                    language=lang, prompt=prompt, temperature=0)
                print(f"[음성인식] Groq {time.time() - t0:.1f}초")
                return clean_transcript(r.text) or None
            except Exception as e:
                print(f"[음성인식] Groq 실패 → 내 PC: {_err_detail(e)[:160]}")
        try:
            segs, _ = self._local_model().transcribe(audio, language=lang, beam_size=1, vad_filter=True,
                                                     initial_prompt=prompt)
            return clean_transcript(" ".join(s.text.strip() for s in segs)) or None
        except Exception as e:
            print(f"[음성인식] 내 PC 음성인식 실패: {e}")
            return None


# ---------------------------------------------------------------- AI
class Assistant:
    def __init__(self, cfg, toolbox, voice, on_message=None, on_status=None):
        self.cfg = cfg
        self.toolbox = toolbox
        self.voice = voice
        self.on_message = on_message or (lambda role, text: None)
        self.on_status = on_status or (lambda text: None)
        self.history = []
        self.busy = False
        self.mic = MicRecorder(cfg)
        self.stt = None
        self._skip_until = {}
        self._effort_ok = {}
        self._recent = {}
        self._paid_off = {}
        self.reload()

    def reload(self):
        """키 · 순서를 설정에서 다시 읽음 (설정 저장 후 호출)."""
        cfg = self.cfg
        self.oa, self.claude = {}, None
        try:
            from openai import OpenAI
        except Exception as e:
            OpenAI = None
            print(f"[AI] openai 부품 없음: {e}")
        for name, p in PROVIDERS.items():
            key = cfg.get(p["key"]) or os.environ.get(p["env"], "")
            if key and OpenAI:
                self.oa[name] = OpenAI(api_key=key, base_url=p["base_url"], timeout=cfg.get("ai_timeout_s", 20),
                                       max_retries=0)
        key = cfg.get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY", "")
        if key:
            try:
                import anthropic
                self.claude = anthropic.Anthropic(api_key=key, timeout=25)
            except Exception as e:
                print(f"[AI] Claude 준비 실패: {e}")
        order = [n for n in DEFAULT_ORDER if n not in PREMIUM]
        first = cfg.get("ai_first")                      # "claude" / "openai" 고르면 그걸 먼저
        if first in PREMIUM:
            order.insert(0, first)
        self.order = order
        self.stt = None
        ready = [n for n in order if n in self.oa or (n == "claude" and self.claude)]
        print(f"[AI] 사용 순서: {' → '.join(ready) or '없음 (API 키 필요)'}")
        return ready

    def ready_names(self):
        return [n for n in self.order if n in self.oa or (n == "claude" and self.claude)]

    # ------------------------------------------------------------ 음성 질문
    def voice_button(self):
        """버튼 · 단축키 · 휠: 녹음 중이면 멈추고, 아니면 녹음 시작."""
        if self.mic.recording:
            self.mic.stop()
            return
        if self.busy:
            return
        threading.Thread(target=self._voice_question, daemon=True).start()

    def _beep(self, freq, ms):
        try:
            import winsound
            winsound.Beep(freq, ms)
        except Exception:
            pass

    def _voice_question(self):
        self.busy = True
        try:
            self.on_status(_t('듣는 중... (말이 끝나면 자동으로 멈춰요)'))
            self._beep(880, 100)
            audio = self.mic.record()
            self._beep(660, 70)
            if audio is None:
                self.on_status(_t('아무 말도 안 들렸어요'))
                return
            self.on_status(_t('알아듣는 중...'))
            if self.stt is None:
                self.stt = SpeechToText(self.cfg)
            text = self.stt(audio)
            if not text:
                self.on_status(_t('잘 못 알아들었어요'))
                self.voice.say(_t('잘 못 들었어. 다시 말해줘.'))
                return
            self._answer(text, spoken=True)
        except Exception as e:
            print(f"[음성 질문] 오류: {e}")
            self.on_status(_f('음성 질문 오류: {0}', e))
        finally:
            self.busy = False

    # ------------------------------------------------------------ 글 질문
    def ask_text(self, text, speak=None):
        text = (text or "").strip()
        if not text or self.busy:
            return False
        if speak is None:
            speak = bool(self.cfg.get("speak_text_answers", False))

        def run():
            self.busy = True
            try:
                self._answer(text, spoken=False, speak=speak)
            finally:
                self.busy = False
        threading.Thread(target=run, daemon=True).start()
        return True

    # ------------------------------------------------------------ 대답
    def _answer(self, question, spoken, speak=True):
        self.on_message("user", question)
        if not self.ready_names():
            msg = _t('AI 키가 없어요. 설정에서 Groq 무료 키를 넣어 주세요.')
            self.on_message("error", msg)
            if spoken:
                self.voice.say(_t('AI 키가 없어. 설정에서 키를 넣어줘.'))
            return
        self.on_status(_t('생각하는 중...'))
        tag = ("[음성 질문] " if spoken else "[글 질문] ") if not is_en() else ("[voice] " if spoken else "[text] ")
        messages = self.history[-8:] + [{"role": "user", "content": tag + question}]
        t0 = time.time()
        reply, err = self._ask_ai(messages)
        if not reply:
            msg = self._explain(err)
            self.on_message("error", msg)
            self.on_status("")
            if spoken:
                self.voice.say(msg)
            return
        reply = reply.strip()
        self.history += [{"role": "user", "content": tag + question}, {"role": "assistant", "content": reply}]
        self.history = self.history[-12:]
        self.on_message("assistant", reply)
        self.on_status(_f('대답 {0:.1f}초', time.time() - t0))
        if spoken or speak:
            self.voice.say(speakable(reply))

    def _system(self):
        base = SYSTEM_EN if is_en() else SYSTEM_KO
        extra = (self.cfg.get("custom_instructions") or "").strip()
        if extra:
            base += ("\nDriver's own instructions: " if is_en() else "\n드라이버가 적어 둔 부탁: ") + extra
        return base

    def _ask_ai(self, messages):
        last = None
        for name in self.order:
            if name == "claude":
                if not self.claude:
                    continue
            elif name not in self.oa:
                continue
            if self._paid_off.get(name, 0) > time.time():
                continue
            lim = PROVIDERS.get(name, {}).get("rpm", 50)
            now = time.time()
            hist = [t for t in self._recent.get(name, []) if now - t < 60]
            if len(hist) >= lim:
                continue
            self._recent[name] = hist + [now]
            try:
                r = self._call_claude(messages) if name == "claude" else self._call_openai(name, messages)
                if r:
                    return r, None
            except Exception as e:
                last = e
                low = _err_detail(e).lower()
                if name in PREMIUM and any(k in low for k in ("credit balance", "insufficient_quota", "billing")):
                    self._paid_off[name] = time.time() + 1800
                print(f"[AI] {name} 실패 → 다음 AI: {_err_detail(e)[:200]}")
        return None, last

    def _explain(self, e):
        if e is None:
            return _t('AI가 대답하지 못했어요. 다시 물어봐 주세요.')
        low = _err_detail(e).lower()
        if "401" in low or "invalid api key" in low or "api key not valid" in low or "authentication" in low:
            return _t('API 키가 틀렸어요. 설정에서 키를 확인해 주세요.')
        if "429" in low or "quota" in low or "rate" in low:
            return _t('AI 무료 한도가 잠깐 찼어요. 몇 초 뒤에 다시 물어봐 주세요.')
        if "connect" in low or "timeout" in low or "timed out" in low:
            return _t('인터넷 연결이 안 돼서 AI를 못 불렀어요.')
        return _f('AI 오류: {0}', _err_detail(e)[:160])

    def _run_tool(self, name, args):
        t0 = time.time()
        out = self.toolbox.run(name, args)
        print(f"[도구] {name} {json.dumps(args, ensure_ascii=False)[:80]} ({(time.time() - t0) * 1000:.0f}ms)")
        return json.dumps(out, ensure_ascii=False, default=str)

    def _call_claude(self, messages):
        msgs = list(messages)
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self.claude.messages.create(model=self.cfg.get("claude_model", "claude-haiku-5-5"), max_tokens=700,
                                               system=self._system(), tools=TOOLS, messages=msgs)
            uses = [b for b in resp.content if b.type == "tool_use"]
            if not uses:
                return " ".join(b.text for b in resp.content if b.type == "text").strip()
            msgs.append({"role": "assistant", "content": resp.content})
            msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": u.id,
                                                      "content": self._run_tool(u.name, u.input)} for u in uses]})
        return None

    def _call_openai(self, name, messages):
        tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                   "parameters": t["input_schema"]}} for t in TOOLS]
        models = self.cfg.get(f"{name}_models") or PROVIDERS[name]["models"]
        now = time.time()
        ready = [m for m in models if self._skip_until.get((name, m), 0) <= now]
        if not ready:
            raise RuntimeError(f"{name}: all models resting (limits)")
        last = None
        for model in ready:
            try:
                return self._openai_loop(name, model, messages, tools)
            except Exception as e:
                last = e
                low = _err_detail(e).lower()
                if "api key" in low or "401" in low:
                    raise
                wait = 24 * 3600 if ("404" in low or "not found" in low or "does not exist" in low) else 60
                m = re.search(r"try again in ([0-9.]+)\s*(ms|s)", low)
                if m:
                    wait = min(120, max(3, float(m.group(1)) / (1000 if m.group(2) == "ms" else 1) + 1))
                self._skip_until[(name, model)] = time.time() + wait
                print(f"[AI] {name} {model} 건너뜀 {wait:.0f}초: {_err_detail(e)[:140]}")
        raise last

    def _openai_loop(self, name, model, messages, tools):
        client = self.oa[name]
        msgs = [{"role": "system", "content": self._system()}] + list(messages)
        effort = PROVIDERS[name]["effort"]
        efforts = [self._effort_ok[(name, model)]] if (name, model) in self._effort_ok else \
            (list(dict.fromkeys([effort, "low", None])) if effort else [None])
        for _ in range(MAX_TOOL_ROUNDS):
            resp, err = None, None
            for eff in efforts:
                try:
                    extra = {"reasoning_effort": eff} if eff else {}
                    resp = client.chat.completions.create(model=model, messages=msgs, tools=tools, max_tokens=900, **extra)
                    self._effort_ok[(name, model)] = eff
                    efforts = [eff]
                    break
                except Exception as e:
                    err = e
                    if "400" in _err_detail(e) and eff is not None:
                        continue
                    raise
            if resp is None:
                raise err
            m = resp.choices[0].message
            calls = m.tool_calls or []
            if not calls:
                return (m.content or "").strip()
            msgs.append({"role": "assistant", "content": m.content or "",
                         "tool_calls": [{"id": c.id, "type": "function",
                                         "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                        for c in calls]})
            for c in calls:
                try:
                    args = json.loads(c.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                msgs.append({"role": "tool", "tool_call_id": c.id, "content": self._run_tool(c.function.name, args)})
        return None
