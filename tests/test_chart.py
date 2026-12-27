"""test_chart.py：F05–F10 排盘层。"""

from __future__ import annotations

import pytest
from conftest import make_chart

from bazi_mcp.chart import (
    build_chart,
    build_four_pillars,
    chart_extras,
    ganzhi_relations,
    pillar_detail,
    shensha,
    wuxing_stat,
)
from bazi_mcp.constants import HIDE_GAN, WUXING_ORDER
from bazi_mcp.schemas import StrengthConfig


def test_build_four_pillars_baseline(baseline_birth):
    core = build_four_pillars(baseline_birth)
    assert core["four_pillars"] == {"year": "己巳", "month": "丙子", "day": "丙寅", "time": "壬辰"}
    assert core["day_gan"] == "丙"
    assert core["day_zhi"] == "寅"
    year = core["pillars"]["year"]
    assert year["gan"] == "己" and year["zhi"] == "巳"
    assert year["gan_ten_god"] == "伤官"
    assert year["hidden_gan"] == ["丙", "庚", "戊"]
    assert year["zhi_ten_gods"] == ["比肩", "偏财", "食神"]
    assert year["nayin"] == "大林木"
    assert year["di_shi"] == "临官"
    assert year["xun_kong"] == "戌亥"
    assert year["wuxing"] == "土火"
    assert core["pillars"]["day"]["gan_ten_god"] == "日主"
    assert core["pillars"]["month"]["hidden_gan"] == ["癸"]
    assert core["pillars"]["time"]["nayin"] == "长流水"


def test_pillar_detail_standalone_matches_library(baseline_birth):
    ec = baseline_birth.ec
    stand = pillar_detail(ec.getYearGan(), ec.getYearZhi(), ec.getDayGan())
    assert stand.gan_ten_god == ec.getYearShiShenGan()
    assert stand.hidden_gan == ec.getYearHideGan()
    assert stand.zhi_ten_gods == ec.getYearShiShenZhi()
    assert stand.nayin == ec.getYearNaYin()
    assert stand.di_shi == ec.getYearDiShi()
    assert stand.xun_kong == ec.getYearXunKong()
    assert stand.wuxing == ec.getYearWuXing()
    day = pillar_detail(ec.getDayGan(), ec.getDayZhi(), ec.getDayGan(), is_day_pillar=True)
    assert day.gan_ten_god == "日主"
    assert day.di_shi == ec.getDayDiShi()
    assert day.xun_kong == ec.getDayXunKong()


def test_hidden_gan_table_covers_all_branches():
    assert set(HIDE_GAN) == set("子丑寅卯辰巳午未申酉戌亥")
    for zhi, gans in HIDE_GAN.items():
        assert gans, zhi
        assert all(g in "甲乙丙丁戊己庚辛壬癸" for g in gans), zhi


def test_wuxing_stat(baseline_chart):
    stat = wuxing_stat(baseline_chart["pillars"])
    counts = stat["wuxing_count"]
    assert list(counts.keys()) == WUXING_ORDER
    # 4 天干 + 四支藏干（3 + 1 + 3 + 3 = 10）共 14 字
    assert sum(counts.values()) == 14
    assert counts == {"木": 2, "火": 4, "土": 4, "金": 1, "水": 3}
    pct_sum = sum(stat["wuxing_score"][el]["percent"] for el in WUXING_ORDER)
    assert abs(pct_sum - 100.0) <= 0.3
    assert stat["total_score"] == pytest.approx(sum(stat["wuxing_score"][el]["score"] for el in WUXING_ORDER), abs=0.2)
    for el in WUXING_ORDER:
        assert stat["wuxing_score"][el]["score"] > 0


def test_wuxing_stat_config_adjustable(baseline_chart):
    cfg = StrengthConfig(gan_weight=2.0, month_branch_multiplier=1.0, day_branch_multiplier=1.0)
    stat = wuxing_stat(baseline_chart["pillars"], cfg)
    stat_default = wuxing_stat(baseline_chart["pillars"])
    assert stat != stat_default
    assert abs(sum(stat["wuxing_score"][el]["percent"] for el in WUXING_ORDER) - 100.0) <= 0.3


