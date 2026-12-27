"""test_tools.py：直接调用 T1–T8 8 个 tool 函数。"""

from __future__ import annotations

import datetime as dt
import json

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from bazi_mcp.constants import DISCLAIMER
from bazi_mcp.tools import (
    bazi_chart,
    bazi_dayun,
    bazi_full,
    bazi_liunian,
    bazi_liuri,
    bazi_liuyue,
    bazi_strength,
    bazi_transit,
)

BASE = dict(year=1990, month=1, day=1, hour=8, minute=30, gender="male")
TOOLS_EXPECTED = [
    "bazi_chart",
    "bazi_strength",
    "bazi_dayun",
    "bazi_liunian",
    "bazi_liuyue",
    "bazi_liuri",
    "bazi_transit",
    "bazi_full",
]


def _call_all():
    return {
        "bazi_chart": bazi_chart(**BASE),
        "bazi_strength": bazi_strength(**BASE),
        "bazi_dayun": bazi_dayun(**BASE),
        "bazi_liunian": bazi_liunian(**BASE, year_from=2027, year_to=2029),
        "bazi_liuyue": bazi_liuyue(**BASE, target_year=2027),
        "bazi_liuri": bazi_liuri(**BASE, date_from="2026-12-27"),
        "bazi_transit": bazi_transit(**BASE, target="2027"),
        "bazi_full": bazi_full(**BASE),
    }


def test_tool_functions_keep_names_and_docstrings():
    funcs = [bazi_chart, bazi_strength, bazi_dayun, bazi_liunian, bazi_liuyue, bazi_liuri, bazi_transit, bazi_full]
    assert [f.__name__ for f in funcs] == TOOLS_EXPECTED
    for f in funcs:
        assert f.__doc__ and len(f.__doc__.strip()) > 10


def test_all_tools_return_json_serializable_dict():
    results = _call_all()
    for name, res in results.items():
        assert isinstance(res, dict), name
        dumped = json.dumps(res, ensure_ascii=False)
        assert json.loads(dumped) == res, name
        assert "meta" in res and res["meta"]["disclaimer"] == DISCLAIMER, name
        assert "input" in res and res["input"]["solar"] == "1990-01-01 08:30", name
        assert res["meta"]["zi_shi_rule"] == 2, name


def test_bazi_chart():
    res = bazi_chart(**BASE)
    for key in ("input", "day_master", "four_pillars", "pillars", "relations", "extras", "shensha", "jieqi", "meta"):
        assert key in res
    assert res["four_pillars"] == {"year": "己巳", "month": "丙子", "day": "丙寅", "time": "壬辰"}
    assert res["day_master"]["gan"] == "丙"
    assert res["extras"]["tai_yuan"] == "丁卯"
    assert res["pillars"]["year"]["nayin"] == "大林木"
    assert res["shensha"]
    no_shensha = bazi_chart(**BASE, include_shensha=False)
    assert no_shensha["shensha"] == []


def test_bazi_strength():
    res = bazi_strength(**BASE)
    for key in (
        "wuxing_count",
        "wuxing_score",
        "factors",
        "verdict",
        "special",
        "pattern",
        "tiaohou",
        "yong_shen",
        "reasons",
        "method",
        "confidence",
        "input",
        "meta",
    ):
        assert key in res
    assert res["reasons"] and isinstance(res["reasons"], list)
    assert res["meta"]["method"] == res["method"]
    assert set(res["yong_shen"].keys()) == {"yong", "xi", "ji", "chou", "xian"}

    no_reasons = bazi_strength(**BASE, include_reasons=False)
    assert no_reasons["reasons"] == []
    assert no_reasons["verdict"] == res["verdict"]


def test_bazi_dayun():
    res = bazi_dayun(**BASE)
    assert res["direction"] == "逆行"
    assert res["start"]["start_desc"] == "8年3月10天"
    assert res["start"]["start_solar"] == "1998-04-11"
    assert len(res["dayun"]) == 8
    assert res["dayun"][0]["gan_zhi"] == "乙亥"
    assert len(res["xiaoyun"]) == 8

    res2 = bazi_dayun(**BASE, count=3, include_xiaoyun=False)
    assert len(res2["dayun"]) == 3
    assert res2["xiaoyun"] == []


def test_bazi_liunian_defaults():
    res = bazi_liunian(**BASE)
    current_year = dt.datetime.now().year
    assert res["year_from"] == current_year
    assert res["year_to"] == current_year + 9
    assert len(res["items"]) == 10
    assert res["items"][0]["year"] == current_year
    assert res["items"][0]["age"] == current_year - 1990 + 1

    res2 = bazi_liunian(**BASE, year_from=2027)
    assert res2["year_from"] == 2027 and res2["year_to"] == 2036
    assert res2["items"][0]["gan_zhi"] == "丁未"


