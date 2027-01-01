# -*- coding: utf-8 -*-
"""AI가 직접 쓰는 '데이터 꺼내 보기' 도구들.

AI는 질문을 보고 필요한 도구를 골라 부르고, 돌려받은 숫자로 직접 계산해서 대답한다.
  get_status       지금 내 상태 (연료 · 순위 · 랩 · 남은 시간 · 깃발 · 데미지 …)
  get_standings    순위표 (클래스별)
  get_nearby       내 앞뒤 차 (같은 클래스 / 트랙 위) + 간격 변화
  get_my_laps      내 랩 기록 (랩타임 · 연료 · 피트 · 클린 여부)
  get_car          특정 차 (번호나 이름) 정보 + 랩 기록
  get_session      트랙 · 날씨 · 세션 목록 · 지난 세션 결과
  read_telemetry   iRacing 텔레메트리 변수를 이름으로 직접 읽기 (아무거나)
  list_telemetry   읽을 수 있는 변수 이름 찾기
  read_session_yaml 세션 정보(YAML)의 한 부분을 그대로 읽기
모든 결과는 JSON으로 바꿀 수 있는 dict."""

import json

FLAG_BITS = [(0x1, "checkered"), (0x2, "white"), (0x4, "green"), (0x8, "yellow"), (0x10, "red"),
             (0x20, "blue"), (0x40, "debris"), (0x100, "yellow_waving"), (0x200, "one_lap_to_green"),
             (0x4000, "caution"), (0x8000, "caution_waving"), (0x10000, "black"), (0x20000, "disqualified"),
             (0x100000, "meatball_repair")]
ENGINE_BITS = [(0x1, "water_temp"), (0x2, "fuel_pressure"), (0x4, "oil_pressure"), (0x8, "stalled"),
               (0x10, "pit_limiter"), (0x20, "rev_limiter"), (0x40, "oil_temp")]

TOOLS = [
    {"name": "get_status", "description": "The driver's own car right now: session, position, lap, time/laps left, "
     "fuel (liters) with average use per lap and laps of fuel left, last/best lap, incidents and limit, pit road, "
     "flags, damage/repair time, engine warnings, temperatures. Use first for most questions.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_standings", "description": "Standings. scope: 'my_class' (default), 'all', or a class short name "
     "like 'GT3'. Rows: position, class position, car number, driver, team, car, gap to class leader (s), "
     "interval to car ahead (s), laps, last/best lap, in pit, iRating, license.",
     "input_schema": {"type": "object", "properties": {
         "scope": {"type": "string"}, "limit": {"type": "integer", "description": "max rows (default 25)"}}}},
    {"name": "get_nearby", "description": "Cars around the driver: class car ahead/behind (gap in seconds and how "
     "the gap changed over the last ~60 s, negative = closing), and the cars physically ahead/behind on track "
     "(any class, with lap difference: +1 = a lap up, -1 = lapped). Each has last lap, best lap and last-5 average.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_my_laps", "description": "The driver's recorded laps this session (newest last): lap time, fuel "
     "used, pit lap, incidents added, clean. Plus averages of clean laps (all / last 5) for time and fuel.",
     "input_schema": {"type": "object", "properties": {"n": {"type": "integer", "description": "how many (default 15)"}}}},
    {"name": "get_car", "description": "One car by car number or part of the driver/team name: driver, team, car, "
     "class, iRating, license, position, gap, in pit, and its recorded laps with averages.",
     "input_schema": {"type": "object", "properties": {"car": {"type": "string"}}, "required": ["car"]}},
    {"name": "get_session", "description": "Track, car, session list and types, incident limit, team race or not, "
     "results of earlier sessions in this event (practice/qualifying), summaries of the driver's earlier sessions.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "read_telemetry", "description": "Read any iRacing telemetry variable by its exact SDK name, e.g. "
     "RPM, Gear, Speed (m/s), FuelLevel, LFtempCM/RFtempCM (tire temps middle), LFwearM, AirTemp, TrackTempCrew, "
     "WindVel, BrakeBias (dcBrakeBias), dcTractionControl, dcABS, PitSvFuel, SteeringWheelAngle, LatAccel, LongAccel. "
     "Arrays (CarIdx...) come back as lists indexed by car index. Use list_telemetry to find names.",
     "input_schema": {"type": "object", "properties": {"names": {"type": "array", "items": {"type": "string"}}},
                      "required": ["names"]}},
    {"name": "list_telemetry", "description": "List telemetry variable names that contain a text (case-insensitive), "
     "e.g. 'temp', 'wear', 'dc', 'pit'.",
     "input_schema": {"type": "object", "properties": {"contains": {"type": "string"}}}},
    {"name": "read_session_yaml", "description": "Read one section of the iRacing session info as-is: WeekendInfo "
     "(track, weather, options), SessionInfo (sessions and results), DriverInfo (all drivers), SplitTimeInfo, "
     "CarSetup (the driver's current setup), QualifyResultsInfo, RadioInfo.",
     "input_schema": {"type": "object", "properties": {"section": {"type": "string"}}, "required": ["section"]}},
]


