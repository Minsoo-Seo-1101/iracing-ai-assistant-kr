# -*- coding: utf-8 -*-
"""대화창 (프로그램의 화면 전부).

  위: iRacing 연결 상태 · AI 상태 · 설정 버튼
  가운데: 대화 기록
  아래: 글 입력칸 + 보내기 + 마이크 버튼 (음성 질문)
단축키 · 휠 버튼으로도 음성 질문을 시작할 수 있다 (창이 뒤에 있어도)."""
from i18n import _t, _f, is_en  # noqa: E402  (언어: 한국어/English)

import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import ttk

from credits import APP_NAME, SHORT, VERSION

BG, PANEL, FG, DIM, ACCENT, USER_FG, ERR = "#141414", "#1E1E1E", "#EDEDED", "#8C8C8C", "#FF7500", "#9CD0FF", "#FF5C5C"
FONT = "Malgun Gothic"
KEY_LINKS = {"groq_api_key": "https://console.groq.com/keys", "gemini_api_key": "https://aistudio.google.com/apikey",
             "openrouter_api_key": "https://openrouter.ai/keys", "anthropic_api_key": "https://console.anthropic.com/",
             "openai_api_key": "https://platform.openai.com/api-keys"}
EDGE_VOICES_KO = ["ko-KR-InJoonNeural", "ko-KR-HyunsuMultilingualNeural", "ko-KR-SunHiNeural"]
EDGE_VOICES_EN = ["en-US-GuyNeural", "en-US-AndrewMultilingualNeural", "en-GB-RyanNeural", "en-US-AriaNeural"]


def F(size=10, weight="normal"):
    return (FONT, size, weight)


def mask(key):
    key = key or ""
    return ("•" * 8 + key[-4:]) if len(key) > 8 else ""


