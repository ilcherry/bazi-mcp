"""test_strength.py：F11–F15 旺衰、调候、格局、喜用神、解释。"""

from __future__ import annotations

from conftest import make_chart, synthetic_chart

from bazi_mcp.chart import wuxing_stat
from bazi_mcp.constants import STAR_TEN_GODS, WUXING_ORDER
from bazi_mcp.schemas import StrengthConfig
from bazi_mcp.strength import (
    build_strength,
    daymaster_strength,
    determine_pattern,
    explain,
    tiaohou,
    yong_shen,
)


def test_daymaster_strength_baseline(baseline_chart, baseline_strength):
    factors = baseline_strength["factors"]
    assert factors["de_ling"]["score"] == 5
    assert "月支子水本气癸水" in factors["de_ling"]["detail"]
    assert "死地" in factors["de_ling"]["detail"]
    assert factors["de_di"]["score"] == 35  # 原始 36 分，封顶 35
    assert "封顶" in factors["de_di"]["detail"]
    assert factors["de_shi"]["score"] == 8
    assert baseline_strength["total_score"] == 48.0
    assert baseline_strength["verdict"] == "中和"
    assert baseline_strength["special"] is None


def test_factors_caps_and_verdict_thresholds():
    # 多个盘验证：分项不超过上限，verdict 与总分阈值一致
    cases = [
        (1990, 1, 1, 8, 30),
        (1988, 6, 15, 23, 30),
        (2000, 2, 4, 10, 20),
        (2025, 7, 25, 12, 0),
        (1975, 11, 7, 5, 5),
    ]
    for y, m, d, h, mi in cases:
        _, _, chart = make_chart(y, m, d, h, mi)
        stat = wuxing_stat(chart["pillars"])
        ds = daymaster_strength(chart, stat)
        f = ds["factors"]
        assert 0 <= f["de_ling"]["score"] <= 40
        assert 0 <= f["de_di"]["score"] <= 35
        assert 0 <= f["de_shi"]["score"] <= 25
        total = f["de_ling"]["score"] + f["de_di"]["score"] + f["de_shi"]["score"]
        assert ds["total_score"] == total
        if total >= 80:
            assert ds["verdict"] == "身旺"
        elif total >= 65:
            assert ds["verdict"] == "偏旺"
        elif total >= 45:
            assert ds["verdict"] == "中和"
        elif total >= 30:
            assert ds["verdict"] == "偏弱"
        else:
            assert ds["verdict"] == "身弱"


def test_congge_special():
    # 庚申 辛酉 丙申 己丑：日主丙火无根，同类（火+木）占比 < 10% → 从格，金（财）最旺 → 从财格
    chart = synthetic_chart("丙", [("庚", "申"), ("辛", "酉"), ("丙", "申"), ("己", "丑")])
    stat = wuxing_stat(chart["pillars"])
    ds = daymaster_strength(chart, stat)
    assert ds["special"] == "从格"
    assert ds["special_name"] == "从财格"


def test_congge_disabled_by_config():
    chart = synthetic_chart("丙", [("庚", "申"), ("辛", "酉"), ("丙", "申"), ("己", "丑")])
    stat = wuxing_stat(chart["pillars"])
    ds = daymaster_strength(chart, stat, StrengthConfig(enable_congge=False))
    assert ds["special"] is None


def test_zhuanwang_special():
    # 甲寅 丙午 丙戌 甲午：寅午戌三合火局，火木同类占比 ≥ 55%，火 ≥ 5 字 → 专旺（炎上格）
    chart = synthetic_chart("丙", [("甲", "寅"), ("丙", "午"), ("丙", "戌"), ("甲", "午")])
    stat = wuxing_stat(chart["pillars"])
    ds = daymaster_strength(chart, stat)
    assert ds["special"] == "专旺"
    assert ds["special_name"] == "炎上格"


def test_tiaohou_winter_summer_spring():
    winter = tiaohou({"month_zhi": "子"})
    assert winter["primary"] == "火" and winter["applied"] is True
    assert "冬" in winter["reason"]

    summer = tiaohou({"month_zhi": "午"})
    assert summer["primary"] == "水" and summer["applied"] is True

    spring = tiaohou({"month_zhi": "寅"})
    assert spring["primary"] is None and spring["applied"] is False

    chen = tiaohou({"month_zhi": "辰"})
    assert chen["primary"] == "火" and chen["applied"] is True

    xu = tiaohou({"month_zhi": "戌"})
    assert xu["primary"] == "水" and xu["applied"] is True

    off = tiaohou({"month_zhi": "子"}, StrengthConfig(enable_tiaohou=False))
    assert off["applied"] is False


def test_determine_pattern_baseline(baseline_chart, baseline_strength):
    pattern = baseline_strength["pattern"]
    assert pattern["name"] == "正官格"
    assert pattern["confidence"] == 0.5
    assert pattern["month_zhi"] == "子"
    assert pattern["revealed"] == []
    assert "不透" in pattern["basis"]


