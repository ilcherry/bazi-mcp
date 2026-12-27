"""test_transit.py：F16–F23 起运/大运/小运/流年/流月/流日/岁运。"""

from __future__ import annotations

import pytest
from conftest import make_chart
from lunar_python import Solar

from bazi_mcp.strength import build_strength
from bazi_mcp.transit import (
    build_dayun_result,
    compute_effect,
    dayun_list,
    liunian_list,
    liuri_list,
    liuyue_list,
    resolve_transit_target,
    start_yun,
    transit_relation,
    transit_relations,
    xiaoyun_list,
)

# ---------------------------------------------------------------------------
# F16 start_yun
# ---------------------------------------------------------------------------


def test_start_yun_baseline(baseline_birth):
    start = start_yun(baseline_birth.ec, "male", 1)
    assert start["direction"] == "逆行"  # 己巳 阴年 + 男 → 逆行
    assert start["start_desc"] == "8年3月10天"
    assert start["start_solar"] == "1998-04-11"
    assert start["start_age"] == 9


def test_start_yun_female_forward(baseline_birth):
    start = start_yun(baseline_birth.ec, "female", 1)
    assert start["direction"] == "顺行"  # 阴年 + 女 → 顺行
    assert start["start_desc"] == "1年6月10天"
    assert start["start_solar"] == "1991-07-11"
    assert start["start_age"] == 2


def test_start_yun_sect2_minute_precision(baseline_birth):
    start2 = start_yun(baseline_birth.ec, "male", 2)
    assert start2["direction"] == "逆行"
    assert start2["start_desc"] == "8年3月15天"
    assert start2["start_solar"] == "1998-04-17"


# ---------------------------------------------------------------------------
# F17 dayun_list / F18 xiaoyun_list
# ---------------------------------------------------------------------------


def test_dayun_list_baseline(baseline_birth, baseline_chart, baseline_strength):
    items = dayun_list(baseline_birth.ec, "male", baseline_chart, baseline_strength, count=8)
    assert len(items) == 8
    first = items[0]
    assert first["gan_zhi"] == "乙亥"
    assert first["ten_god"] == "正印"
    assert first["start_age"] == 9 and first["end_age"] == 18
    assert first["start_year"] == 1998 and first["end_year"] == 2007
    assert first["xun_kong"] == "申酉"
    assert isinstance(first["relation_to_chart"], list)
    assert set(first["favorability"].keys()) == {"score", "label"}
    # 跳过 DaYun[0]：所有大运干支非空
    assert all(it["gan_zhi"] and len(it["gan_zhi"]) == 2 for it in items)
    assert [it["gan_zhi"] for it in items[:3]] == ["乙亥", "甲戌", "癸酉"]

    three = dayun_list(baseline_birth.ec, "male", baseline_chart, baseline_strength, count=3)
    assert len(three) == 3


def test_xiaoyun_list_baseline(baseline_birth, baseline_chart, baseline_strength):
    items = xiaoyun_list(baseline_birth.ec, "male", baseline_chart, baseline_strength)
    assert len(items) == 8  # 起运前 1–8 岁
    assert [(x["age"], x["year"], x["gan_zhi"]) for x in items[:4]] == [
        (1, 1990, "辛卯"),
        (2, 1991, "庚寅"),
        (3, 1992, "己丑"),
        (4, 1993, "戊子"),
    ]
    assert items[0]["ten_god"] == "正财"
    assert "favorability" in items[0]


def test_build_dayun_result(baseline_birth, baseline_chart, baseline_strength):
    result = build_dayun_result(baseline_birth, baseline_chart, baseline_strength, count=8, include_xiaoyun=True)
    assert result["direction"] == "逆行"
    assert result["start"]["start_desc"] == "8年3月10天"
    assert result["start"]["start_solar"] == "1998-04-11"
    assert result["start"]["start_age"] == 9
    assert len(result["dayun"]) == 8
    assert len(result["xiaoyun"]) == 8
    no_xiaoyun = build_dayun_result(baseline_birth, baseline_chart, baseline_strength, include_xiaoyun=False)
    assert no_xiaoyun["xiaoyun"] == []


# ---------------------------------------------------------------------------
# F19 liunian_list
# ---------------------------------------------------------------------------


def test_liunian_list_basic(baseline_birth, baseline_chart, baseline_strength):
    items = liunian_list(baseline_birth, baseline_chart, baseline_strength, 2026, 2028)
    assert [(it["year"], it["gan_zhi"]) for it in items] == [
        (2026, "丙午"),
        (2027, "丁未"),
        (2028, "戊申"),
    ]
    assert [it["age"] for it in items] == [37, 38, 39]
    assert items[0]["ten_god"] == "比肩"
    assert items[1]["ten_god"] == "劫财"
    assert items[2]["ten_god"] == "食神"
    for it in items:
        assert isinstance(it["relations_to_natal"], list)
        assert set(it["favorability"].keys()) == {"score", "label"}
        assert it["da_yun_gan_zhi"] is not None


