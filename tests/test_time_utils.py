"""test_time_utils.py：F02 true_solar_time / F03 resolve_birth / F04 jieqi_context。"""

from __future__ import annotations

import datetime as dt

from bazi_mcp.time_utils import input_summary, jieqi_context, resolve_birth, true_solar_time
from bazi_mcp.validate import validate_input


def _birth(**kw):
    params = validate_input(**{**dict(year=1990, month=1, day=1, hour=8, minute=30, gender="male"), **kw})
    return resolve_birth(params)


def test_true_solar_time_wuhan():
    d = dt.datetime(1990, 1, 1, 8, 30)
    res = true_solar_time(d, 114.3)
    # 经度差 = (114.3 - 120) * 4 = -22.8 分钟；均时差约 -3.6 分钟
    assert abs((114.3 - 120) * 4 - (-22.8)) < 1e-9
    assert res["offset_minutes"] == -26.4
    assert res["adjusted_datetime"] == dt.datetime(1990, 1, 1, 8, 4)
    assert res["crossed_day"] is False


def test_equation_of_time_within_range():
    # 均时差全年在 ±16 分钟以内
    for month in range(1, 13):
        d = dt.datetime(2026, month, 15, 12, 0)
        res = true_solar_time(d, 120.0)
        assert -16.5 <= res["offset_minutes"] <= 16.5


def test_true_solar_time_crossed_day():
    d = dt.datetime(1990, 1, 1, 0, 10)
    res = true_solar_time(d, 87.6)
    assert res["offset_minutes"] < -120
    assert res["crossed_day"] is True
    assert res["adjusted_datetime"].date() == dt.date(1989, 12, 31)


def test_resolve_birth_solar_baseline():
    birth = _birth()
    ec = birth.ec
    assert (ec.getYear(), ec.getMonth(), ec.getDay(), ec.getTime()) == ("己巳", "丙子", "丙寅", "壬辰")
    assert ec.getSect() == 2
    assert birth.true_solar_time_used is False
    assert birth.offset_minutes == 0.0
    assert birth.adjusted_time is None
    assert birth.input_solar == "1990-01-01 08:30"
    assert birth.crossed_day is False


def test_resolve_birth_sect_passthrough():
    b1 = _birth(zi_shi_rule=1)
    b2 = _birth(zi_shi_rule=2, hour=23, minute=30)
    assert b1.ec.getSect() == 1
    assert b2.ec.getSect() == 2


def test_late_zi_shi_rules():
    b2 = _birth(hour=23, minute=30, zi_shi_rule=2)
    assert (b2.ec.getDay(), b2.ec.getTime()) == ("丙寅", "庚子")
    b1 = _birth(hour=23, minute=30, zi_shi_rule=1)
    assert (b1.ec.getDay(), b1.ec.getTime()) == ("丁卯", "庚子")


def test_resolve_birth_lunar_leap():
    birth = _birth(year=2025, month=6, day=1, hour=12, minute=0, gender="female", calendar="lunar", lunar_leap=True)
    assert birth.input_solar == "2025-07-25 12:00"
    assert birth.lunar_date is not None and "闰六月" in birth.lunar_date
    assert birth.calendar == "lunar"


def test_resolve_birth_lunar_note():
    birth = _birth(year=2025, month=6, day=1, hour=12, minute=0, gender="female", calendar="lunar")
    assert birth.lunar_month_note is not None
    assert birth.input_solar == "2025-06-25 12:00"


def test_resolve_birth_true_solar_enabled():
    birth = _birth(longitude=87.6)
    assert birth.true_solar_time_used is True
    assert -140 < birth.offset_minutes < -120
    assert birth.adjusted_time == "1990-01-01 06:17"
    assert birth.ec.getTime() == "辛卯"  # 时柱随校正后的时间变化
    summary = input_summary(birth)
    assert summary["true_solar_time_used"] is True
    assert summary["adjusted_time"] == "1990-01-01 06:17"
    assert summary["offset_minutes"] == birth.offset_minutes


def test_jieqi_context_baseline():
    birth = _birth()
    jq = jieqi_context(birth.lunar)
    assert jq["prev_name"] == "大雪"
    assert jq["prev_time"] == "1989-12-07 11:20:57"
    assert jq["next_name"] == "小寒"
    assert jq["next_time"] == "1990-01-05 22:33:14"
    assert 24.0 < jq["days_from_prev_jie"] < 25.5
    assert 4.0 < jq["days_to_next_jie"] < 5.0