def _r(v, n=3):
    if isinstance(v, float):
        return round(v, n)
    return v


def _lap(v):
    return round(v, 3) if v and v > 0 else None


def _avg(xs):
    xs = [x for x in xs if x]
    return round(sum(xs) / len(xs), 3) if xs else None


def _clock(sec):
    """초 → '3분 43초' 같은 말 (AI가 '223초'라고 말하지 않게)."""
    if sec is None or sec < 0 or sec > 360000:
        return None
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    from i18n import is_en
    if is_en():
        return (f"{h}h " if h else "") + (f"{m}m " if m or h else "") + f"{s}s"
    return (f"{h}시간 " if h else "") + (f"{m}분 " if m or h else "") + f"{s}초"


def _bits(v, table):
    return [name for bit, name in table if (v or 0) & bit]


class Toolbox:
    def __init__(self, recorder, reader):
        self.rec = recorder
        self.reader = reader

    # ------------------------------------------------------------ 공통
    def run(self, name, args):
        args = args or {}
        try:
            v = self.rec.view()
            if name in ("read_telemetry", "list_telemetry", "read_session_yaml"):
                if not v["connected"]:
                    return {"error": "iRacing is not running or not connected"}
                return getattr(self, name)(args)
            if not v["connected"] or not v["snap"]:
                return {"error": "iRacing is not running or not connected"}
            fn = getattr(self, name, None)
            if not fn or name.startswith("_"):
                return {"error": f"unknown tool {name}"}
            return fn(args, v)
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}

    def _driver(self, v, i):
        return (v["meta"].get("drivers") or {}).get(i) or {}

    def _me(self, v):
        return v["meta"].get("player_idx")

    def _car_row(self, v, i, c):
        d = self._driver(v, i)
        laps = v["car_laps"].get(i, [])
        return {"car": d.get("car_number"), "driver": d.get("name"), "team": d.get("team"),
                "car_model": d.get("car_short"), "class": d.get("class_short"), "irating": d.get("irating"),
                "license": d.get("lic"), "class_pos": c.get("class_pos"), "overall_pos": c.get("opos"),
                "laps": c.get("lapc"), "in_pit": bool(c.get("pit")), "last_s": _lap(c.get("last")),
                "best_s": _lap(c.get("best")), "avg5_s": _avg([l["time_s"] for l in laps if not l["pit"]][-5:])}

    def _my_fuel(self, v):
        clean = [l for l in v["my_laps"] if l["clean"] and l["fuel_used_l"]]
        return _avg([l["fuel_used_l"] for l in clean[-5:]]), _avg([l["fuel_used_l"] for l in clean])

    # ------------------------------------------------------------ 도구
    def get_status(self, a, v):
        s, m = v["snap"], v["meta"]
        me = self._me(v)
        avg5, avg_all = self._my_fuel(v)
        fuel = s.get("fuel")
        sess = m.get("session_names", {}).get(s.get("session_num"))
        out = {
            "session_type": s.get("session_type"), "session_name": sess, "track": m.get("track"), "car": m.get("car"),
            "driver_state": "driving on track" if s.get("driving") else
            "not in the car right now (garage, pit box menu or replay screen)",
            "position_overall": s.get("position"), "position_class": s.get("class_position"),
            "lap": s.get("lap"), "laps_completed": s.get("lap_completed"),
            "time_left_s": _r(s.get("time_remain"), 0), "time_left": _clock(s.get("time_remain")), "laps_left": s.get("laps_remain"),
            "fuel_l": _r(fuel, 2), "tank_l": _r(m.get("tank_l"), 1),
            "fuel_per_lap_avg5_l": avg5, "fuel_per_lap_avg_l": avg_all,
            "laps_of_fuel_left": round(fuel / avg5, 1) if fuel and avg5 else None,
            "last_lap_s": _lap(s.get("lap_last_time")), "best_lap_s": _lap(s.get("lap_best_time")),
            "incidents": s.get("incidents"), "team_incidents": s.get("team_incidents"),
            "incident_limit": m.get("incident_limit"),
            "on_pit_road": s.get("on_pit_road"), "flags": _bits(s.get("session_flags"), FLAG_BITS),
            "engine_warnings": _bits(s.get("engine_warnings"), ENGINE_BITS),
            "mandatory_repair_left_s": _r(s.get("repair_left_s"), 1),
            "optional_repair_left_s": _r(s.get("opt_repair_left_s"), 1),
            "fast_repairs_left": s.get("fast_repairs_left"),
            "water_temp_c": _r(s.get("water_temp_c"), 1), "oil_temp_c": _r(s.get("oil_temp_c"), 1),
            "speed_kmh": round((s.get("speed") or 0) * 3.6),
        }
        if me is not None and (s.get("cars") or {}).get(me):
            out["gap_to_class_leader_s"] = _r((s["cars"][me].get("f2")), 1)
        return out

    def get_standings(self, a, v):
        s = v["snap"]
        me = self._me(v)
        cars = s.get("cars") or {}
        my_cls = self._driver(v, me).get("class_short")
        scope = (a.get("scope") or "my_class").strip()
        rows = []
        for i, c in cars.items():
            d = self._driver(v, i)
            if d.get("hidden") or not d:
                continue
            cls = d.get("class_short")
            if scope == "my_class" and cls != my_cls:
                continue
            if scope not in ("my_class", "all") and (cls or "").lower() != scope.lower():
                continue
            row = self._car_row(v, i, c)
            row["gap_to_class_leader_s"] = _r(c.get("f2"), 1)
            row["is_me"] = i == me
            rows.append(row)
        key = "class_pos" if scope != "all" else "overall_pos"
        rows.sort(key=lambda r: (r.get(key) or 999))
        prev = None
        for r in rows:
            if prev is not None and r.get("gap_to_class_leader_s") is not None and prev.get("gap_to_class_leader_s") is not None \
                    and r.get("class") == prev.get("class"):
                r["interval_s"] = round(r["gap_to_class_leader_s"] - prev["gap_to_class_leader_s"], 1)
            prev = r
        lim = int(a.get("limit") or 25)
        mine = [r for r in rows if r["is_me"]]
        out = rows[:lim]
        if mine and mine[0] not in out:
            out.append(mine[0])
        return {"scope": scope, "my_class": my_cls, "cars": len(rows), "rows": out}

    def get_nearby(self, a, v):
        s = v["snap"]
        me = self._me(v)
        cars = s.get("cars") or {}
        if me is None or me not in cars:
            return {"error": "driver's car not found (spectating?)"}
        my = cars[me]
        my_cls = self._driver(v, me).get("class_short")
        lap_s = _lap(s.get("lap_best_time")) or self._driver(v, me).get("class_est_lap") or None
        out = {}
        # 같은 클래스 앞뒤 (선두와의 차이로)
        same = [(i, c) for i, c in cars.items() if self._driver(v, i).get("class_short") == my_cls
                and not self._driver(v, i).get("hidden") and c.get("class_pos")]
        same.sort(key=lambda ic: ic[1]["class_pos"])
        pos = [i for i, _ in same].index(me) if me in [i for i, _ in same] else None
        hist = v["gap_hist"]
        old = None
        for t, gaps in hist:
            if (s.get("session_time") or 0) - t <= 65:
                old = gaps
                break

        def trend(i, now_gap):
            if old is None or old.get(i) is None or old.get(me) is None or now_gap is None:
                return None
            then = abs(old[i] - old[me])
            return round(abs(now_gap) - then, 2)
        if pos is not None:
            for key, j in (("class_ahead", pos - 1), ("class_behind", pos + 1)):
                if 0 <= j < len(same):
                    i, c = same[j]
                    row = self._car_row(v, i, c)
                    gap = None
                    if c.get("f2") is not None and my.get("f2") is not None:
                        gap = round(abs(my["f2"] - c["f2"]), 1)
                    row["gap_s"] = gap
                    row["gap_change_60s"] = trend(i, gap)
                    out[key] = row
                else:
                    out[key] = None
        # 트랙 위 앞뒤 (아무 클래스)
        mine_total = (my.get("lap") or 0) + (my.get("pct") or 0)
        ahead, behind = None, None
        for i, c in cars.items():
            if i == me or self._driver(v, i).get("hidden") or c.get("pct") is None or c.get("pct") < 0:
                continue
            d = (c["pct"] - my["pct"]) % 1.0
            if ahead is None or d < ahead[0]:
                ahead = (d, i, c)
            db = (my["pct"] - c["pct"]) % 1.0
            if behind is None or db < behind[0]:
                behind = (db, i, c)
        for key, item, sign in (("track_ahead", ahead, 1), ("track_behind", behind, -1)):
            if not item:
                out[key] = None
                continue
            d, i, c = item
            row = self._car_row(v, i, c)
            row["gap_s"] = round(d * lap_s, 1) if lap_s else None
            row["distance_m"] = round(d * (v["meta"].get("track_length_m") or 0)) or None
            total = (c.get("lap") or 0) + c["pct"]
            row["laps_vs_me"] = int(round(total - mine_total - sign * d))
            out[key] = row
        return out

    def get_my_laps(self, a, v):
        n = int(a.get("n") or 15)
        laps = v["my_laps"]
        clean = [l for l in laps if l["clean"]]
        return {"laps": laps[-n:], "count": len(laps),
                "clean_avg_s": _avg([l["time_s"] for l in clean]), "clean_avg5_s": _avg([l["time_s"] for l in clean[-5:]]),
                "best_s": min([l["time_s"] for l in clean if l["time_s"]], default=None),
                "fuel_avg_l": _avg([l["fuel_used_l"] for l in clean]),
                "fuel_avg5_l": _avg([l["fuel_used_l"] for l in clean[-5:]])}

    def get_car(self, a, v):
        q = str(a.get("car") or "").strip().lstrip("#").lower()
        cars = v["snap"].get("cars") or {}
        hit = None
        for i, c in cars.items():
            d = self._driver(v, i)
            if str(d.get("car_number") or "").lower() == q:
                hit = (i, c)
                break
        if not hit and q:
            for i, c in cars.items():
                d = self._driver(v, i)
                if q in (d.get("name") or "").lower() or q in (d.get("team") or "").lower():
                    hit = (i, c)
                    break
        if not hit:
            return {"error": f"no car matching '{a.get('car')}'"}
        i, c = hit
        row = self._car_row(v, i, c)
        row["gap_to_class_leader_s"] = _r(c.get("f2"), 1)
        row["recorded_laps"] = v["car_laps"].get(i, [])[-15:]
        return row

    def get_session(self, a, v):
        m = v["meta"]
        return {"track": m.get("track"), "track_length_km": round((m.get("track_length_m") or 0) / 1000, 2),
                "car": m.get("car"), "sessions": m.get("session_names") or m.get("sessions"),
                "incident_limit": m.get("incident_limit"), "team_race": m.get("team_racing"),
                "category": m.get("category"), "earlier_results": m.get("session_results"),
                "my_earlier_sessions": v["previous"]}

    def read_telemetry(self, a):
        names = [str(n) for n in (a.get("names") or [])][:25]
        vals = self.reader.get_vars(names)
        out = {}
        for k, val in vals.items():
            if isinstance(val, list):
                val = [_r(x) for x in val[:64]]
            out[k] = _r(val) if not isinstance(val, list) else val
            if val is None:
                out[k] = None
        return {"values": out, "note": "None = no such variable or no value right now"}

    def list_telemetry(self, a):
        q = str(a.get("contains") or "").lower()
        names = [n for n in self.reader.var_names() if q in n.lower()]
        return {"names": names[:120], "total": len(names)}

    def read_session_yaml(self, a):
        sec = str(a.get("section") or "")
        data = self.reader.session_section(sec)
        if data is None:
            return {"error": f"no section '{sec}'"}
        text = json.dumps(data, ensure_ascii=False, default=str)
        if len(text) > 12000:
            text = text[:12000] + " …(cut)"
        return {"section": sec, "data": text}
