"""T1–T8：8 个 MCP Tool。

工具层只做：校验入参（validate_input）-> 调纯函数 -> 拼 dict（不含业务算法）。
docstring 即 LLM 可见的 tool description。
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError

from .app import mcp
from .chart import build_chart
from .constants import DISCLAIMER
from .report import build_full_report
from .schemas import BirthInfo, BirthInput
from .strength import build_strength
from .time_utils import input_summary, resolve_birth
from .transit import (
    build_dayun_result,
    liunian_list,
    liuri_list,
    liuyue_list,
    resolve_transit_target,
    transit_relation,
)
from .validate import validate_input, validate_liunian_range, validate_range_param, validate_year_value

logger = logging.getLogger("bazi_mcp.tools")


def _meta(birth: BirthInfo, method: str | None = None) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "zi_shi_rule": birth.zi_shi_rule,
        "true_solar_time_used": birth.true_solar_time_used,
        "disclaimer": DISCLAIMER,
    }
    if method is not None:
        meta["method"] = method
    return meta


def _prepare(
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
) -> tuple[BirthInput, BirthInfo]:
    params = validate_input(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        gender=gender,
        calendar=calendar,
        lunar_leap=lunar_leap,
        longitude=longitude,
        zi_shi_rule=zi_shi_rule,
    )
    return params, resolve_birth(params)


def _log(name: str, t0: float, ok: bool) -> None:
    logger.info("tool=%s elapsed_ms=%.1f ok=%s", name, (time.perf_counter() - t0) * 1000.0, ok)


def _chart_and_strength(params: BirthInput, birth: BirthInfo, include_shensha: bool = False) -> tuple[dict, dict]:
    chart = build_chart(params, birth, include_shensha=include_shensha)
    strength = build_strength(params, birth, chart)
    return chart, strength


# ---------------------------------------------------------------------------
# T1 bazi_chart
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_chart(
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
    include_shensha: bool = True,
) -> dict:
    """四柱排盘：输出年月日时四柱干支、藏干、十神、五行、纳音、十二长生、空亡、胎元命宫身宫、干支合冲刑害、神煞。"""
    t0 = time.perf_counter()
    try:
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        chart = build_chart(params, birth, include_shensha=include_shensha)
        chart["meta"] = _meta(birth)
    except ValueError as exc:
        _log("bazi_chart", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_chart", t0, True)
    return chart


# ---------------------------------------------------------------------------
# T2 bazi_strength
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_strength(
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
    include_reasons: bool = True,
) -> dict:
    """旺衰与喜忌：五行个数与加权力量、得令/得地/得势明细、身旺/身弱/从格/专旺、格局、调候、喜用/忌/仇/闲神及判据。"""
    t0 = time.perf_counter()
    try:
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        _, strength = _chart_and_strength(params, birth)
        if not include_reasons:
            strength["reasons"] = []
        strength["meta"] = _meta(birth, method=strength["method"])
    except ValueError as exc:
        _log("bazi_strength", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_strength", t0, True)
    return strength


# ---------------------------------------------------------------------------
# T3 bazi_dayun
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_dayun(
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
    count: int = 8,
    include_xiaoyun: bool = True,
) -> dict:
    """大运：起运岁数、交运日期、顺逆、每步大运干支/十神/起止年/年龄，并附起运前小运。"""
    t0 = time.perf_counter()
    try:
        validate_range_param("count", count, 1, 10)
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        chart, strength = _chart_and_strength(params, birth)
        result = build_dayun_result(birth, chart, strength, count=count, include_xiaoyun=include_xiaoyun)
        result = {"input": input_summary(birth), **result, "meta": _meta(birth, method=strength["method"])}
    except ValueError as exc:
        _log("bazi_dayun", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_dayun", t0, True)
    return result


# ---------------------------------------------------------------------------
# T4 bazi_liunian
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_liunian(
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
    year_from: int | None = None,
    year_to: int | None = None,
) -> dict:
    """流年：指定公历年份区间的流年干支、虚岁年龄、十神、与原局关系、喜忌作用。"""
    t0 = time.perf_counter()
    try:
        current_year = dt.datetime.now().year
        yf = current_year if year_from is None else year_from
        yt = (yf + 9) if year_to is None else year_to
        yf, yt = validate_liunian_range(yf, yt)
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        chart, strength = _chart_and_strength(params, birth)
        items = liunian_list(birth, chart, strength, yf, yt)
        result = {
            "input": input_summary(birth),
            "year_from": yf,
            "year_to": yt,
            "items": items,
            "meta": _meta(birth, method=strength["method"]),
        }
    except ValueError as exc:
        _log("bazi_liunian", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_liunian", t0, True)
    return result


# ---------------------------------------------------------------------------
# T5 bazi_liuyue
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_liuyue(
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
    target_year: int | None = None,
) -> dict:
    """流月：某一公历年的 12 个节气月干支、节气起止区间、十神、与原局关系、喜忌。

    target_year 为要查询的公历年份（默认今年；与出生年 year 区分）。
    """
    t0 = time.perf_counter()
    try:
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        resolved_year = dt.datetime.now().year if target_year is None else target_year
        validate_year_value("target_year", resolved_year)
        chart, strength = _chart_and_strength(params, birth)
        items = liuyue_list(chart, strength, resolved_year)
        result = {
            "input": input_summary(birth),
            "year": resolved_year,
            "items": items,
            "meta": _meta(birth, method=strength["method"]),
        }
    except ValueError as exc:
        _log("bazi_liuyue", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_liuyue", t0, True)
    return result


# ---------------------------------------------------------------------------
# T6 bazi_liuri
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_liuri(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    gender: str,
    date_from: str,
    calendar: str = "solar",
    lunar_leap: bool = False,
    longitude: float | None = None,
    zi_shi_rule: int = 2,
    date_to: str | None = None,
) -> dict:
    """流日：某天或某日期区间（最多 31 天）的日干支、十神、与原局关系、喜忌。"""
    t0 = time.perf_counter()
    try:
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        resolved_to = date_from if date_to is None else date_to
        chart, strength = _chart_and_strength(params, birth)
        items = liuri_list(chart, strength, date_from, resolved_to)
        result = {
            "input": input_summary(birth),
            "date_from": date_from,
            "date_to": resolved_to,
            "items": items,
            "meta": _meta(birth, method=strength["method"]),
        }
    except ValueError as exc:
        _log("bazi_liuri", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_liuri", t0, True)
    return result


# ---------------------------------------------------------------------------
# T7 bazi_transit
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_transit(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    gender: str,
    target: str,
    calendar: str = "solar",
    lunar_leap: bool = False,
    longitude: float | None = None,
    zi_shi_rule: int = 2,
) -> dict:
    """岁运作用：把大运/流年/流月/流日干支叠加到原局，计算十神、刑冲合害、对喜用神的加减分与综合倾向。"""
    t0 = time.perf_counter()
    try:
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        resolved = resolve_transit_target(target, birth)
        chart, strength = _chart_and_strength(params, birth)
        result = transit_relation(resolved, chart, strength)
        result["input"] = input_summary(birth)
        result["meta"] = _meta(birth, method=strength["method"])
    except ValueError as exc:
        _log("bazi_transit", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_transit", t0, True)
    return result


# ---------------------------------------------------------------------------
# T8 bazi_full
# ---------------------------------------------------------------------------


@mcp.tool(structured_output=True)
def bazi_full(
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
    years: int = 3,
) -> dict:
    """完整命盘报告：一次返回排盘摘要、旺衰与喜用忌神、起运与大运、当前大运、未来 N 年流年摘要与中文总结。

    是默认入口。
    """
    t0 = time.perf_counter()
    try:
        validate_range_param("years", years, 1, 10)
        params, birth = _prepare(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            gender=gender,
            calendar=calendar,
            lunar_leap=lunar_leap,
            longitude=longitude,
            zi_shi_rule=zi_shi_rule,
        )
        chart = build_chart(params, birth, include_shensha=True)
        strength = build_strength(params, birth, chart)
        dayun_result = build_dayun_result(birth, chart, strength, count=8, include_xiaoyun=False)
        report = build_full_report(birth, chart, strength, dayun_result, years=years)
    except ValueError as exc:
        _log("bazi_full", t0, False)
        raise ToolError(str(exc)) from exc
    _log("bazi_full", t0, True)
    return report
