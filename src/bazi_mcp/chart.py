"""F05–F10：命盘层（四柱、柱级细节、五行统计、干支关系、神煞、胎元命宫身宫）。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Any

from .constants import (
    BANHE_PAIRS,
    DIZHI,
    GAN_CHONG_PAIRS,
    GAN_WUHE_PAIRS,
    GAN_WUXING,
    GAN_YINYANG,
    HIDE_GAN,
    HUAGAI,
    JIANGXING,
    JIESHA,
    KUIGANG,
    LUSHEN,
    PILLAR_CN,
    PILLAR_KEYS,
    SANHE_GROUPS,
    SANHUI_GROUPS,
    SHENSHA_ORDER,
    TAOHUA,
    TIANDE_GUIREN,
    TIANYI_GUIREN,
    WANGSHEN,
    WENCHANG_GUIREN,
    YANGREN,
    YIMA,
    YUEDE_GUIREN,
    ZHI_LIUCHONG,
    ZHI_LIUHAI,
    ZHI_LIUHE,
    ZHI_SANHE_ELEMENT,
    ZHI_WUXING,
    ZHI_XING,
    ZIXING_ZHI,
    di_shi_for,
    nayin_for,
    ten_god,
    wuxing_relation,
    xun_kong_for,
)
from .schemas import BirthInfo, BirthInput, Pillar, Relation, StrengthConfig
from .time_utils import input_summary

_CAP = {"year": "Year", "month": "Month", "day": "Day", "time": "Time"}


# ---------------------------------------------------------------------------
# F06 pillar_detail
# ---------------------------------------------------------------------------


def pillar_detail(
    gan: str,
    zhi: str,
    day_gan: str,
    *,
    is_day_pillar: bool = False,
    nayin: str | None = None,
    di_shi: str | None = None,
    xun_kong: str | None = None,
) -> Pillar:
    """F06 柱级细节：五行、阴阳、藏干、天干十神、地支十神、纳音、十二长生、空亡。"""
    hidden = list(HIDE_GAN[zhi])
    return Pillar(
        gan=gan,
        zhi=zhi,
        gan_zhi=gan + zhi,
        gan_wuxing=GAN_WUXING[gan],
        zhi_wuxing=ZHI_WUXING[zhi],
        gan_yinyang=GAN_YINYANG[gan],
        hidden_gan=hidden,
        hidden_wuxing=[GAN_WUXING[h] for h in hidden],
        gan_ten_god="日主" if is_day_pillar else ten_god(day_gan, gan),
        zhi_ten_gods=[ten_god(day_gan, h) for h in hidden],
        wuxing=GAN_WUXING[gan] + ZHI_WUXING[zhi],
        nayin=nayin if nayin else nayin_for(gan, zhi),
        di_shi=di_shi if di_shi else di_shi_for(day_gan, zhi),
        xun_kong=xun_kong if xun_kong else xun_kong_for(gan, zhi),
    )


# ---------------------------------------------------------------------------
# F05 build_four_pillars
# ---------------------------------------------------------------------------


def build_four_pillars(birth: BirthInfo) -> dict[str, Any]:
    """F05 取四柱干支、日干与四柱 EightChar 实例，并生成逐柱细节。"""
    ec = birth.ec
    day_gan = ec.getDayGan()
    pillars: dict[str, dict[str, Any]] = {}
    for key in PILLAR_KEYS:
        cap = _CAP[key]
        gan = getattr(ec, f"get{cap}Gan")()
        zhi = getattr(ec, f"get{cap}Zhi")()
        detail = pillar_detail(
            gan,
            zhi,
            day_gan,
            is_day_pillar=(key == "day"),
            nayin=getattr(ec, f"get{cap}NaYin")(),
            di_shi=getattr(ec, f"get{cap}DiShi")(),
            xun_kong=getattr(ec, f"get{cap}XunKong")(),
        )
        pillars[key] = detail.model_dump(mode="json")

    return {
        "ec": ec,
        "pillars": pillars,
        "four_pillars": {key: pillars[key]["gan_zhi"] for key in PILLAR_KEYS},
        "day_gan": day_gan,
        "day_zhi": ec.getDayZhi(),
        "year_gan": ec.getYearGan(),
        "year_zhi": ec.getYearZhi(),
        "month_gan": ec.getMonthGan(),
        "month_zhi": ec.getMonthZhi(),
        "time_gan": ec.getTimeGan(),
        "time_zhi": ec.getTimeZhi(),
    }


# ---------------------------------------------------------------------------
# F07 wuxing_stat
# ---------------------------------------------------------------------------


def _iter_pillars(pillars: Any) -> list[tuple[str, dict[str, Any]]]:
    """把 pillars 统一成 [(year, {...}), ...] 列表（支持 dict 与 list）。"""
    out: list[tuple[str, dict[str, Any]]] = []
    if isinstance(pillars, dict) and all(k in pillars for k in PILLAR_KEYS) and "gan" not in pillars:
        for key in PILLAR_KEYS:
            p = pillars[key]
            out.append((key, p.model_dump() if hasattr(p, "model_dump") else dict(p)))
    elif isinstance(pillars, list):
        for idx, p in enumerate(pillars):
            key = PILLAR_KEYS[idx] if idx < len(PILLAR_KEYS) else f"p{idx}"
            out.append((key, p.model_dump() if hasattr(p, "model_dump") else dict(p)))
    else:
        raise ValueError("pillars 格式不支持")
    return out


def wuxing_stat(pillars: Any, config: StrengthConfig | None = None) -> dict[str, Any]:
    """F07 五行个数 + 加权力量与占比（百分制归一化）。"""
    cfg = config or StrengthConfig()
    items = _iter_pillars(pillars)

    count: Counter[str] = Counter()
    raw: Counter[str] = Counter()

    for key, p in items:
        gan, zhi = p["gan"], p["zhi"]
        gan_wx = GAN_WUXING[gan]
        count[gan_wx] += 1
        raw[gan_wx] += cfg.gan_weight

        hidden = HIDE_GAN[zhi]
        for h in hidden:
            count[GAN_WUXING[h]] += 1

        if key == "month":
            mult = cfg.month_branch_multiplier
        elif key == "day":
            mult = cfg.day_branch_multiplier
        else:
            mult = 1.0
        for i, h in enumerate(hidden):
            weight = cfg.hidden_weights[i] if i < len(cfg.hidden_weights) else cfg.hidden_weights[-1]
            raw[GAN_WUXING[h]] += weight * mult

    total = sum(raw.values())
    wuxing_order = ["木", "火", "土", "金", "水"]
    wuxing_count = {el: int(count.get(el, 0)) for el in wuxing_order}
    wuxing_score: dict[str, dict[str, float]] = {}
    for el in wuxing_order:
        s = raw.get(el, 0.0)
        wuxing_score[el] = {
            "score": round(s, 1),
            "percent": round(s / total * 100.0, 1) if total else 0.0,
        }
    return {"wuxing_count": wuxing_count, "wuxing_score": wuxing_score, "total_score": round(total, 1)}


# ---------------------------------------------------------------------------
# F08 ganzhi_relations
# ---------------------------------------------------------------------------

_TYPE_PRIORITY = {
    "天干五合": 0,
    "天干相冲": 1,
    "三合": 2,
    "半合": 3,
    "三会": 4,
    "半会": 5,
    "六合": 6,
    "六冲": 7,
    "六害": 8,
    "相刑": 9,
    "自刑": 10,
}


def _rel(
    rel_type: str, ganzhi: list[str], pillars: list[str], element: str | None = None, subtype: str | None = None
) -> Relation:
    return Relation(type=rel_type, ganzhi=ganzhi, pillars=pillars, element=element, subtype=subtype)


def ganzhi_relations(pillars: Any) -> list[Relation]:
    """F08 天干五合/相冲，地支六合/三合/三会/六冲/六害/相刑（含半合、自刑）。"""
    items = _iter_pillars(pillars)
    gans = [p["gan"] for _, p in items]
    zhis = [p["zhi"] for _, p in items]

    found: list[tuple[tuple[int, ...], int, int, Relation]] = []
    seq = 0

    def add(indices: tuple[int, ...], rel: Relation) -> None:
        nonlocal seq
        seq += 1
        found.append((indices, _TYPE_PRIORITY.get(rel.type, 99), seq, rel))

    # 天干两两
    for i, j in combinations(range(len(items)), 2):
        pair = frozenset((gans[i], gans[j]))
        pos = [f"{PILLAR_CN[items[i][0]]}干", f"{PILLAR_CN[items[j][0]]}干"]
        if pair in GAN_WUHE_PAIRS and gans[i] != gans[j]:
            add((i, j), _rel("天干五合", [gans[i], gans[j]], pos, GAN_WUHE_PAIRS[pair]))
        elif pair in GAN_CHONG_PAIRS and gans[i] != gans[j]:
            add((i, j), _rel("天干相冲", [gans[i], gans[j]], pos))

    # 地支两两
    for i, j in combinations(range(len(items)), 2):
        zi, zj = zhis[i], zhis[j]
        pair = frozenset((zi, zj))
        pos = [f"{PILLAR_CN[items[i][0]]}支", f"{PILLAR_CN[items[j][0]]}支"]
        if zi != zj and pair in ZHI_LIUHE:
            add((i, j), _rel("六合", [zi, zj], pos, ZHI_LIUHE[pair]))
        if zi != zj and pair in ZHI_LIUCHONG:
            add((i, j), _rel("六冲", [zi, zj], pos))
        if zi != zj and pair in ZHI_LIUHAI:
            add((i, j), _rel("六害", [zi, zj], pos))
        if zi != zj and pair in ZHI_XING:
            add((i, j), _rel("相刑", [zi, zj], pos, None, ZHI_XING[pair]))
        if zi == zj and zi in ZIXING_ZHI:
            add((i, j), _rel("自刑", [zi, zj], pos, None, "自刑"))

    # 三合 / 三会（三支齐全）
    full_sanhe: set[tuple[int, int, int]] = set()
    full_sanhui: set[tuple[int, int, int]] = set()
    for combo in combinations(range(len(items)), 3):
        zset = {zhis[k] for k in combo}
        if len(zset) < 3:
            continue
        pos = [f"{PILLAR_CN[items[k][0]]}支" for k in combo]
        ganzhi = [zhis[k] for k in combo]
        for trio, el in SANHE_GROUPS:
            if zset == set(trio):
                full_sanhe.add(combo)
                add(combo, _rel("三合", ganzhi, pos, el))
        for trio, el in SANHUI_GROUPS:
            if zset == set(trio):
                full_sanhui.add(combo)
                add(combo, _rel("三会", ganzhi, pos, el))

    # 半合 / 半会（两支；若已构成完整三合/三会则不再重复）
    for i, j in combinations(range(len(items)), 2):
        zi, zj = zhis[i], zhis[j]
        if zi == zj:
            continue
        pos = [f"{PILLAR_CN[items[i][0]]}支", f"{PILLAR_CN[items[j][0]]}支"]
        pair = frozenset((zi, zj))
        in_full_sanhe = any(i in combo and j in combo for combo in full_sanhe)
        if not in_full_sanhe and pair in BANHE_PAIRS:
            add((i, j), _rel("半合", [zi, zj], pos, BANHE_PAIRS[pair]))
        in_full_sanhui = any(i in combo and j in combo for combo in full_sanhui)
        if not in_full_sanhui:
            for trio, el in SANHUI_GROUPS:
                if zi in trio and zj in trio:
                    add((i, j), _rel("半会", [zi, zj], pos, el))
                    break

    # 去重 + 固定顺序
    seen: set[tuple[str, tuple[str, ...], tuple[str, ...]]] = set()
    result: list[Relation] = []
    for _, _, _, rel in sorted(found, key=lambda x: (x[0], x[1], x[2])):
        key = (rel.type, tuple(rel.ganzhi), tuple(rel.pillars))
        if key in seen:
            continue
        seen.add(key)
        result.append(rel)
    return result


# ---------------------------------------------------------------------------
# F09 shensha
# ---------------------------------------------------------------------------


def shensha(chart: dict[str, Any], enabled: bool = True) -> list[dict[str, Any]]:
    """F09 自建神煞表查询：返回名称、落点柱位、起例依据（同名合并）。"""
    if not enabled:
        return []

    items = _iter_pillars(chart["pillars"])
    gans = {key: p["gan"] for key, p in items}
    zhis = {key: p["zhi"] for key, p in items}
    day_gan = chart.get("day_gan", gans["day"])
    year_gan = chart.get("year_gan", gans["year"])
    year_zhi = chart.get("year_zhi", zhis["year"])
    month_zhi = chart.get("month_zhi", zhis["month"])
    day_zhi = chart.get("day_zhi", zhis["day"])

    hits: dict[str, dict[str, list[str]]] = {}

    def add(name: str, pillar: str, based_on: str) -> None:
        entry = hits.setdefault(name, {"pillars": [], "based_on": []})
        if pillar not in entry["pillars"]:
            entry["pillars"].append(pillar)
        if based_on not in entry["based_on"]:
            entry["based_on"].append(based_on)

    branch_bases = [("日干", day_gan), ("年干", year_gan)]

    # 天乙贵人（日干、年干）
    for base_label, base_gan in branch_bases:
        for target in TIANYI_GUIREN[base_gan]:
            for key in PILLAR_KEYS:
                if zhis[key] == target:
                    add("天乙贵人", f"{PILLAR_CN[key]}支", base_label)

    # 文昌贵人（日干、年干）
    for base_label, base_gan in branch_bases:
        target = WENCHANG_GUIREN[base_gan]
        for key in PILLAR_KEYS:
            if zhis[key] == target:
                add("文昌贵人", f"{PILLAR_CN[key]}支", base_label)

    # 禄神（日干）
    target = LUSHEN[day_gan]
    for key in PILLAR_KEYS:
        if zhis[key] == target:
            add("禄神", f"{PILLAR_CN[key]}支", "日干")

    # 羊刃（日干，仅阳干）
    if day_gan in YANGREN:
        target = YANGREN[day_gan]
        for key in PILLAR_KEYS:
            if zhis[key] == target:
                add("羊刃", f"{PILLAR_CN[key]}支", "日干")

    # 年支/日支起例的六类神煞
    sanhe_bases = [("年支", year_zhi), ("日支", day_zhi)]
    for name, table in (
        ("桃花", TAOHUA),
        ("驿马", YIMA),
        ("华盖", HUAGAI),
        ("将星", JIANGXING),
        ("劫煞", JIESHA),
        ("亡神", WANGSHEN),
    ):
        for base_label, base_zhi in sanhe_bases:
            target = table[ZHI_SANHE_ELEMENT[base_zhi]]
            for key in PILLAR_KEYS:
                if zhis[key] == target:
                    add(name, f"{PILLAR_CN[key]}支", base_label)

    # 魁罡（日柱）
    if gans["day"] + zhis["day"] in KUIGANG:
        add("魁罡", "日柱", "日柱")

    # 天德贵人（月支，可落在天干或地支）
    tian_de = TIANDE_GUIREN[month_zhi]
    if tian_de in DIZHI:
        for key in PILLAR_KEYS:
            if zhis[key] == tian_de:
                add("天德贵人", f"{PILLAR_CN[key]}支", "月支")
    for key in PILLAR_KEYS:
        if gans[key] == tian_de:
            add("天德贵人", f"{PILLAR_CN[key]}干", "月支")

    # 月德贵人（月支，落在天干）
    yue_de = YUEDE_GUIREN[month_zhi]
    for key in PILLAR_KEYS:
        if gans[key] == yue_de:
            add("月德贵人", f"{PILLAR_CN[key]}干", "月支")

    # 空亡（日柱旬空落在年支/月支/时支）
    kong = xun_kong_for(gans["day"], zhis["day"])
    for key in ("year", "month", "time"):
        if zhis[key] in kong:
            add("空亡", f"{PILLAR_CN[key]}支", "日柱旬空")

    result: list[dict[str, Any]] = []
    for name in SHENSHA_ORDER:
        if name in hits:
            result.append(
                {
                    "name": name,
                    "pillars": hits[name]["pillars"],
                    "based_on": "、".join(hits[name]["based_on"]),
                }
            )
    return result


# ---------------------------------------------------------------------------
# F10 chart_extras
# ---------------------------------------------------------------------------


def chart_extras(ec: Any) -> dict[str, Any]:
    """F10 胎元、胎息、命宫、身宫及纳音。"""
    return {
        "tai_yuan": ec.getTaiYuan(),
        "tai_xi": ec.getTaiXi(),
        "ming_gong": ec.getMingGong(),
        "shen_gong": ec.getShenGong(),
        "nayin": {
            "tai_yuan": ec.getTaiYuanNaYin(),
            "tai_xi": ec.getTaiXiNaYin(),
            "ming_gong": ec.getMingGongNaYin(),
            "shen_gong": ec.getShenGongNaYin(),
        },
    }


# ---------------------------------------------------------------------------
# 组合：完整排盘结果（T1 使用）
# ---------------------------------------------------------------------------


def ensure_chart_context(chart: dict[str, Any]) -> dict[str, Any]:
    """补齐内部计算需要的四柱干支上下文（day_gan/month_zhi 等），不改动公开输出。"""
    if "day_gan" in chart and "month_zhi" in chart:
        return chart
    out = dict(chart)
    pillars = out["pillars"]
    dm = out.get("day_master") or {}
    out["day_gan"] = dm.get("gan") or pillars["day"]["gan"]
    out["day_zhi"] = pillars["day"]["zhi"]
    out["year_gan"] = pillars["year"]["gan"]
    out["year_zhi"] = pillars["year"]["zhi"]
    out["month_gan"] = pillars["month"]["gan"]
    out["month_zhi"] = pillars["month"]["zhi"]
    out["time_gan"] = pillars["time"]["gan"]
    out["time_zhi"] = pillars["time"]["zhi"]
    return out


def build_chart(params: BirthInput, birth: BirthInfo, include_shensha: bool = True) -> dict[str, Any]:
    """聚合 F05–F10，输出 CartResult 结构的 dict。"""
    core = build_four_pillars(birth)
    day_gan = core["day_gan"]
    relations = [r.model_dump(mode="json") for r in ganzhi_relations(core["pillars"])]
    return {
        "input": input_summary(birth),
        "day_master": {
            "gan": day_gan,
            "wuxing": GAN_WUXING[day_gan],
            "yinyang": GAN_YINYANG[day_gan],
        },
        "four_pillars": core["four_pillars"],
        "pillars": core["pillars"],
        "relations": relations,
        "extras": chart_extras(birth.ec),
        "shensha": shensha(core, include_shensha),
        "jieqi": birth.jieqi,
    }


def day_master_element(day_gan: str) -> str:
    return GAN_WUXING[day_gan]


def day_master_relation(day_gan: str, other_wx: str) -> str:
    return wuxing_relation(GAN_WUXING[day_gan], other_wx)