def test_liunian_fallback_outside_dayun_range(baseline_birth, baseline_chart, baseline_strength):
    items = liunian_list(baseline_birth, baseline_chart, baseline_strength, 2090, 2092)
    for it in items:
        expected = Solar.fromYmd(it["year"], 7, 1).getLunar().getYearInGanZhiExact()
        assert it["gan_zhi"] == expected
        assert it["age"] == it["year"] - 1990 + 1
        assert it["da_yun_gan_zhi"] is None


def test_liunian_range_validation(baseline_birth, baseline_chart, baseline_strength):
    with pytest.raises(ValueError, match="流年区间不能超过 50 年"):
        liunian_list(baseline_birth, baseline_chart, baseline_strength, 2000, 2050)
    with pytest.raises(ValueError, match="year_from 不能大于 year_to"):
        liunian_list(baseline_birth, baseline_chart, baseline_strength, 2030, 2020)


# ---------------------------------------------------------------------------
# F20 liuyue_list
# ---------------------------------------------------------------------------


def test_liuyue_list(baseline_chart, baseline_strength):
    items = liuyue_list(baseline_chart, baseline_strength, 2027)
    assert len(items) == 12
    assert [it["index"] for it in items] == list(range(1, 13))
    assert items[0]["month_cn"] == "正月"
    assert items[-1]["month_cn"] == "腊月"
    assert [it["gan_zhi"] for it in items] == [
        "壬寅",
        "癸卯",
        "甲辰",
        "乙巳",
        "丙午",
        "丁未",
        "戊申",
        "己酉",
        "庚戌",
        "辛亥",
        "壬子",
        "癸丑",
    ]
    assert items[0]["jieqi_start"] == "2027-02-04 09:46"
    assert items[0]["jieqi_end"] == "2027-03-06 03:39"
    assert items[-1]["jieqi_start"] == "2028-01-06 03:54"
    assert items[-1]["jieqi_end"] == "2028-02-04 15:31"
    assert items[0]["ten_god"] == "七杀"
    assert set(items[0]["favorability"].keys()) == {"score", "label"}


def test_liuyue_matches_library_liunian_liuyue(baseline_birth, baseline_chart, baseline_strength):
    # 2026 年流月干支与 lunar-python LiuNian.getLiuYue() 完全一致
    items = liuyue_list(baseline_chart, baseline_strength, 2026)
    yun = baseline_birth.ec.getYun(1, 1)
    lib_gz = None
    for dy in yun.getDaYun():
        for ln in dy.getLiuNian():
            if ln.getYear() == 2026:
                lib_gz = [ly.getGanZhi() for ly in ln.getLiuYue()]
    assert lib_gz is not None
    assert [it["gan_zhi"] for it in items] == lib_gz


# ---------------------------------------------------------------------------
# F21 liuri_list
# ---------------------------------------------------------------------------


def test_liuri_single_day(baseline_chart, baseline_strength):
    items = liuri_list(baseline_chart, baseline_strength, "2026-12-27")
    assert len(items) == 1
    assert items[0]["date"] == "2026-12-27"
    assert items[0]["gan_zhi"] == "乙亥"
    assert items[0]["ten_god"] == "正印"
    assert set(items[0]["favorability"].keys()) == {"score", "label"}


def test_liuri_range(baseline_chart, baseline_strength):
    items = liuri_list(baseline_chart, baseline_strength, "2026-12-27", "2026-12-29")
    assert [it["date"] for it in items] == ["2026-12-27", "2026-12-28", "2026-12-29"]
    assert items[0]["gan_zhi"] == "乙亥"
    with pytest.raises(ValueError, match="流日区间不能超过 31 天"):
        liuri_list(baseline_chart, baseline_strength, "2026-12-01", "2027-01-01")
    with pytest.raises(ValueError, match="date_from 不能晚于 date_to"):
        liuri_list(baseline_chart, baseline_strength, "2026-12-29", "2026-12-27")


# ---------------------------------------------------------------------------
# F22 resolve_transit_target
# ---------------------------------------------------------------------------


def test_resolve_target_year(baseline_birth):
    t = resolve_transit_target("2027", baseline_birth)
    assert t["level"] == "liunian"
    assert t["label"] == "2027年"
    assert t["gan_zhi"] == "丁未"


def test_resolve_target_month(baseline_birth):
    t = resolve_transit_target("2027-03", baseline_birth)
    assert t["level"] == "liuyue"
    assert t["label"] == "2027年3月"
    assert t["gan_zhi"] == "癸卯"
    # 1 月 15 日仍在立春前，为上一年的丑月
    t1 = resolve_transit_target("2027-01", baseline_birth)
    assert t1["gan_zhi"] == "辛丑"


def test_resolve_target_date(baseline_birth):
    t = resolve_transit_target("2027-03-15", baseline_birth)
    assert t["level"] == "liuri"
    assert t["label"] == "2027-03-15"
    assert t["gan_zhi"] == "癸巳"


