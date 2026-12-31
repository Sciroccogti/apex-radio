import re

import pytest

import i18n
import voice
from alerts import Spotter, Weather, WHEEL_NAME
from laptimes import _say_lap
from questions import _f, _four
from sobriete import Budget
from strategy import Engineer, Plan
from telemetry import Snapshot
from tools.textes import extract


@pytest.fixture
def mandarin():
    previous = i18n.LANG
    i18n.set_lang("zh-CN")
    try:
        yield
    finally:
        i18n.set_lang(previous)


def test_catalog_contains_all_extracted_text(mandarin):
    import json

    data = json.loads((i18n.DIR / "zh.json").read_text(encoding="utf-8"))
    translations = {entry["fr"]: entry["texte"] for entry in data["textes"]}
    assert i18n.LANG == "zh" and i18n.available()["zh"] == "简体中文"
    assert voice.current_id() == voice.CHAO
    assert all(translations.get(entry["fr"], "").strip() for entry in extract())
    for source, translation in translations.items():
        assert set(re.findall(r"\{(\d+)(?:\?|\})", translation)) <= set(re.findall(r"\{(\d+)\}", source))


def test_lap_rank_tyres_and_pit_plan(mandarin):
    assert _say_lap(93.05) == "1分33.05秒"
    assert _say_lap(8.82) == "8.82秒"
    assert _f(3.05, 2) == "3.05"
    assert WHEEL_NAME(3) == "右后"
    assert _four([86, 88, 82, 83], "degrés", "degrees") == "左前86度，右前88度，左后82度，右后83度"
    assert _four([86, 88, 82, 83], "%", "%") == "左前86%，右前88%，左后82%，右后83%"
    eng = Engineer()
    plan = Plan(fuel_to_add=12, energy_target=0.805, tyre_compound="pluie")
    assert eng._pit_service(plan) == "12升燃油, 虚拟能量补至80%, 雨胎"
    assert i18n.L("P3 est juste devant, à moins d'une seconde. Attaque !", "fallback") != "fallback"
    assert i18n.L("Tanaka, qui était devant toi,", "fallback") == "前车Tanaka"
    assert i18n.L("Tu perds 1 place, P8. ", "fallback").strip() == "你掉了1位，现在第8位。"
    assert (
        i18n.L(
            "Si tu économises 2.5 % d'énergie par tour, on fait 1 arrêt au lieu de 2. 刹车前早点松油门。",
            "fallback",
        )
        == "每圈节省2.5%的虚拟能量，可把进站次数从2次降到1次。刹车前早点松油门。"
    )


def test_chinese_numbers_units_and_stale_calls(mandarin):
    msg = "P8，圈速 1:33.05。油量 18.6 L，能量 47.5 %，限速 60 km/h，气温 -3°C。"
    assert voice.spoken(msg) == "第8位，圈速 1分33.05秒。油量 18.6升，能量 47.5%，限速 60公里每小时，气温 零下3摄氏度。"
    v = voice.Voice(start_worker=False)
    assert v._max_age("全赛道黄旗！减速。", 0, False) == 8.0
    assert v._max_age("下次进站换雨胎。", 0, False) == 45.0
    assert voice.debit("黄旗，减速！", urgent=True) == voice.FAST
    assert voice.debit("维修区关闭，现在留在赛道上，等维修区开放后我会通知你。", urgent=True) == 1.0


def test_spotter_and_flags_keep_priority_and_clear_semantics(mandarin, monkeypatch):
    v = voice.Voice(start_worker=False)
    v.loaded, v._piper = ("zh", voice.CHAO), object()
    monkeypatch.setattr(v, "_render_piper", lambda *a, **kw: b"speech")
    monkeypatch.setattr(voice.evenements, "noter", lambda *a, **kw: None)
    v._warm()
    ready = []
    monkeypatch.setattr(v, "_play_now", lambda wav: ready.append(wav))
    monkeypatch.setattr(voice.threading, "Thread", lambda target, args, daemon: type("Immediate", (), {"start": lambda _: target(*args)})())
    v._busy = "info"
    spotter = Spotter(v)
    spotter._announce("clear", i18n.L(*voice.WARM_SPOTTER[3]))
    assert not v._cut.is_set() and not ready and not getattr(v, "spot_calls", 0)
    spotter._announce("left", i18n.L(*voice.WARM_SPOTTER[0]))
    assert v._cut.is_set() and ready == [b"speech"] and v.spot_calls == 1
    v.say(voice._warm_urgent()[0], urgent=True)
    assert len(ready) == 2


def test_chinese_weather_and_budget_preserve_urgent_and_dedupe(mandarin):
    s = Snapshot(session="course", on_track=True, elapsed=100, time_left=600)
    s.track_temp = 35.0
    weather = Weather()
    weather.forecast = [{"at": 0.5, "rain": 0.75, "sky": 8}]
    calls = []
    for _ in range(2):
        weather._announce(s, lambda _, text: calls.append(text))
    assert calls == ["天气预报，约4分钟后可能下雨，降雨概率75%。"]
    assert weather.ui(s)[0]["sky"] == "大雨"
    budget = Budget()
    assert budget.allow("前方有一辆慢车，30秒后追上。", now=0)
    assert not budget.allow("前方有一辆慢车，25秒后追上。", now=100)
    assert budget.allow("再过两圈进站，加12升燃油。", now=5)
    assert budget.allow("全赛道黄旗！减速。", urgent=True, now=6)
    assert budget.allow("全赛道黄旗！减速。", urgent=True, now=7)
