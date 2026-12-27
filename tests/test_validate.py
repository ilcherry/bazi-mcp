"""test_validate.py：F01 validate_input 与区间校验。"""

from __future__ import annotations

import pytest

from bazi_mcp.validate import (
    parse_date,
    validate_input,
    validate_liunian_range,
    validate_liuri_range,
    validate_range_param,
    validate_year_value,
)

VALID = dict(year=1990, month=1, day=1, hour=8, minute=30, gender="male")


def test_valid_input_defaults():
    p = validate_input(**VALID)
    assert p.year == 1990 and p.month == 1 and p.day == 1
    assert p.hour == 8 and p.minute == 30
    assert p.gender == "male"
    assert p.calendar == "solar"
    assert p.lunar_leap is False
    assert p.longitude is None
    assert p.zi_shi_rule == 2


def test_gender_invalid():
    with pytest.raises(ValueError, match="gender 必须是 male 或 female"):
        validate_input(**{**VALID, "gender": "M"})


def test_calendar_invalid():
    with pytest.raises(ValueError, match="calendar"):
        validate_input(**{**VALID, "calendar": "solar2"})


def test_year_bounds():
    assert validate_input(**{**VALID, "year": 1900}).year == 1900
    assert validate_input(**{**VALID, "year": 2100}).year == 2100
    with pytest.raises(ValueError, match="year 超出支持范围 1900–2100"):
        validate_input(**{**VALID, "year": 1899})
    with pytest.raises(ValueError, match="year 超出支持范围 1900–2100"):
        validate_input(**{**VALID, "year": 2101})


@pytest.mark.parametrize(
    ("field", "value", "match"),
    [
        ("month", 0, "month 需在 1 到 12 之间"),
        ("month", 13, "month 需在 1 到 12 之间"),
        ("hour", -1, "hour 需在 0 到 23 之间"),
        ("hour", 24, "hour 需在 0 到 23 之间"),
        ("minute", 60, "minute 需在 0 到 59 之间"),
    ],
)
def test_time_field_bounds(field, value, match):
    with pytest.raises(ValueError, match=match):
        validate_input(**{**VALID, field: value})


def test_solar_invalid_date():
    with pytest.raises(ValueError, match="非法公历日期：1990-02-30"):
        validate_input(**{**VALID, "month": 2, "day": 30})
    with pytest.raises(ValueError, match="非法公历日期：1990-04-31"):
        validate_input(**{**VALID, "month": 4, "day": 31})


def test_solar_leap_day_ok():
    assert validate_input(**{**VALID, "year": 2000, "month": 2, "day": 29}).day == 29


def test_solar_rejects_lunar_leap():
    with pytest.raises(ValueError, match="lunar_leap"):
        validate_input(**{**VALID, "lunar_leap": True})


def test_lunar_leap_month_not_exist():
    with pytest.raises(ValueError, match="农历 2025 年没有闰 5 月"):
        validate_input(**{**VALID, "year": 2025, "month": 5, "calendar": "lunar", "lunar_leap": True})


def test_lunar_leap_month_valid_and_day_count():
    p = validate_input(**{**VALID, "year": 2025, "month": 6, "day": 1, "calendar": "lunar", "lunar_leap": True})
    assert p.lunar_leap is True and p.lunar_month_note is None
    # 2025 年闰六月共 29 天
    with pytest.raises(ValueError, match="农历 2025 年闰六月只有 29 天"):
        validate_input(**{**VALID, "year": 2025, "month": 6, "day": 30, "calendar": "lunar", "lunar_leap": True})


def test_lunar_normal_month_day_count():
    from lunar_python import LunarMonth

    count = LunarMonth.fromYm(2025, 1).getDayCount()
    assert validate_input(**{**VALID, "year": 2025, "month": 1, "day": count, "calendar": "lunar"}).day == count
    with pytest.raises(ValueError, match=f"农历 2025 年正月只有 {count} 天"):
        validate_input(**{**VALID, "year": 2025, "month": 1, "day": count + 1, "calendar": "lunar"})


def test_lunar_non_leap_when_leap_exists_sets_note():
    p = validate_input(**{**VALID, "year": 2025, "month": 6, "day": 1, "calendar": "lunar", "lunar_leap": False})
    assert p.lunar_month_note is not None
    assert "闰 6 月" in p.lunar_month_note


def test_longitude_bounds():
    assert validate_input(**{**VALID, "longitude": 180}).longitude == 180.0
    assert validate_input(**{**VALID, "longitude": -180}).longitude == -180.0
    with pytest.raises(ValueError, match="longitude 需在 -180 到 180 之间"):
        validate_input(**{**VALID, "longitude": 180.1})
    with pytest.raises(ValueError, match="longitude 需在 -180 到 180 之间"):
        validate_input(**{**VALID, "longitude": -181})


def test_zi_shi_rule():
    assert validate_input(**{**VALID, "zi_shi_rule": 1}).zi_shi_rule == 1
    assert validate_input(**{**VALID, "zi_shi_rule": 2}).zi_shi_rule == 2
    with pytest.raises(ValueError, match="zi_shi_rule 必须是 1 或 2"):
        validate_input(**{**VALID, "zi_shi_rule": 3})


def test_range_helpers():
    assert validate_range_param("count", 1, 1, 10) == 1
    with pytest.raises(ValueError, match="count 需在 1 到 10 之间"):
        validate_range_param("count", 0, 1, 10)
    with pytest.raises(ValueError, match="count 需在 1 到 10 之间"):
        validate_range_param("count", 11, 1, 10)

    assert validate_year_value("year", 1900) == 1900
    with pytest.raises(ValueError, match="year 超出支持范围 1900–2100"):
        validate_year_value("year", 2101)


def test_liunian_range():
    assert validate_liunian_range(2027, 2036) == (2027, 2036)
    # 50 年可接受，51 年拒绝
    assert validate_liunian_range(2000, 2049) == (2000, 2049)
    with pytest.raises(ValueError, match="流年区间不能超过 50 年"):
        validate_liunian_range(2000, 2050)
    with pytest.raises(ValueError, match="year_from 不能大于 year_to"):
        validate_liunian_range(2030, 2020)


def test_liuri_range():
    d1, d2 = validate_liuri_range("2026-12-01", "2026-12-31")
    assert (d2 - d1).days + 1 == 31
    with pytest.raises(ValueError, match="流日区间不能超过 31 天"):
        validate_liuri_range("2026-12-01", "2027-01-01")
    with pytest.raises(ValueError, match="date_from 不能晚于 date_to"):
        validate_liuri_range("2026-12-10", "2026-12-01")
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        parse_date("2026/12/27", "date_from")
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        parse_date("2026-02-30", "date_from")