def test_resolve_target_ganzhi(baseline_birth):
    t = resolve_transit_target("丁未", baseline_birth)
    assert t == {"level": "ganzhi", "label": "丁未", "gan_zhi": "丁未"}


def test_resolve_target_dayun(baseline_birth):
    t = resolve_transit_target("癸酉运", baseline_birth)
    assert t["level"] == "dayun"
    assert t["label"] == "癸酉运"
    assert t["gan_zhi"] == "癸酉"
    assert t["dayun_info"] == {"start_age": 29, "end_age": 38, "start_year": 2018, "end_year": 2027}

    t2 = resolve_transit_target("丙午运", baseline_birth)
    assert t2["level"] == "dayun" and "dayun_info" not in t2


@pytest.mark.parametrize("bad", ["abc", "2027-13", "2027/03", "甲丑", "1899", "2027-02-30", ""])
def test_resolve_target_invalid(baseline_birth, bad):
    with pytest.raises(ValueError):
        resolve_transit_target(bad, baseline_birth)


# ---------------------------------------------------------------------------
# F23 transit_relation / transit_relations / compute_effect
# ---------------------------------------------------------------------------


def test_transit_relations_baseline(baseline_chart):
    rels = transit_relations("丁", "未", baseline_chart["pillars"])
    types = {(r["type"], r["with"]) for r in rels}
    assert ("天干五合", "时干") in types  # 丁壬合
    assert ("六害", "月支") in types  # 未子害
    assert ("半会", "年支") in types  # 巳未半会火


def test_transit_relation_full(baseline_chart, baseline_strength):
    target = {"level": "liunian", "label": "2027年", "gan_zhi": "丁未"}
    res = transit_relation(target, baseline_chart, baseline_strength)
    assert res["target"] == {"level": "liunian", "label": "2027年", "gan_zhi": "丁未"}
    assert res["ten_god"]["gan"] == "劫财"
    assert res["ten_god"]["hidden_gan"] == ["己", "丁", "乙"]
    assert res["ten_god"]["zhi_ten_gods"] == ["伤官", "劫财", "正印"]
    assert isinstance(res["relations"], list) and res["relations"]
    effect = res["effect"]
    assert -8 <= effect["score"] <= 8
    assert effect["label"] in {"吉", "偏吉", "平", "偏凶", "凶"}
    assert effect["items"]
    for item in effect["items"]:
        assert isinstance(item["reason"], str) and item["reason"]
        assert isinstance(item["delta"], (int, float))
    assert effect["score"] == pytest.approx(sum(i["delta"] for i in effect["items"]), abs=0.01)


def test_compute_effect_chong_day_branch(baseline_chart, baseline_strength):
    effect = compute_effect("甲", "申", baseline_chart, baseline_strength)
    reasons = "；".join(i["reason"] for i in effect["items"])
    assert "冲原局日支寅" in reasons
    assert any(i["reason"] == "运支申冲原局日支寅" and i["delta"] == -1.0 for i in effect["items"])


def test_compute_effect_he_day_or_month_branch(baseline_chart, baseline_strength):
    # 运支丑 六合 月支子 → +1；运支亥 六合 日支寅 → +1
    e1 = compute_effect("甲", "丑", baseline_chart, baseline_strength)
    assert any(i["reason"] == "运支丑合原局月支子" and i["delta"] == 1.0 for i in e1["items"])
    e2 = compute_effect("甲", "亥", baseline_chart, baseline_strength)
    assert any(i["reason"] == "运支亥合原局日支寅" and i["delta"] == 1.0 for i in e2["items"])


def test_compute_effect_label_mapping(baseline_chart, baseline_strength):
    from bazi_mcp.transit import _score_to_label

    assert _score_to_label(3.0) == "吉"
    assert _score_to_label(2.0) == "偏吉"
    assert _score_to_label(1.0) == "偏吉"
    assert _score_to_label(0.0) == "平"
    assert _score_to_label(-1.0) == "偏凶"
    assert _score_to_label(-2.0) == "偏凶"
    assert _score_to_label(-3.0) == "凶"


def test_transit_relation_with_dayun_target(baseline_chart, baseline_strength, baseline_birth):
    resolved = resolve_transit_target("癸酉运", baseline_birth)
    res = transit_relation(resolved, baseline_chart, baseline_strength)
    assert res["target"]["level"] == "dayun"
    assert res["target"]["dayun_info"]["start_year"] == 2018


def test_liunian_consistency_with_dayun(baseline_birth, baseline_chart, baseline_strength):
    # 2020 年落在癸酉大运（2018–2027），流年庚子
    params, birth, chart = make_chart(1990, 1, 1, 8, 30)
    strength = build_strength(params, birth, chart)
    items = liunian_list(birth, chart, strength, 2020, 2020)
    assert items[0]["gan_zhi"] == "庚子"
    assert items[0]["da_yun_gan_zhi"] == "癸酉"
