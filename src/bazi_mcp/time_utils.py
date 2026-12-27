"""F02–F04：时间口径（真太阳时、出生解析、节气上下文）。"""

from __future__ import annotations

import datetime as dt
import math
from typing import Any

from lunar_python import Lunar, Solar

from .schemas import BirthInfo, BirthInput
from .validate import LUNAR_MONTH_CN


def _fmt_minute(d: dt.datetime) -> str:
    return d.strftime("%Y-%m-%d %H:%M")


def _fmt_second(d: dt.datetime) -> str:
    return d.strftime("%Y-%m-%d %H:%M:%S")


def _solar_to_datetime(solar: Any) -> dt.datetime:
    return dt.datetime(
        solar.getYear(),
        solar.getMonth(),
        solar.getDay(),
        solar.getHour(),
        solar.getMinute(),
        solar.getSecond(),
    )


def true_solar_time(birth_dt: dt.datetime, longitude: float) -> dict[str, Any]:
    """F02 真太阳时：经度差 + 均时差校正（北京时间 UTC+8 基准经线 120°E）。

    Args:
        birth_dt: 北京时间（naive datetime）
        longitude: 出生地东经度数（西经为负）

    Returns:
        {"adjusted_datetime": datetime, "offset_minutes": float, "crossed_day": bool}
    """
    longitude_diff = (longitude - 120.0) * 4.0  # 分钟
    day_of_year = birth_dt.timetuple().tm_yday
    b = 2.0 * math.pi * (day_of_year - 81) / 364.0
    equation_of_time = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)  # 分钟
    offset_minutes = round(longitude_diff + equation_of_time, 1)
    adjusted = birth_dt + dt.timedelta(minutes=round(offset_minutes))
    return {
        "adjusted_datetime": adjusted,
        "offset_minutes": offset_minutes,
        "crossed_day": adjusted.date() != birth_dt.date(),
    }


def resolve_birth(params: BirthInput) -> BirthInfo:
    """F03 出生解析：应用真太阳时；公历/农历 -> Solar；生成 Lunar 与配置好 sect 的 EightChar。"""
    y, m, d, h, mi = params.year, params.month, params.day, params.hour, params.minute

    if params.calendar == "solar":
        solar_original = Solar.fromYmdHms(y, m, d, h, mi, 0)
        lunar_date = None
    else:
        lunar_month = -m if params.lunar_leap else m
        lunar_input = Lunar.fromYmdHms(y, lunar_month, d, h, mi, 0)
        solar_original = lunar_input.getSolar()
        leap_cn = "闰" if params.lunar_leap else ""
        lunar_date = f"农历{y}年{leap_cn}{LUNAR_MONTH_CN[m]}月{d}日 {h:02d}:{mi:02d}"

    input_solar = _fmt_minute(_solar_to_datetime(solar_original))

    true_solar_used = False
    offset_minutes = 0.0
    crossed_day = False
    adjusted_time: str | None = None
    solar = solar_original

    if params.longitude is not None:
        birth_dt = _solar_to_datetime(solar_original)
        adjust = true_solar_time(birth_dt, params.longitude)
        adj_dt: dt.datetime = adjust["adjusted_datetime"]
        solar = Solar.fromYmdHms(adj_dt.year, adj_dt.month, adj_dt.day, adj_dt.hour, adj_dt.minute, 0)
        true_solar_used = True
        offset_minutes = float(adjust["offset_minutes"])
        crossed_day = bool(adjust["crossed_day"])
        adjusted_time = _fmt_minute(adj_dt)

    lunar = solar.getLunar()
    ec = lunar.getEightChar()
    ec.setSect(params.zi_shi_rule)

    return BirthInfo(
        solar=solar,
        lunar=lunar,
        ec=ec,
        input_params=params,
        input_solar=input_solar,
        adjusted_time=adjusted_time,
        true_solar_time_used=true_solar_used,
        offset_minutes=round(offset_minutes, 1),
        crossed_day=crossed_day,
        zi_shi_rule=params.zi_shi_rule,
        gender=params.gender,
        calendar=params.calendar,
        lunar_date=lunar_date,
        lunar_month_note=params.lunar_month_note,
        jieqi=jieqi_context(lunar),
    )


def jieqi_context(lunar: Any) -> dict[str, Any]:
    """F04 节气上下文：出生前后节气名、交节时刻、距上一节/下一节天数。"""
    prev_jie = lunar.getPrevJie()
    next_jie = lunar.getNextJie()
    prev_dt = _solar_to_datetime(prev_jie.getSolar())
    next_dt = _solar_to_datetime(next_jie.getSolar())
    cur_dt = _solar_to_datetime(lunar.getSolar())
    return {
        "prev_name": prev_jie.getName(),
        "prev_time": _fmt_second(prev_dt),
        "next_name": next_jie.getName(),
        "next_time": _fmt_second(next_dt),
        "days_from_prev_jie": round((cur_dt - prev_dt).total_seconds() / 86400.0, 1),
        "days_to_next_jie": round((next_dt - cur_dt).total_seconds() / 86400.0, 1),
    }


def input_summary(birth: BirthInfo) -> dict[str, Any]:
    """统一的 input 口径字段（每个 tool 结果都带）。"""
    return {
        "solar": birth.input_solar,
        "calendar": birth.calendar,
        "lunar": birth.lunar_date,
        "lunar_month_note": birth.lunar_month_note,
        "gender": birth.gender,
        "zi_shi_rule": birth.zi_shi_rule,
        "true_solar_time_used": birth.true_solar_time_used,
        "offset_minutes": round(float(birth.offset_minutes), 1),
        "adjusted_time": birth.adjusted_time,
        "crossed_day": birth.crossed_day,
        "longitude": birth.input_params.longitude,
    }