def _rel_dicts(pillars):
    """ganzhi_relations 返回 Relation 模型列表，测试中转为 dict 断言。"""
    return [r.model_dump() for r in ganzhi_relations(pillars)]


def test_ganzhi_relations_baseline(baseline_chart):
    rels = baseline_chart["relations"]
    types = [r["type"] for r in rels]
    assert "六害" in types and "相刑" in types and "半合" in types and "半会" in types and "天干相冲" in types
    # 年支巳 vs 日支寅：六害 + 相刑（无恩之刑）
    ji_hai = next(r for r in rels if r["type"] == "六害")
    assert ji_hai["ganzhi"] == ["巳", "寅"]
    assert ji_hai["pillars"] == ["年支", "日支"]
    xing = next(r for r in rels if r["type"] == "相刑")
    assert xing["subtype"] == "无恩之刑"
    # 月支子 + 时支辰：半合水
    banhe = next(r for r in rels if r["type"] == "半合")
    assert banhe["ganzhi"] == ["子", "辰"] and banhe["element"] == "水"
    # 天干相冲 丙壬（月干/时干 与 日干/时干）
    chongs = [r for r in rels if r["type"] == "天干相冲"]
    assert len(chongs) == 2
    assert all(r["ganzhi"] == ["丙", "壬"] for r in chongs)
    # 无六合
    assert "六合" not in types


def test_ganzhi_relations_sanhe_and_wuhe():
    pillars = {
        "year": {"gan": "甲", "zhi": "子"},
        "month": {"gan": "己", "zhi": "丑"},
        "day": {"gan": "丙", "zhi": "申"},
        "time": {"gan": "辛", "zhi": "辰"},
    }
    rels = _rel_dicts(pillars)
    types = [r["type"] for r in rels]
    # 天干五合：甲己合土、丙辛合水
    wuhe = [r for r in rels if r["type"] == "天干五合"]
    assert {tuple(r["ganzhi"]) for r in wuhe} == {("甲", "己"), ("丙", "辛")}
    assert {r["element"] for r in wuhe} == {"土", "水"}
    # 地支三合 申子辰水（完整三合），不再重复半合
    sanhe = [r for r in rels if r["type"] == "三合"]
    assert len(sanhe) == 1 and sanhe[0]["element"] == "水"
    assert set(sanhe[0]["ganzhi"]) == {"申", "子", "辰"}
    assert "半合" not in types
    # 六合 子丑土
    liuhe = [r for r in rels if r["type"] == "六合"]
    assert any(r["ganzhi"] == ["子", "丑"] and r["element"] == "土" for r in liuhe)


def test_ganzhi_relations_sanhui_and_zixing():
    pillars = {
        "year": {"gan": "甲", "zhi": "寅"},
        "month": {"gan": "乙", "zhi": "卯"},
        "day": {"gan": "丙", "zhi": "辰"},
        "time": {"gan": "丁", "zhi": "辰"},
    }
    rels = _rel_dicts(pillars)
    sanhui = [r for r in rels if r["type"] == "三会"]
    # 日支、时支均为辰，故寅卯辰三会分别按（年,月,日）与（年,月,时）各记一条
    assert len(sanhui) == 2
    assert all(r["element"] == "木" and r["ganzhi"] == ["寅", "卯", "辰"] for r in sanhui)
    zixing = [r for r in rels if r["type"] == "自刑"]
    assert len(zixing) == 1 and zixing[0]["ganzhi"] == ["辰", "辰"]
    # 卯辰六害
    assert any(r["type"] == "六害" and set(r["ganzhi"]) == {"卯", "辰"} for r in rels)


def test_shensha_baseline(baseline_chart):
    names = {s["name"]: s for s in baseline_chart["shensha"]}
    assert "天乙贵人" in names
    assert names["天乙贵人"]["pillars"] == ["月支"]
    assert "年干" in names["天乙贵人"]["based_on"]
    assert names["禄神"]["pillars"] == ["年支"] and names["禄神"]["based_on"] == "日干"
    assert names["劫煞"]["pillars"] == ["日支"] and names["劫煞"]["based_on"] == "年支"
    assert names["亡神"]["pillars"] == ["年支"] and names["亡神"]["based_on"] == "日支"
    assert names["天德贵人"]["pillars"] == ["年支"] and names["天德贵人"]["based_on"] == "月支"
    assert names["月德贵人"]["pillars"] == ["时干"] and names["月德贵人"]["based_on"] == "月支"
    # 固定表序
    order = [s["name"] for s in baseline_chart["shensha"]]
    assert order.index("天乙贵人") < order.index("禄神") < order.index("天德贵人") < order.index("月德贵人")


