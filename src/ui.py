# -*- coding: utf-8 -*-
"""화면 (WebView2 · pywebview). HTML은 ui_page.py.

JS ↔ 파이썬: 화면의 JS가 window.pywebview.api.함수() 로 부르고, 0.25초마다 state()로 새 소식을 받아 감.
WebView2를 쓸 수 없는 PC면 main.py가 예전 tkinter 창(app.py)을 대신 띄움."""
from i18n import _t, _f, is_en  # noqa: E402  (언어: 한국어/English)

import json
import threading
import time
import webbrowser

from credits import APP_NAME, VERSION, SHORT

KEY_FIELDS = [("groq_api_key", "Groq", "free", "https://console.groq.com/keys"),
              ("gemini_api_key", "Gemini", "free", "https://aistudio.google.com/apikey"),
              ("openrouter_api_key", "OpenRouter", "free", "https://openrouter.ai/keys"),
              ("anthropic_api_key", "Claude", "paid", "https://console.anthropic.com/settings/keys"),
              ("openai_api_key", "ChatGPT", "paid", "https://platform.openai.com/api-keys")]
EDGE_VOICES_KO = [("ko-KR-InJoonNeural", "인준 (남성, 기본)"), ("ko-KR-HyunsuMultilingualNeural", "현수 (남성)"),
                  ("ko-KR-SunHiNeural", "선희 (여성)")]
EDGE_VOICES_EN = [("en-US-GuyNeural", "Guy (US, male)"), ("en-US-AndrewMultilingualNeural", "Andrew (US, male)"),
                  ("en-GB-RyanNeural", "Ryan (UK, male)"), ("en-US-AriaNeural", "Aria (US, female)")]


def mask(key):
    key = key or ""
    return ("•" * 8 + key[-4:]) if len(key) > 8 else ""