class App:
    def __init__(self, cfg, recorder, assistant, voice, save_config, restart, wheel_getter=None, sim=False):
        self.cfg, self.rec, self.ai, self.voice = cfg, recorder, assistant, voice
        self.save_config, self.restart = save_config, restart
        self.wheel_getter = wheel_getter
        self.sim = sim
        self.q = queue.Queue()
        self.root = tk.Tk()
        r = self.root
        r.title(f"{APP_NAME} v{VERSION}" + (" (SIM)" if sim else ""))
        r.configure(bg=BG)
        r.geometry(cfg.get("window_geometry") or "460x640")
        r.minsize(360, 420)
        r.attributes("-topmost", bool(cfg.get("always_on_top", False)))
        r.protocol("WM_DELETE_WINDOW", self.quit)
        self._build()
        assistant.on_message = lambda role, text: self.q.put(("msg", role, text))
        assistant.on_status = lambda text: self.q.put(("status", text))
        import os as _os
        if _os.environ.get("AIA_OPEN_SETTINGS"):
            r.after(1500, self.open_settings)
        r.after(100, self._pump)
        r.after(500, self._tick)

    # ------------------------------------------------------------ 화면
    def _build(self):
        r = self.root
        top = tk.Frame(r, bg=PANEL)
        top.pack(fill="x")
        self.conn = tk.Label(top, text="", bg=PANEL, fg=DIM, font=F(9), anchor="w")
        self.conn.pack(side="left", padx=10, pady=6)
        tk.Button(top, text="⚙ " + _t('설정'), command=self.open_settings, bg="#2A2A2A", fg=FG, relief="flat",
                  font=F(9), padx=8, activebackground="#3A3A3A", activeforeground=FG).pack(side="right", padx=6, pady=4)
        credit = tk.Label(r, text=SHORT, bg=BG, fg="#555555", font=F(7))
        credit.pack(side="bottom", anchor="e", padx=8)
        bottom = tk.Frame(r, bg=PANEL)
        bottom.pack(side="bottom", fill="x")
        self.status = tk.Label(r, text="", bg=BG, fg=DIM, font=F(8), anchor="w")
        self.status.pack(side="bottom", fill="x", padx=12)
        body = tk.Frame(r, bg=BG)
        body.pack(fill="both", expand=True)
        self.chat = tk.Text(body, bg=BG, fg=FG, relief="flat", wrap="word", font=F(10), padx=12, pady=10,
                            state="disabled", cursor="arrow", spacing3=6)
        sb = ttk.Scrollbar(body, command=self.chat.yview)
        self.chat.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.chat.pack(side="left", fill="both", expand=True)
        self.chat.tag_configure("user", foreground=USER_FG, font=F(10, "bold"))
        self.chat.tag_configure("assistant", foreground=FG)
        self.chat.tag_configure("error", foreground=ERR)
        self.chat.tag_configure("who", foreground=DIM, font=F(8))
        self.mic = tk.Button(bottom, text="🎤", command=self.ai.voice_button, bg="#2A2A2A", fg=FG, relief="flat",
                             font=F(12), width=3, activebackground="#3A3A3A")
        self.mic.pack(side="left", padx=(8, 4), pady=8)
        self.entry = tk.Entry(bottom, bg="#262626", fg=FG, insertbackground=FG, relief="flat", font=F(11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=6, pady=8)
        self.entry.bind("<Return>", lambda e: self.send())
        tk.Button(bottom, text=_t('보내기'), command=self.send, bg=ACCENT, fg="black", relief="flat",
                  font=F(10, "bold"), padx=12, activebackground="#FF9A40").pack(side="left", padx=8, pady=8)
        hk = (self.cfg.get("hotkeys") or {}).get("ask", "F5")
        self._add("assistant", _f('무엇이든 물어보세요. 글로 쓰거나, 🎤 버튼 · {0} · 휠 버튼을 누르고 말하면 돼요.', hk)
                  + "\n" + _t('예: 연료 몇 랩 남았어? / 앞차랑 간격 줄고 있어? / 타이어 온도 어때? / 이번 세션 내 평균 랩타임은?'),
                  who=_t('비서'))
        self.entry.focus_set()

    def _add(self, role, text, who=None):
        c = self.chat
        c.configure(state="normal")
        if who is None:
            who = {"user": _t('나'), "assistant": _t('비서'), "error": _t('알림')}.get(role, role)
        c.insert("end", f"{who}  {time.strftime('%H:%M')}\n", "who")
        c.insert("end", text.strip() + "\n\n", role)
        c.configure(state="disabled")
        c.see("end")

    def send(self):
        text = self.entry.get().strip()
        if not text:
            return
        if self.ai.busy:
            self.status.configure(text=_t('이전 질문에 대답하는 중이에요. 잠깐만요.'))
            return
        self.entry.delete(0, "end")
        self.ai.ask_text(text)

    def _pump(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "msg":
                    self._add(item[1], item[2])
                elif item[0] == "status":
                    self.status.configure(text=item[1])
                elif item[0] == "call":
                    item[1]()
        except queue.Empty:
            pass
        self.mic.configure(bg="#B83232" if self.ai.mic.recording else "#2A2A2A")
        self.root.after(100, self._pump)

    def _tick(self):
        v = self.rec.view()
        ai = self.ai.ready_names()
        if v["connected"] and v["snap"]:
            s, m = v["snap"], v["meta"]
            sess = s.get("session_type") or ""
            txt = "● iRacing · " + " · ".join(x for x in (m.get("track"), sess) if x)
            color = "#5BD16A"
        else:
            txt, color = "○ " + _t('iRacing 기다리는 중'), DIM
        txt += "   |   AI: " + (", ".join(ai) if ai else _t('키 없음'))
        self.conn.configure(text=txt, fg=color)
        self.root.after(1000, self._tick)

    def run(self):
        self.root.mainloop()

    def quit(self):
        try:
            self.save_config({"window_geometry": self.root.geometry()})
        except Exception:
            pass
        self.root.destroy()

    # ------------------------------------------------------------ 처음 실행
    def first_run(self):
        """언어를 아직 안 골랐으면 고르기 → 키가 없으면 설정 안내."""
        if not self.cfg.get("language"):
            self.choose_language()
            return
        if not self.ai.ready_names():
            self._add("error", _t('AI 키가 아직 없어요. ⚙ 설정 → AI 키에서 Groq 무료 키를 넣어 주세요 (카드 없이 가입).'))

    def choose_language(self):
        w = tk.Toplevel(self.root)
        w.title("Language · 언어")
        w.configure(bg=BG)
        w.attributes("-topmost", True)
        w.grab_set()
        tk.Label(w, text="Choose your language · 언어를 고르세요", bg=BG, fg=ACCENT, font=F(13, "bold")).pack(padx=24, pady=(18, 6))
        tk.Label(w, text="나중에 설정에서 바꿀 수 있어요 · You can change it later in Settings", bg=BG, fg=DIM,
                 font=F(9)).pack(padx=24)
        b = tk.Frame(w, bg=BG)
        b.pack(pady=18)

        def pick(lang):
            self.save_config({"language": lang})
            self.cfg["language"] = lang
            w.destroy()
            if (lang == "en") != is_en():
                self.restart()
            else:
                self.first_run()
        for lang, label in (("ko", "한국어"), ("en", "English")):
            tk.Button(b, text=label, command=lambda l=lang: pick(l), bg=ACCENT, fg="black", relief="flat",
                      font=F(12, "bold"), padx=22, pady=6).pack(side="left", padx=10)

    # ------------------------------------------------------------ 설정
    def open_settings(self):
        if getattr(self, "_settings", None) and self._settings.winfo_exists():
            self._settings.lift()
            return
        Settings(self)


class Settings:
    def __init__(self, app):
        self.app = app
        cfg = app.cfg
        w = self.win = app._settings = tk.Toplevel(app.root)
        w.title(_t('설정'))
        w.configure(bg=BG)
        w.geometry("520x560")
        w.attributes("-topmost", True)
        style = ttk.Style(w)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background="#2A2A2A", foreground=FG, padding=(10, 4))
        style.map("TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", "black")])
        nb = ttk.Notebook(w)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.vals = {}
        self._general(self._tab(nb, _t('일반')))
        self._keys(self._tab(nb, _t('AI 키')))
        self._sound(self._tab(nb, _t('소리 · 마이크')))
        self._custom(self._tab(nb, _t('부탁')))
        b = tk.Frame(w, bg=BG)
        b.pack(fill="x", padx=10, pady=(0, 10))
        self.msg = tk.Label(b, text="", bg=BG, fg=DIM, font=F(9))
        self.msg.pack(side="left")
        tk.Button(b, text=_t('저장'), command=self.save, bg=ACCENT, fg="black", relief="flat", font=F(10, "bold"),
                  padx=16).pack(side="right")
        tk.Button(b, text=_t('닫기'), command=w.destroy, bg="#2A2A2A", fg=FG, relief="flat", font=F(10),
                  padx=12).pack(side="right", padx=6)

    def _tab(self, nb, title):
        f = tk.Frame(nb, bg=BG)
        nb.add(f, text=title)
        return f

    def _row(self, parent, label, widget_fn, hint=None):
        f = tk.Frame(parent, bg=BG)
        f.pack(fill="x", padx=12, pady=(8, 0))
        tk.Label(f, text=label, bg=BG, fg=FG, font=F(10), anchor="w").pack(fill="x")
        widget_fn(f)
        if hint:
            tk.Label(f, text=hint, bg=BG, fg=DIM, font=F(8), anchor="w", justify="left", wraplength=470).pack(fill="x")
        return f

    def _entry(self, f, key, value, show=None):
        e = tk.Entry(f, bg="#262626", fg=FG, insertbackground=FG, relief="flat", font=F(10), show=show or "")
        e.insert(0, value or "")
        e.pack(fill="x", ipady=3)
        self.vals[key] = e
        return e

    def _combo(self, f, key, values, current):
        c = ttk.Combobox(f, values=values, state="readonly")
        c.set(current)
        c.pack(fill="x")
        self.vals[key] = c
        return c

    def _check(self, f, key, value, text):
        v = tk.BooleanVar(value=bool(value))
        tk.Checkbutton(f, text=text, variable=v, bg=BG, fg=FG, selectcolor="#262626", activebackground=BG,
                       activeforeground=FG, font=F(9), highlightthickness=0, bd=0).pack(anchor="w")
        self.vals[key] = v
        return v

    # ---- 탭: 일반
    def _general(self, t):
        cfg = self.app.cfg
        self._row(t, "언어 · Language", lambda f: self._combo(f, "language", ["한국어", "English"],
                                                             "English" if is_en() else "한국어"),
                  "바꾸면 프로그램이 다시 켜져요 · The program restarts")
        hk = (cfg.get("hotkeys") or {}).get("ask", "F5")

        def hk_widget(f):
            row = tk.Frame(f, bg=BG)
            row.pack(fill="x")
            e = tk.Entry(row, bg="#262626", fg=FG, insertbackground=FG, relief="flat", font=F(10))
            e.insert(0, hk)
            e.pack(side="left", fill="x", expand=True, ipady=3)
            self.vals["hotkey"] = e
            tk.Button(row, text=_t('키 누르기'), command=lambda: self._capture_key(e), bg="#2A2A2A", fg=FG,
                      relief="flat", font=F(9), padx=8).pack(side="left", padx=4)
        self._row(t, _t('음성 질문 단축키'), hk_widget,
                  _t('누르면 녹음이 시작되고, 말이 끝나면 자동으로 멈춰요. 다시 누르면 바로 멈춰요. F5는 iRacing 정보 창 키와 겹칠 수 있어요.'))

        def wheel_widget(f):
            row = tk.Frame(f, bg=BG)
            row.pack(fill="x")
            self.wheel_label = tk.Label(row, text=self._wheel_text(), bg=BG, fg=FG, font=F(9), anchor="w")
            self.wheel_label.pack(side="left", fill="x", expand=True)
            tk.Button(row, text=_t('휠 버튼 지정'), command=self._capture_wheel, bg="#2A2A2A", fg=FG, relief="flat",
                      font=F(9), padx=8).pack(side="left", padx=4)
            tk.Button(row, text=_t('지우기'), command=self._clear_wheel, bg="#2A2A2A", fg=FG, relief="flat",
                      font=F(9), padx=8).pack(side="left")
        self._row(t, _t('음성 질문 휠 버튼'), wheel_widget, _t('iRacing에서 안 쓰는 버튼을 고르세요.'))
        self._row(t, _t('창'), lambda f: (self._check(f, "always_on_top", cfg.get("always_on_top"), _t('항상 위에 보이기')),
                                           self._check(f, "speak_text_answers", cfg.get("speak_text_answers"),
                                                       _t('글로 물어봐도 음성으로 대답하기')),
                                           self._check(f, "check_updates", cfg.get("check_updates", True),
                                                       _t('켤 때 업데이트 확인'))))

    def _wheel_text(self):
        from wheel import describe
        return describe((self.app.cfg.get("wheel_buttons") or {}).get("ask"))

    def _capture_key(self, entry):
        try:
            import keyboard
        except Exception:
            self.msg.configure(text=_t('키 입력 부품이 없어요. 직접 적어 주세요 (예: F5, ctrl+space)'), fg=ERR)
            return
        self.msg.configure(text=_t('원하는 키를 누르세요... (6초)'), fg=ACCENT)

        def run():
            try:
                k = keyboard.read_hotkey(suppress=False)
            except Exception:
                k = None
            self.app.q.put(("call", lambda: (entry.delete(0, "end"), entry.insert(0, k),
                                             self.msg.configure(text=_f('{0} 키로 정했어요 (저장을 눌러 주세요)', k), fg=DIM))
                            if k else self.msg.configure(text=_t('키를 못 읽었어요'), fg=ERR)))
        threading.Thread(target=run, daemon=True).start()

    def _capture_wheel(self):
        wh = self.app.wheel_getter() if self.app.wheel_getter else None
        if wh is None:
            self.msg.configure(text=_t('휠 버튼 기능을 켤 수 없어요'), fg=ERR)
            return
        self.msg.configure(text=_t('휠에서 쓸 버튼을 누르세요... (7초)'), fg=ACCENT)

        def got(binding):
            def ui():
                if not binding:
                    self.msg.configure(text=_t('버튼이 안 눌렸어요. 다시 해 주세요'), fg=ERR)
                    return
                wb = dict(self.app.cfg.get("wheel_buttons") or {})
                wb["ask"] = binding
                self.app.cfg["wheel_buttons"] = wb
                self.app.save_config({"wheel_buttons": wb})
                self.wheel_label.configure(text=self._wheel_text())
                self.msg.configure(text=_t('휠 버튼을 저장했어요'), fg=DIM)
            self.app.q.put(("call", ui))
        wh.capture(got, 7.0)

    def _clear_wheel(self):
        wb = dict(self.app.cfg.get("wheel_buttons") or {})
        wb["ask"] = None
        self.app.cfg["wheel_buttons"] = wb
        self.app.save_config({"wheel_buttons": wb})
        self.wheel_label.configure(text=self._wheel_text())

    # ---- 탭: AI 키
    def _keys(self, t):
        cfg = self.app.cfg
        tk.Label(t, text=_t('무료 키 하나면 충분해요 (Groq 추천: 카드 없이 가입, 가장 빠름). 키는 비밀번호와 같아요. 다른 사람에게 보여주지 마세요.'),
                 bg=BG, fg=DIM, font=F(8), wraplength=470, justify="left").pack(fill="x", padx=12, pady=(8, 0))
        for key, label in (("groq_api_key", "Groq (" + _t('무료 · 추천') + ")"),
                           ("gemini_api_key", "Gemini (" + _t('무료') + ")"),
                           ("openrouter_api_key", "OpenRouter (" + _t('무료') + ")"),
                           ("anthropic_api_key", "Claude (" + _t('유료 · 선택') + ")"),
                           ("openai_api_key", "ChatGPT (" + _t('유료 · 선택') + ")")):
            def widget(f, key=key):
                row = tk.Frame(f, bg=BG)
                row.pack(fill="x")
                e = tk.Entry(row, bg="#262626", fg=FG, insertbackground=FG, relief="flat", font=F(10))
                e.pack(side="left", fill="x", expand=True, ipady=3)
                cur = cfg.get(key) or ""
                if cur:
                    e.insert(0, mask(cur))
                self.vals[key] = e
                tk.Button(row, text=_t('키 받기'), command=lambda: webbrowser.open(KEY_LINKS[key]), bg="#2A2A2A",
                          fg=FG, relief="flat", font=F(8), padx=6).pack(side="left", padx=4)
            self._row(t, label, widget)
        first = {"": _t('무료 AI 먼저 (기본)'), "claude": _t('Claude 먼저'), "openai": _t('ChatGPT 먼저')}
        self._first_map = first
        self._row(t, _t('먼저 쓸 AI'), lambda f: self._combo(f, "ai_first", list(first.values()),
                                                           first.get(cfg.get("ai_first") or "", first[""])),
                  _t('유료 AI를 먼저 고르면 그게 먼저 대답하고, 안 되면 무료 AI가 대답해요.'))

    # ---- 탭: 소리
    def _sound(self, t):
        cfg = self.app.cfg
        from audio_devices import list_devices, DEFAULT
        self._row(t, _t('마이크'), lambda f: self._combo(f, "audio_input_device", list_devices("input"),
                                                       cfg.get("audio_input_device") or DEFAULT))
        self._row(t, _t('스피커 (대답 소리)'), lambda f: self._combo(f, "audio_output_device", list_devices("output"),
                                                                 cfg.get("audio_output_device") or DEFAULT))
        from voice import voice_for_lang
        voices = EDGE_VOICES_EN if is_en() else EDGE_VOICES_KO
        self._row(t, _t('목소리'), lambda f: self._combo(f, "edge_voice", voices, voice_for_lang(cfg.get("edge_voice"))))
        self._row(t, _t('말하기 속도'), lambda f: self._combo(f, "edge_rate", ["-10%", "+0%", "+10%", "+20%", "+30%"],
                                                          cfg.get("edge_rate", "+10%")))
        self._row(t, _t('무전 효과'), lambda f: self._check(f, "radio_effect", cfg.get("radio_effect"), _t('무전기처럼 지직거리는 소리')))
        self._row(t, _t('음성 대답'), lambda f: self._check(f, "voice_enabled", cfg.get("voice_enabled", True),
                                                          _t('대답을 소리로 읽어 주기')))
        tk.Button(t, text="▶ " + _t('미리 듣기'), command=self._preview, bg="#2A2A2A", fg=FG, relief="flat",
                  font=F(9), padx=10).pack(anchor="w", padx=12, pady=10)

    def _preview(self):
        s = {k: self.vals[k].get() for k in ("edge_voice", "edge_rate", "audio_output_device") if k in self.vals}
        s["radio_effect"] = bool(self.vals["radio_effect"].get())
        self.app.voice.preview(_t('라디오 체크. 연료 열두 랩 남았고, 앞차랑 일 점 이 초야.'), s)

    # ---- 탭: 부탁
    def _custom(self, t):
        tk.Label(t, text=_t('AI에게 항상 지켜 달라고 할 부탁을 적어 주세요. 예: 대답은 한 문장으로 / 랩타임은 초만 말해줘 / 연료는 갤런으로'),
                 bg=BG, fg=DIM, font=F(9), wraplength=470, justify="left").pack(fill="x", padx=12, pady=(10, 4))
        tx = tk.Text(t, bg="#262626", fg=FG, insertbackground=FG, relief="flat", font=F(10), height=10, wrap="word")
        tx.insert("1.0", self.app.cfg.get("custom_instructions") or "")
        tx.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.custom = tx

    # ---- 저장
    def save(self):
        cfg = self.app.cfg
        new = {}
        for key in ("groq_api_key", "gemini_api_key", "openrouter_api_key", "anthropic_api_key", "openai_api_key"):
            val = self.vals[key].get().strip()
            if val.startswith("•"):
                continue                      # 안 바꿈 (가려진 값)
            new[key] = val
        inv = {v: k for k, v in self._first_map.items()}
        new["ai_first"] = inv.get(self.vals["ai_first"].get(), "")
        hk = dict(cfg.get("hotkeys") or {})
        hk["ask"] = self.vals["hotkey"].get().strip()
        new["hotkeys"] = hk
        for key in ("always_on_top", "speak_text_answers", "check_updates", "radio_effect", "voice_enabled"):
            new[key] = bool(self.vals[key].get())
        for key in ("audio_input_device", "audio_output_device", "edge_voice", "edge_rate"):
            new[key] = self.vals[key].get()
        new["custom_instructions"] = self.custom.get("1.0", "end").strip()
        lang = "en" if self.vals["language"].get() == "English" else "ko"
        new["language"] = lang
        self.app.save_config(new)
        cfg.update(new)
        self.app.root.attributes("-topmost", bool(cfg.get("always_on_top")))
        self.app.voice.muted = not cfg.get("voice_enabled", True)
        ready = self.app.ai.reload()
        self.app.rebind_hotkeys()
        self.msg.configure(text=_f('저장했어요 · AI: {0}', ", ".join(ready) or _t('키 없음')), fg="#5BD16A")
        if (lang == "en") != is_en():
            self.app.restart()