def test_shensha_disabled(baseline_chart):
    core = {
        "pillars": baseline_chart["pillars"],
        "day_gan": baseline_chart["day_master"]["gan"],
        "year_gan": baseline_chart["pillars"]["year"]["gan"],
        "year_zhi": baseline_chart["pillars"]["year"]["zhi"],
        "month_zhi": baseline_chart["pillars"]["month"]["zhi"],
        "day_zhi": baseline_chart["pillars"]["day"]["zhi"],
    }
    assert shensha(core, enabled=False) == []


def test_shensha_kuigang_and_kongwang_synthetic():
    pillars = {
        "year": {"gan": "甲", "zhi": "戌"},
        "month": {"gan": "丙", "zhi": "寅"},
        "day": {"gan": "庚", "zhi": "辰"},
        "time": {"gan": "丁", "zhi": "亥"},
    }
    chart = {
        "pillars": pillars,
        "day_gan": "庚",
        "year_gan": "甲",
        "year_zhi": "戌",
        "month_zhi": "寅",
        "day_zhi": "辰",
    }
    names = {s["name"]: s for s in shensha(chart)}
    assert "魁罡" in names and names["魁罡"]["pillars"] == ["日柱"]
    # 庚辰日旬空 申酉，四支中无申酉 → 不落空
    assert "空亡" not in names

    pillars2 = {
        "year": {"gan": "甲", "zhi": "申"},
        "month": {"gan": "丙", "zhi": "寅"},
        "day": {"gan": "庚", "zhi": "辰"},
        "time": {"gan": "丁", "zhi": "亥"},
    }
    chart2 = {
        "pillars": pillars2,
        "day_gan": "庚",
        "year_gan": "甲",
        "year_zhi": "申",
        "month_zhi": "寅",
        "day_zhi": "辰",
    }
    names2 = {s["name"]: s for s in shensha(chart2)}
    assert "空亡" in names2 and names2["空亡"]["pillars"] == ["年支"]
    assert names2["空亡"]["based_on"] == "日柱旬空"


def test_chart_extras(baseline_birth):
    extras = chart_extras(baseline_birth.ec)
    assert extras["tai_yuan"] == "丁卯"
    assert extras["ming_gong"] == "丁丑"
    assert extras["shen_gong"] == "己巳"
    assert extras["tai_xi"]  # 胎息非空
    assert extras["nayin"]["tai_yuan"] == "炉中火"


def test_build_chart_structure(baseline_params, baseline_birth):
    chart = build_chart(baseline_params, baseline_birth)
    for key in ("input", "day_master", "four_pillars", "pillars", "relations", "extras", "shensha", "jieqi"):
        assert key in chart
    assert chart["day_master"] == {"gan": "丙", "wuxing": "火", "yinyang": "阳"}
    assert chart["input"]["solar"] == "1990-01-01 08:30"
    assert chart["input"]["zi_shi_rule"] == 2
    assert chart["input"]["true_solar_time_used"] is False


def test_chart_include_shensha_false():
    params, birth, chart = make_chart(1990, 1, 1, 8, 30, include_shensha=False)
    assert chart["shensha"] == []
    assert build_chart(params, birth, include_shensha=True)["shensha"] != []


def test_full_sanhe_suppresses_banhe_only_for_covered_pair():
    pillars = {
        "year": {"gan": "甲", "zhi": "申"},
        "month": {"gan": "乙", "zhi": "子"},
        "day": {"gan": "丙", "zhi": "辰"},
        "time": {"gan": "丁", "zhi": "丑"},
    }
    rels = _rel_dicts(pillars)
    assert any(r["type"] == "三合" for r in rels)
    assert not any(r["type"] == "半合" for r in rels)
