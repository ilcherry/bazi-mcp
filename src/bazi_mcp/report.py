"""F24 build_full_report：聚合摘要 + 当前大运 + 未来 N 年流年 + 确定性中文总结。"""

from __future__ import annotations

import datetime as dt
from typing import Any

from . import __version__
from .constants import DISCLAIMER
from .time_utils import input_summary
from .transit import liunian_list


def _compact_dayun_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "gan_zhi": item["gan_zhi"],
        "ten_god": item["ten_god"],
        "start_age": item["start_age"],
        "end_age": item["end_age"],
        "start_year": item["start_year"],
        "end_year": item["end_year"],
        "favorability": item["favorability"],
    }


def build_full_report(
    birth: Any,
    chart: dict[str, Any],
    strength: dict[str, Any],
    dayun_result: dict[str, Any],
    years: int = 3,
    now_year: int | None = None,
) -> dict[str, Any]:
    """F24 一站式聚合（T8 使用）：复用同一 BirthInfo / chart / strength，避免重复排盘。"""
    if now_year is None:
        now_year = dt.datetime.now().year
    if isinstance(years, bool) or not isinstance(years, int) or not 1 <= years <= 10:
        raise ValueError("years 需在 1 到 10 之间")

    # chart 摘要
    chart_summary = {
        "input": chart["input"],
        "day_master": chart["day_master"],
        "four_pillars": chart["four_pillars"],
        "pillars": chart["pillars"],
        "relations": chart["relations"],
        "extras": chart["extras"],
        "shensha": chart["shensha"],
    }

    # strength 摘要（去掉长判据列表，保留关键结论）
    strength_summary = {
        "wuxing_count": strength["wuxing_count"],
        "wuxing_score": strength["wuxing_score"],
        "factors": {k: v["score"] for k, v in strength["factors"].items()},
        "total_score": strength["total_score"],
        "verdict": strength["verdict"],
        "special": strength["special"],
        "special_name": strength["special_name"],
        "pattern": strength["pattern"],
        "tiaohou": strength["tiaohou"],
        "yong_shen": strength["yong_shen"],
        "method": strength["method"],
        "confidence": strength["confidence"],
    }

    # dayun 摘要
    dayun_summary = {
        "direction": dayun_result["direction"],
        "start": dayun_result["start"],
        "dayun": [_compact_dayun_item(item) for item in dayun_result["dayun"]],
    }

    # 当前大运（按当前年份匹配）
    current_dayun: dict[str, Any] | None = None
    for item in dayun_result["dayun"]:
        if item["start_year"] <= now_year <= item["end_year"]:
            current_dayun = _compact_dayun_item(item)
            break

    # 未来 N 年流年（now_year+1 .. now_year+years）
    year_from = now_year + 1
    year_to = now_year + years
    years_items = liunian_list(
        birth, chart, strength, year_from, year_to, sect=int(dayun_result.get("start", {}).get("sect", 1))
    )

    # 确定性中文总结
    gender_label = "男" if birth.gender == "male" else "女"
    dm = chart["day_master"]
    ys = strength["yong_shen"]
    xiyong = ys["yong"]["element"] + ys["xi"]["element"]
    ji_elements = ys["ji"]["element"] + ys["chou"]["element"]
    start = dayun_result["start"]
    direction = dayun_result["direction"]
    month_zhi = chart["pillars"]["month"]["zhi"]

    special_text = f"（{strength['special_name']}）" if strength.get("special") and strength.get("special_name") else ""
    if current_dayun is not None:
        current_text = (
            f"当前行{current_dayun['gan_zhi']}大运（{current_dayun['start_year']}–{current_dayun['end_year']}）"
        )
    else:
        first = dayun_result["dayun"][0] if dayun_result["dayun"] else None
        if first is not None and now_year < first["start_year"]:
            current_text = f"尚未起运（首步大运{first['gan_zhi']}自{first['start_year']}年起）"
        else:
            current_text = "当前年份不在所列大运区间内"
    years_text = "、".join(f"{it['year']}{it['gan_zhi']}（{it['favorability']['label']}）" for it in years_items)

    summary = (
        f"{gender_label}命，日主{dm['gan']}{dm['wuxing']}，生于{month_zhi}月，旺衰{strength['verdict']}{special_text}；"
        f"喜用{xiyong}，忌{ji_elements}；"
        f"{start['start_age']}岁起运（{start['start_desc']}），{direction}；"
        f"{current_text}；"
        f"未来{years}年流年：{years_text}"
    )

    meta = {
        "version": __version__,
        "method": strength["method"],
        "zi_shi_rule": birth.zi_shi_rule,
        "true_solar_time_used": birth.true_solar_time_used,
        "disclaimer": DISCLAIMER,
        "current_year": now_year,
        "years_from": year_from,
        "years_to": year_to,
    }

    return {
        "input": input_summary(birth),
        "summary": summary,
        "chart": chart_summary,
        "strength": strength_summary,
        "dayun": dayun_summary,
        "current_dayun": current_dayun,
        "years": years_items,
        "meta": meta,
    }