class Api:
    def __init__(self, cfg, rec, ai, voice, save_config, restart, wheel_getter, rebind, sim=False):
        self._cfg, self._rec, self._ai, self._voice = cfg, rec, ai, voice
        self._save, self._restart, self._wheel_getter, self._rebind = save_config, restart, wheel_getter, rebind
        self._sim = sim
        self._msgs = []
        self._lock = threading.Lock()
        self._status = ""
        self._update = None
        self._window = None
        ai.on_message = self._on_message
        ai.on_status = self._on_status

    # ------------------------------------------------------------ AI → 화면
    def _on_message(self, role, text):
        with self._lock:
            self._msgs.append({"id": len(self._msgs) + 1, "role": role, "text": text, "t": time.strftime("%H:%M")})

    def _on_status(self, text):
        self._status = text

    def set_update(self, info):
        self._update = info

    # ------------------------------------------------------------ 화면 → 파이썬
    def hello(self):
        """처음 한 번: 화면에 필요한 고정 정보."""
        hk = (self._cfg.get("hotkeys") or {}).get("ask", "F5")
        print("[화면] 화면 연결됨")
        return {"app": APP_NAME, "version": VERSION, "credit": SHORT, "lang": "en" if is_en() else "ko",
                "need_language": not self._cfg.get("language"), "hotkey": hk, "sim": self._sim}

    def state(self, after=0):
        v = self._rec.view()
        s, m = v.get("snap") or {}, v.get("meta") or {}
        if not getattr(self, "_polled", False):
            self._polled = True
            print("[화면] 상태 받아 가는 중")
        with self._lock:
            new = [x for x in self._msgs if x["id"] > after]
        mic = self._ai.mic
        return {"connected": bool(v["connected"] and s), "track": m.get("track") or "",
                "session": s.get("session_type") or "", "driving": bool(s.get("driving")),
                "ai": self._ai.ready_names(), "busy": self._ai.busy, "recording": mic.recording,
                "level": round(min(1.0, getattr(mic, "level", 0.0) * 12), 3), "status": self._status,
                "messages": new, "update": self._update}

    def ask(self, text):
        if self._ai.busy:
            return {"ok": False, "why": _t('이전 질문에 대답하는 중이에요')}
        return {"ok": bool(self._ai.ask_text(text))}

    def voice(self):
        self._ai.voice_button()
        return True

    def open_url(self, url):
        webbrowser.open(url)
        return True

    def choose_language(self, lang):
        self._save({"language": lang})
        self._cfg["language"] = lang
        if (lang == "en") != is_en():
            threading.Timer(0.3, self._restart).start()
            return {"restart": True}
        return {"restart": False}

    # ---- 설정
    def get_settings(self):
        c = self._cfg
        from audio_devices import list_devices, DEFAULT
        from voice import voice_for_lang
        voices = EDGE_VOICES_EN if is_en() else EDGE_VOICES_KO
        return {
            "language": "en" if is_en() else "ko",
            "hotkey": (c.get("hotkeys") or {}).get("ask", "F5"),
            "wheel": self._wheel_text(),
            "keys": [{"key": k, "name": n, "kind": kind, "url": url, "masked": mask(c.get(k)), "set": bool(c.get(k))}
                     for k, n, kind, url in KEY_FIELDS],
            "ai_first": c.get("ai_first") or "",
            "ai_ready": self._ai.ready_names(),
            "voice_enabled": bool(c.get("voice_enabled", True)),
            "speak_text_answers": bool(c.get("speak_text_answers", False)),
            "edge_voice": voice_for_lang(c.get("edge_voice")), "voices": voices,
            "edge_rate": c.get("edge_rate", "+10%"), "radio_effect": bool(c.get("radio_effect", False)),
            "inputs": list_devices("input"), "outputs": list_devices("output"),
            "audio_input_device": c.get("audio_input_device") or DEFAULT,
            "audio_output_device": c.get("audio_output_device") or DEFAULT,
            "custom_instructions": c.get("custom_instructions") or "",
            "always_on_top": bool(c.get("always_on_top", False)),
            "check_updates": bool(c.get("check_updates", True)),
        }

    def save_settings(self, new):
        """바뀐 값만 받아서 저장. API 키는 빈 값이면 지움, 가려진 값(•)이면 그대로."""
        new = dict(new or {})
        out = {}
        for k, v in new.items():
            if k.endswith("_api_key"):
                v = (v or "").strip()
                if v.startswith("•"):
                    continue
            if k == "hotkey":
                hk = dict(self._cfg.get("hotkeys") or {})
                hk["ask"] = (v or "").strip()
                out["hotkeys"] = hk
                continue
            out[k] = v
        lang = out.pop("language", None)
        if out:
            self._save(out)
            self._cfg.update(out)
        self._voice.muted = not self._cfg.get("voice_enabled", True)
        ready = self._ai.reload()
        if "hotkeys" in out:
            self._rebind()
        if "always_on_top" in out and self._window is not None:
            try:
                self._window.on_top = bool(out["always_on_top"])
            except Exception:
                pass
        res = {"ok": True, "ai_ready": ready}
        if lang and (lang == "en") != is_en():
            self._save({"language": lang})
            threading.Timer(0.4, self._restart).start()
            res["restart"] = True
        return res

    def preview_voice(self, settings):
        s = dict(settings or {})
        self._voice.preview(_t('라디오 체크. 연료 열두 랩 남았고, 앞차랑 일 점 이 초야.'), s)
        return True

    def capture_key(self):
        try:
            import keyboard
        except Exception:
            return {"ok": False, "why": _t('키 입력 부품이 없어요. 직접 적어 주세요 (예: F5, ctrl+space)')}
        box, done = {}, threading.Event()

        def run():
            try:
                box["k"] = keyboard.read_hotkey(suppress=False)
            except Exception:
                pass
            done.set()
        threading.Thread(target=run, daemon=True).start()
        done.wait(6)
        k = box.get("k")
        return {"ok": bool(k), "key": k or "", "why": "" if k else _t('키를 못 읽었어요')}

    def _wheel_text(self):
        from wheel import describe
        return describe((self._cfg.get("wheel_buttons") or {}).get("ask"))

    def capture_wheel(self):
        wh = self._wheel_getter()
        if wh is None:
            return {"ok": False, "why": _t('휠 버튼 기능을 켤 수 없어요')}
        box, done = {}, threading.Event()

        def got(binding):
            box["b"] = binding
            done.set()
        wh.capture(got, 7.0)
        done.wait(8)
        b = box.get("b")
        if not b:
            return {"ok": False, "why": _t('버튼이 안 눌렸어요. 다시 해 주세요')}
        wb = dict(self._cfg.get("wheel_buttons") or {})
        wb["ask"] = b
        self._cfg["wheel_buttons"] = wb
        self._save({"wheel_buttons": wb})
        return {"ok": True, "wheel": self._wheel_text()}

    def clear_wheel(self):
        wb = dict(self._cfg.get("wheel_buttons") or {})
        wb["ask"] = None
        self._cfg["wheel_buttons"] = wb
        self._save({"wheel_buttons": wb})
        return {"ok": True, "wheel": self._wheel_text()}

    def clear_chat(self):
        self._ai.history = []
        return True

    # ---- 업데이트
    def do_update(self):
        if not self._update:
            return {"ok": False}
        import updater
        try:
            updater.download_and_install(self._update)
        except Exception as e:
            return {"ok": False, "why": str(e)[:200]}
        threading.Timer(0.5, self.quit).start()
        return {"ok": True}

    def quit(self):
        try:
            if self._window is not None:
                self._window.destroy()
        except Exception:
            pass
        import os
        os._exit(0)


def run(api, cfg, data_dir):
    """창을 띄움 (메인 스레드에서). WebView2를 못 쓰면 False."""
    try:
        import webview
    except Exception as e:
        print(f"[화면] pywebview 없음: {e}")
        return False
    from ui_page import page
    import os
    geo = cfg.get("window_size") or [440, 700]
    try:
        win = webview.create_window(f"{APP_NAME}", html=page(), js_api=api, width=int(geo[0]), height=int(geo[1]),
                                    min_size=(360, 480), background_color="#1B1C1F", on_top=bool(cfg.get("always_on_top")),
                                    text_select=True)
        api._window = win

        def closing():
            try:
                api._save({"window_size": [win.width, win.height]})
            except Exception:
                pass
        win.events.closing += closing
        store = os.path.join(data_dir, "webview")
        os.makedirs(store, exist_ok=True)
        webview.start(gui="edgechromium" if os.name == "nt" else None, private_mode=False, storage_path=store)
        return True
    except Exception as e:
        print(f"[화면] WebView2 창을 못 띄움 → 기본 창으로: {e}")
        return False