def test_bazi_liuyue_defaults_and_explicit():
    current_year = dt.datetime.now().year
    res = bazi_liuyue(**BASE)
    assert res["year"] == current_year
    assert len(res["items"]) == 12

    res2 = bazi_liuyue(**BASE, target_year=2027)
    assert res2["year"] == 2027
    assert res2["items"][0]["gan_zhi"] == "壬寅"
    assert res2["items"][0]["jieqi_start"] == "2027-02-04 09:46"


def test_bazi_liuri():
    res = bazi_liuri(**BASE, date_from="2026-12-27")
    assert res["date_from"] == "2026-12-27"
    assert res["date_to"] == "2026-12-27"
    assert len(res["items"]) == 1
    assert res["items"][0]["gan_zhi"] == "乙亥"

    res2 = bazi_liuri(**BASE, date_from="2026-12-27", date_to="2026-12-28")
    assert len(res2["items"]) == 2


def test_bazi_transit():
    res = bazi_transit(**BASE, target="2027")
    assert res["target"]["level"] == "liunian"
    assert res["target"]["gan_zhi"] == "丁未"
    assert res["ten_god"]["gan"] == "劫财"
    assert "effect" in res and "relations" in res
    assert res["meta"]["method"].startswith("扶抑法")

    for t, level in (("2027-03", "liuyue"), ("2027-03-15", "liuri"), ("丁未", "ganzhi"), ("癸酉运", "dayun")):
        r = bazi_transit(**BASE, target=t)
        assert r["target"]["level"] == level


def test_bazi_full():
    res = bazi_full(**BASE)
    for key in ("input", "summary", "chart", "strength", "dayun", "current_dayun", "years", "meta"):
        assert key in res
    assert "日主丙火" in res["summary"]
    assert "喜用" in res["summary"]
    assert res["chart"]["four_pillars"]["day"] == "丙寅"
    assert "reasons" not in res["strength"]  # 摘要去掉长判据列表
    assert res["strength"]["factors"]["de_ling"] == 5
    assert len(res["dayun"]["dayun"]) == 8
    assert len(res["years"]) == 3

    current_year = dt.datetime.now().year
    assert res["meta"]["current_year"] == current_year
    assert res["meta"]["years_from"] == current_year + 1
    assert res["meta"]["years_to"] == current_year + 3
    assert str(current_year + 1) in res["summary"]
    assert res["meta"]["disclaimer"] == DISCLAIMER
    assert res["meta"]["method"] == res["strength"]["method"]

    # current_dayun 与当前年份匹配
    matched = [d for d in res["dayun"]["dayun"] if d["start_year"] <= current_year <= d["end_year"]]
    if matched:
        assert res["current_dayun"] is not None
        assert res["current_dayun"]["gan_zhi"] == matched[0]["gan_zhi"]
    else:
        assert res["current_dayun"] is None

    res5 = bazi_full(**BASE, years=5)
    assert len(res5["years"]) == 5


@pytest.mark.parametrize(
    ("fn", "kwargs", "match"),
    [
        (bazi_chart, {**BASE, "gender": "x"}, "gender 必须是 male 或 female"),
        (bazi_chart, {**BASE, "month": 2, "day": 30}, "非法公历日期：1990-02-30"),
        (bazi_chart, {**BASE, "year": 1899}, "year 超出支持范围 1900–2100"),
        (bazi_chart, {**BASE, "longitude": 181}, "longitude 需在 -180 到 180 之间"),
        (bazi_chart, {**BASE, "zi_shi_rule": 3}, "zi_shi_rule 必须是 1 或 2"),
        (
            bazi_chart,
            {**BASE, "calendar": "lunar", "lunar_leap": True, "year": 2025, "month": 5},
            "农历 2025 年没有闰 5 月",
        ),
        (bazi_strength, {**BASE, "hour": 24}, "hour 需在 0 到 23 之间"),
        (bazi_dayun, {**BASE, "count": 0}, "count 需在 1 到 10 之间"),
        (bazi_dayun, {**BASE, "count": 11}, "count 需在 1 到 10 之间"),
        (bazi_liunian, {**BASE, "year_from": 2030, "year_to": 2020}, "year_from 不能大于 year_to"),
        (bazi_liunian, {**BASE, "year_from": 2000, "year_to": 2060}, "流年区间不能超过 50 年"),
        (bazi_liuyue, {**BASE, "target_year": 2101}, "target_year 超出支持范围 1900–2100"),
        (bazi_liuri, {**BASE, "date_from": "2026/12/27"}, "YYYY-MM-DD"),
        (bazi_liuri, {**BASE, "date_from": "2026-12-01", "date_to": "2027-01-01"}, "流日区间不能超过 31 天"),
        (bazi_transit, {**BASE, "target": "abc"}, "无法解析 target：abc"),
        (bazi_full, {**BASE, "years": 0}, "years 需在 1 到 10 之间"),
        (bazi_full, {**BASE, "years": 11}, "years 需在 1 到 10 之间"),
    ],
)
def test_tool_errors_raise_tool_error(fn, kwargs, match):
    with pytest.raises(ToolError, match=match):
        fn(**kwargs)
