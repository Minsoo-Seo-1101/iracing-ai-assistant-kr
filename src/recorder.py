# -*- coding: utf-8 -*-
"""iRacing 데이터 읽기 + 기록.

쉽게 말하면: 뒤에서 계속 iRacing을 읽으면서
  - 지금 상태(가장 최근 읽은 값)를 들고 있고
  - 랩이 끝날 때마다 내 랩타임 · 연료 사용량, 다른 차들 랩타임을 적어 두고
  - 5초마다 모든 차의 '선두와의 시간 차이'를 적어 둔다 (간격이 줄고 있는지 보려고)
계산은 거의 안 한다. 계산은 AI가 이 기록을 보고 직접 한다."""

import threading
import time
from collections import deque


class Recorder:
    def __init__(self, reader, poll_s=0.25):
        self.reader = reader
        self.poll_s = poll_s
        self.lock = threading.Lock()
        self.connected = False
        self.snap = None            # 가장 최근 읽은 값
        self.meta = {}
        self._stop = threading.Event()
        self._reset(None)
        self.previous = []          # 지난 세션 요약 (같은 이벤트)

    # ------------------------------------------------------------ 기록 초기화 (세션이 바뀌면)
    def _reset(self, session_num):
        self.session_num = session_num
        self.my_laps = []           # [{lap, time_s, fuel_used_l, fuel_end_l, pit, incidents_added, clean}]
        self.car_laps = {}          # idx → [{lap, time_s}]
        self.gap_hist = deque(maxlen=200)     # (session_time, {idx: 선두와 차이 초}) 5초마다 · 약 16분
        self._last_lapc = None
        self._lap_fuel_start = None
        self._lap_inc_start = None
        self._lap_pit = False
        self._car_lapc = {}
        self._last_gap_t = -1e9

    def start(self):
        threading.Thread(target=self._run, daemon=True, name="recorder").start()
        return self

    def stop(self):
        self._stop.set()

    def _run(self):
        while not self._stop.is_set():
            try:
                ok = self.reader.check_connection()
                if not ok:
                    with self.lock:
                        self.connected = False
                    time.sleep(1.0)
                    continue
                snap = self.reader.snapshot()
                meta = self.reader.meta() or {}
                self.update(snap, meta)
            except Exception as e:
                print(f"[기록] 읽기 오류: {e}")
                time.sleep(1.0)
            time.sleep(self.poll_s)

    # ------------------------------------------------------------ 한 번 읽을 때마다
    def update(self, snap, meta):
        with self.lock:
            self.connected = True
            if snap.get("session_num") != self.session_num:
                if self.session_num is not None and self.my_laps:
                    self.previous.append(self._summary())
                    self.previous = self.previous[-5:]
                self._reset(snap.get("session_num"))
            self.snap, self.meta = snap, meta
            self._my_lap(snap)
            self._car_laps(snap)
            t = snap.get("session_time") or 0
            if t - self._last_gap_t >= 5.0:
                self._last_gap_t = t
                self.gap_hist.append((t, {i: c.get("f2") for i, c in (snap.get("cars") or {}).items()}))

    def _my_lap(self, s):
        lapc, fuel = s.get("lap_completed"), s.get("fuel")
        if s.get("on_pit_road"):
            self._lap_pit = True
        if lapc is None:
            return
        if self._last_lapc is None:                   # 기록 시작: 랩 중간부터라 첫 랩은 연료 · 클린 판단 안 함
            self._last_lapc, self._lap_fuel_start, self._lap_inc_start = lapc, fuel, s.get("incidents")
            self._partial = True
            return
        if lapc > self._last_lapc:
            used = None
            if fuel is not None and self._lap_fuel_start is not None:
                used = self._lap_fuel_start - fuel
                if used < 0:            # 피트에서 연료를 넣음 → 이번 랩 연료는 모름
                    used = None
            inc = s.get("incidents")
            added = (inc - self._lap_inc_start) if inc is not None and self._lap_inc_start is not None else None
            lt = s.get("lap_last_time")
            if lt is not None and lt <= 0:
                lt = None
            partial = getattr(self, "_partial", False)
            self._partial = False
            if partial:
                used = None
            self.my_laps.append({"lap": lapc, "time_s": round(lt, 3) if lt else None,
                                 "fuel_used_l": round(used, 3) if used is not None else None,
                                 "fuel_end_l": round(fuel, 2) if fuel is not None else None,
                                 "pit": self._lap_pit, "incidents_added": added,
                                 "clean": bool(lt) and not self._lap_pit and not added and not partial})
            self.my_laps = self.my_laps[-300:]
            self._last_lapc, self._lap_fuel_start, self._lap_inc_start = lapc, fuel, inc
            self._lap_pit = bool(s.get("on_pit_road"))

    def _car_laps(self, s):
        for i, c in (s.get("cars") or {}).items():
            lapc = c.get("lapc")
            if lapc is None:
                continue
            prev = self._car_lapc.get(i)
            self._car_lapc[i] = lapc
            if prev is not None and lapc > prev:
                lt = c.get("last")
                if lt and lt > 0:
                    lst = self.car_laps.setdefault(i, [])
                    lst.append({"lap": lapc, "time_s": round(lt, 3), "pit": bool(c.get("pit"))})
                    del lst[:-60]

    def _summary(self):
        times = [l["time_s"] for l in self.my_laps if l["clean"] and l["time_s"]]
        fuels = [l["fuel_used_l"] for l in self.my_laps if l["clean"] and l["fuel_used_l"]]
        return {"session_type": (self.snap or {}).get("session_type"), "laps": len(self.my_laps),
                "best_s": min(times) if times else None,
                "avg_s": round(sum(times) / len(times), 3) if times else None,
                "avg_fuel_l": round(sum(fuels) / len(fuels), 3) if fuels else None}

    # ------------------------------------------------------------ 읽기 (도구에서)
    def view(self):
        """잠금 안에서 필요한 것만 복사해서 돌려줌."""
        with self.lock:
            return {"connected": self.connected, "snap": self.snap, "meta": self.meta,
                    "my_laps": list(self.my_laps), "car_laps": {k: list(v) for k, v in self.car_laps.items()},
                    "gap_hist": list(self.gap_hist), "previous": list(self.previous)}