def test_determine_pattern_revealed():
    # 日主丙，月支子（本气癸=正官），年干透癸 → 正官格 0.8
    chart = synthetic_chart("丙", [("癸", "酉"), ("庚", "子"), ("丙", "寅"), ("壬", "辰")])
    pattern = determine_pattern(chart, {"verdict": "中和"})
    assert pattern["name"] == "正官格"
    assert pattern["confidence"] == 0.8
    assert pattern["revealed"] == ["年干"]


def test_determine_pattern_jianlu_yueren():
    jianlu = determine_pattern(synthetic_chart("甲", [("甲", "子"), ("丙", "寅"), ("甲", "辰"), ("庚", "午")]), {})
    assert jianlu["name"] == "建禄格"
    yueren = determine_pattern(synthetic_chart("丙", [("甲", "子"), ("甲", "午"), ("丙", "寅"), ("庚", "寅")]), {})
    assert yueren["name"] == "月刃格"


def test_determine_pattern_special_override(baseline_chart):
    pattern = determine_pattern(baseline_chart, {"verdict": "身弱", "special": "从格", "special_name": "从财格"})
    assert pattern["name"] == "从财格"
    assert "从格" in pattern["basis"]


def test_yong_shen_roles_complete_and_distinct(baseline_chart, baseline_strength):
    ys = baseline_strength["yong_shen"]
    roles = ("yong", "xi", "ji", "chou", "xian")
    elements = [ys[r]["element"] for r in roles]
    assert len(set(elements)) == 5
    assert set(elements) == set(WUXING_ORDER)
    for r in roles:
        entry = ys[r]
        assert entry["ten_gods"] in STAR_TEN_GODS.values()
        assert set(STAR_TEN_GODS.keys()) & set(k for k, v in STAR_TEN_GODS.items() if v == entry["ten_gods"])
        assert 0 <= entry["score"] <= 100
    # 用神为候选（中和+正官格 → 印星/比劫/食伤）中得分最高者
    candidates = {"木", "火", "土"}
    assert ys["yong"]["element"] in candidates
    assert ys["yong"]["score"] == max(ys[r]["score"] for r in roles if ys[r]["element"] in candidates)
    # 喜神为生用神者（若在候选中），否则第二候选
    assert ys["xi"]["element"] != ys["yong"]["element"]
    # 忌神不在候选中
    assert ys["ji"]["element"] not in candidates
    # 仇神为生忌神者（五行相生：仇神生忌神）
    from bazi_mcp.constants import SHENG, SHENG_ME

    assert SHENG[ys["chou"]["element"]] == ys["ji"]["element"]
    assert SHENG[ys["xi"]["element"]] == ys["yong"]["element"]
    assert ys["xian"]["element"] == SHENG[ys["ji"]["element"]]
    assert ys["xian"]["element"] != ys["chou"]["element"]
    assert SHENG_ME[ys["ji"]["element"]] == ys["chou"]["element"]


def test_yong_shen_method_confidence(baseline_strength):
    assert baseline_strength["method"] == "扶抑法(默认权重)+调候"
    assert 0.5 <= baseline_strength["confidence"] <= 0.9
    assert 0.5 <= baseline_strength["pattern"]["confidence"] <= 0.9


def test_yong_shen_follows_special(baseline_chart):
    ds = {"verdict": "身弱", "special": "专旺", "special_name": "炎上格"}
    chart = synthetic_chart("丙", [("甲", "寅"), ("丙", "午"), ("丙", "戌"), ("甲", "午")])
    pattern = {"name": "炎上格"}
    th = tiaohou(chart)
    ys = yong_shen(chart, ds, pattern, th)
    assert ys["yong"]["element"] in {"火", "土"}
    assert ys["xi"]["element"] != ys["yong"]["element"]


def test_explain_and_build_strength(baseline_params, baseline_birth, baseline_chart, baseline_strength):
    reasons = baseline_strength["reasons"]
    assert len(reasons) >= 6
    joined = "\n".join(reasons)
    for prefix in ("【旺衰】", "【格局】", "【调候】", "【喜用】"):
        assert prefix in joined
    assert "得令" in joined and "得地" in joined and "得势" in joined

    # explain 可直接作用于结果字典
    lines = explain(baseline_strength)
    assert lines and all(isinstance(x, str) and x for x in lines)

    no_reasons = build_strength(baseline_params, baseline_birth, baseline_chart, include_reasons=False)
    assert no_reasons["reasons"] == []
    assert no_reasons["verdict"] == baseline_strength["verdict"]
    assert no_reasons["yong_shen"] == baseline_strength["yong_shen"]
    assert "input" in baseline_strength and "meta" not in baseline_strength
