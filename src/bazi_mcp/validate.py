"""F01 validate_input：入参校验与规范化。

不合法入参统一抛 ValueError，由 tool 层转换为 ToolError。
"""

from __future__ import annotations

import datetime as dt

from lunar_python import LunarMonth, LunarYear

from .schemas import BirthInput

YEAR_MIN = 1900
YEAR_MAX = 2100

LUNAR_MONTH_CN: dict[int, str] = {
    1: "正",
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
    10: "十",
    11: "冬",
    12: "腊",
}


def _check_int_range(name: str, value: int, lo: int, hi: int, out_of_range_msg: str | None = None) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} 必须是整数")
    if value < lo or value > hi:
        raise ValueError(out_of_range_msg or f"{name} 需在 {lo} 到 {hi} 之间")


def validate_input(
    *,
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    gender: str,
    calendar: str = "solar",
    lunar_leap: bool = False,
    longitude: float | None = None,
    zi_shi_rule: int = 2,
) -> BirthInput:
    """校验并规范化全部公共入参，返回 BirthInput。"""
    if gender not in ("male", "female"):
        raise ValueError("gender 必须是 male 或 female")
    if calendar not in ("solar", "lunar"):
        raise ValueError("calendar 必须是 solar 或 lunar")

    _check_int_range("year", year, YEAR_MIN, YEAR_MAX, f"year 超出支持范围 {YEAR_MIN}–{YEAR_MAX}")
    _check_int_range("month", month, 1, 12)
    _check_int_range("hour", hour, 0, 23)
    _check_int_range("minute", minute, 0, 59)
    if zi_shi_rule not in (1, 2):
        raise ValueError("zi_shi_rule 必须是 1 或 2")
    if longitude is not None:
        if isinstance(longitude, bool) or not isinstance(longitude, (int, float)):
            raise ValueError("longitude 需为数字")
        if longitude < -180 or longitude > 180:
            raise ValueError("longitude 需在 -180 到 180 之间")

    lunar_month_note: str | None = None

    if calendar == "solar":
        if lunar_leap:
            raise ValueError("公历日期不支持 lunar_leap=true（lunar_leap 仅用于农历）")
        try:
            dt.date(year, month, day)
        except ValueError as exc:
            raise ValueError(f"非法公历日期：{year:04d}-{month:02d}-{day:02d}") from exc
    else:
        # 农历：闰月存在性与日数校验
        leap_month = LunarYear.fromYear(year).getLeapMonth()
        if lunar_leap and leap_month != month:
            raise ValueError(f"农历 {year} 年没有闰 {month} 月")
        if not lunar_leap and leap_month == month and leap_month != 0:
            lunar_month_note = f"农历 {year} 年有闰 {month} 月，本次按平月（非闰月）处理；如需闰月请设 lunar_leap=true"
        month_for_count = -month if lunar_leap else month
        try:
            day_count = LunarMonth.fromYm(year, month_for_count).getDayCount()
        except Exception as exc:  # pragma: no cover - 防御：lunar-python 内部异常
            raise ValueError(f"农历 {year} 年 {month} 月不存在") from exc
        if day < 1 or day > day_count:
            month_cn = LUNAR_MONTH_CN[month]
            leap_cn = "闰" if lunar_leap else ""
            if day < 1:
                raise ValueError(f"农历 {year} 年{leap_cn}{month_cn}月日期需从 1 开始")
            raise ValueError(f"农历 {year} 年{leap_cn}{month_cn}月只有 {day_count} 天")

    return BirthInput(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        gender=gender,
        calendar=calendar,
        lunar_leap=bool(lunar_leap),
        longitude=float(longitude) if longitude is not None else None,
        zi_shi_rule=zi_shi_rule,
        lunar_month_note=lunar_month_note,
    )


# ---------------------------------------------------------------------------
# 特定 tool 的区间校验
# ---------------------------------------------------------------------------


def validate_range_param(name: str, value: int, lo: int, hi: int) -> int:
    """校验整数参数区间（如 dayun.count 1–10、full.years 1–10）。"""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} 必须是整数")
    if value < lo or value > hi:
        raise ValueError(f"{name} 需在 {lo} 到 {hi} 之间")
    return value


def validate_year_value(name: str, year: int) -> int:
    if isinstance(year, bool) or not isinstance(year, int):
        raise ValueError(f"{name} 必须是整数")
    if year < YEAR_MIN or year > YEAR_MAX:
        raise ValueError(f"{name} 超出支持范围 {YEAR_MIN}–{YEAR_MAX}")
    return year


def validate_liunian_range(year_from: int, year_to: int) -> tuple[int, int]:
    """流年区间：year_from <= year_to，且跨度不超过 50 年。"""
    validate_year_value("year_from", year_from)
    validate_year_value("year_to", year_to)
    if year_from > year_to:
        raise ValueError("year_from 不能大于 year_to")
    if year_to - year_from + 1 > 50:
        raise ValueError("流年区间不能超过 50 年")
    return year_from, year_to


def parse_date(date_str: str, name: str = "date") -> dt.date:
    try:
        return dt.datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{name} 格式需为 YYYY-MM-DD：{date_str}") from exc


def validate_liuri_range(date_from: str, date_to: str) -> tuple[dt.date, dt.date]:
    """流日区间：date_from <= date_to，且跨度不超过 31 天。"""
    d_from = parse_date(date_from, "date_from")
    d_to = parse_date(date_to, "date_to")
    if d_from.year < YEAR_MIN or d_to.year > YEAR_MAX:
        raise ValueError(f"日期超出支持范围 {YEAR_MIN}–{YEAR_MAX}")
    if d_from > d_to:
        raise ValueError("date_from 不能晚于 date_to")
    if (d_to - d_from).days + 1 > 31:
        raise ValueError("流日区间不能超过 31 天")
    return d_from, d_to
