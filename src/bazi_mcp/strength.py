"""F11–F15：旺衰、调候、格局、喜用神与解释。

所有阈值与权重均为默认启发式，输出必须带 method / reasons / confidence。
"""

from __future__ import annotations

from typing import Any

from .chart import _iter_pillars, ensure_chart_context, ganzhi_relations, wuxing_stat
from .constants import (
    DE_DI_CAP,
    DE_DI_TABLE,
    DE_LING_TABLE,
    DE_SHI_CAP,
    DE_SHI_TABLE,
    GAN_WUXING,
    HIDE_GAN,
    KE,
    KE_ME,
    METHOD_DEFAULT,
    PILLAR_CN,
    RELATION_STAGE,
    SHENG,
    SHENG_ME,
    STAR_TEN_GODS,
    TIAOHOU_TABLE,
    VERDICT_BOUNDARIES,
    VERDICT_THRESHOLDS,
    WUXING_ORDER,
    ZHI_WUXING,
    ZHUANWANG_NAMES,
    star_category,
    ten_god,
    wuxing_relation,
)
from .schemas import BirthInfo, StrengthConfig
from .time_utils import input_summary

_GE_NAMES: dict[str, str] = {
    "正官": "正官格",
    "七杀": "七杀格",
    "正财": "正财格",
    "偏财": "偏财格",
    "正印": "正印格",
    "偏印": "偏印格",
    "食神": "食神格",
    "伤官": "伤官格",
}
_VERB_PHRASES: dict[str, str] = {
    "同我": "同于日主",
    "生我": "生日主",
    "我生": "泄日主",
    "我克": "耗日主",
    "克我": "克日主",
}


def _pillars_of(chart: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    return _iter_pillars(chart["pillars"])


def _month_zhi_of(chart: dict[str, Any]) -> str:
    if chart.get("month_zhi"):
        return chart["month_zhi"]
    for key, p in _pillars_of(chart):
        if key == "month":
            return p["zhi"]
    raise ValueError("chart 缺少月支")


# ---------------------------------------------------------------------------
# F11 daymaster_strength
# ---------------------------------------------------------------------------


def daymaster_strength(
    chart: dict[str, Any],
    wuxing_stat_result: dict[str, Any],
    config: StrengthConfig | None = None,
) -> dict[str, Any]:
    """F11 得令/得地/得势打分 -> 旺衰分级；从格/专旺复核。"""
    chart = ensure_chart_context(chart)
    cfg = config or StrengthConfig()
    items = _pillars_of(chart)
    pillar_map = dict(items)
    day_gan = chart["day_gan"]
    day_wx = GAN_WUXING[day_gan]
    month_zhi = _month_zhi_of(chart)

    # (1) 得令
    month_hidden = HIDE_GAN[month_zhi]
    benqi = month_hidden[0]
    benqi_wx = GAN_WUXING[benqi]
    rel = wuxing_relation(day_wx, benqi_wx)
    de_ling_score = DE_LING_TABLE[rel]
    stage = RELATION_STAGE[rel]
    target_desc = "" if rel == "同我" else day_gan + day_wx
    de_ling_detail = (
        f"月支{month_zhi}{ZHI_WUXING[month_zhi]}本气{benqi}{benqi_wx}，{_VERB_PHRASES[rel]}{target_desc} → {stage}"
    )

    # (2) 得地
    de_di_raw = 0
    de_di_parts: list[str] = []
    for key, p in items:
        for i, h in enumerate(HIDE_GAN[p["zhi"]]):
            hwx = GAN_WUXING[h]
            hrel = wuxing_relation(day_wx, hwx)
            cat = "比劫" if hrel == "同我" else "印" if hrel == "生我" else None
            if cat is None:
                continue
            pts = DE_DI_TABLE[i][cat]
            de_di_raw += pts
            de_di_parts.append(f"{PILLAR_CN[key]}支{p['zhi']}藏{h}{hwx}{cat}(+{pts})")
    de_di_score = min(de_di_raw, DE_DI_CAP)
    if de_di_parts:
        de_di_detail = "；".join(de_di_parts) + f"；合计 {de_di_raw} 分"
    else:
        de_di_detail = "四支藏干无比劫或印星，不得地，合计 0 分"
    if de_di_raw > DE_DI_CAP:
        de_di_detail += f"，封顶 {DE_DI_CAP} 分"

    # (3) 得势
    de_shi_raw = 0
    de_shi_parts: list[str] = []
    for key in ("year", "month", "time"):
        gan = pillar_map[key]["gan"]
        grel = wuxing_relation(day_wx, GAN_WUXING[gan])
        cat = "比劫" if grel == "同我" else "印" if grel == "生我" else None
        if cat is None:
            continue
        pts = DE_SHI_TABLE[cat]
        de_shi_raw += pts
        de_shi_parts.append(f"{PILLAR_CN[key]}干{gan}{GAN_WUXING[gan]}{cat}(+{pts})")
    de_shi_score = min(de_shi_raw, DE_SHI_CAP)
    if de_shi_parts:
        de_shi_detail = "；".join(de_shi_parts) + f"；合计 {de_shi_raw} 分"
    else:
        de_shi_detail = "年月时三干无比劫或印星，不得势，合计 0 分"
    if de_shi_raw > DE_SHI_CAP:
        de_shi_detail += f"，封顶 {DE_SHI_CAP} 分"

    total = de_ling_score + de_di_score + de_shi_score
    verdict = "身弱"
    for threshold, name in VERDICT_THRESHOLDS:
        if total >= threshold:
            verdict = name
            break

    # 结论置信度：离分级边界越远越自信
    margin = min(abs(total - b) for b in VERDICT_BOUNDARIES)
    verdict_confidence = round(min(0.9, 0.5 + margin / 15.0 * 0.4), 2)

    # (5) 特殊格局复核
    percents = {el: wuxing_stat_result["wuxing_score"][el]["percent"] for el in WUXING_ORDER}
    counts = wuxing_stat_result["wuxing_count"]
    same_wx = day_wx
    yin_wx = SHENG_ME[day_wx]
    same_pct = percents[same_wx] + percents[yin_wx]

    special: str | None = None
    special_name: str | None = None

    if cfg.enable_congge:
        has_root = any(any(GAN_WUXING[h] == day_wx for h in HIDE_GAN[p["zhi"]]) for _, p in items)
        if same_pct < 10.0 and not has_root:
            special = "从格"
            cat_elements = {"财星": KE[day_wx], "官杀": KE_ME[day_wx], "食伤": SHENG[day_wx]}
            max_pct = max(percents[e] for e in cat_elements.values())
            top_cats = [c for c, e in cat_elements.items() if percents[e] == max_pct]
            if len(top_cats) == 1:
                special_name = {"财星": "从财格", "官杀": "从杀格", "食伤": "从儿格"}[top_cats[0]]
            else:
                special_name = "从势格"
        elif same_pct >= 55.0:
            relations = chart.get("relations")
            if relations is None:
                relations = [r.model_dump(mode="json") for r in ganzhi_relations(chart["pillars"])]
            has_full_combo = any(r.get("type") in ("三合", "三会") and r.get("element") == day_wx for r in relations)
            if counts.get(day_wx, 0) >= 5 or has_full_combo:
                special = "专旺"
                special_name = ZHUANWANG_NAMES[day_wx]

    return {
        "factors": {
            "de_ling": {"score": de_ling_score, "detail": de_ling_detail},
            "de_di": {"score": de_di_score, "detail": de_di_detail},
            "de_shi": {"score": de_shi_score, "detail": de_shi_detail},
        },
        "total_score": round(float(total), 1),
        "verdict": verdict,
        "verdict_confidence": verdict_confidence,
        "special": special,
        "special_name": special_name,
    }


# ---------------------------------------------------------------------------
# F12 tiaohou
# ---------------------------------------------------------------------------


def tiaohou(chart: dict[str, Any], config: StrengthConfig | None = None) -> dict[str, Any]:
    """F12 调候：按月令季节给调候首取五行与理由。"""
    cfg = config or StrengthConfig()
    month_zhi = _month_zhi_of(chart)
    entry = TIAOHOU_TABLE[month_zhi]
    if not cfg.enable_tiaohou:
        return {
            "primary": entry["primary"],
            "reason": f"{entry['reason']}（调候修正已关闭：enable_tiaohou=false）",
            "applied": False,
        }
    return {
        "primary": entry["primary"],
        "reason": str(entry["reason"]),
        "applied": bool(entry["applied"]),
    }


# ---------------------------------------------------------------------------
# F13 determine_pattern
# ---------------------------------------------------------------------------


def determine_pattern(chart: dict[str, Any], strength_verdict: dict[str, Any]) -> dict[str, Any]:
    """F13 月令取格、透干取格、建禄/月刃、从格/专旺。"""
    chart = ensure_chart_context(chart)
    items = _pillars_of(chart)
    pillar_map = dict(items)
    day_gan = chart["day_gan"]
    month_zhi = _month_zhi_of(chart)
    hidden = HIDE_GAN[month_zhi]

    special = strength_verdict.get("special")
    if special in ("从格", "专旺"):
        name = strength_verdict.get("special_name") or special
        return {
            "name": name,
            "basis": f"特殊格局：{name}（{special}复核）",
            "confidence": 0.7,
            "month_zhi": month_zhi,
            "revealed": [],
        }

    def revealed(tg: str) -> list[str]:
        return [f"{PILLAR_CN[k]}干" for k in ("year", "month", "time") if ten_god(day_gan, pillar_map[k]["gan"]) == tg]

    benqi = hidden[0]
    benqi_tg = ten_god(day_gan, benqi)

    # 月令本气为比肩/劫财：建禄格 / 月刃格
    if benqi_tg == "比肩":
        return {
            "name": "建禄格",
            "basis": f"月令{month_zhi}本气{benqi}{benqi_tg}，为建禄格",
            "confidence": 0.8,
            "month_zhi": month_zhi,
            "revealed": [],
        }
    if benqi_tg == "劫财":
        return {
            "name": "月刃格",
            "basis": f"月令{month_zhi}本气{benqi}{benqi_tg}，为月刃格（阳干为刃）",
            "confidence": 0.8,
            "month_zhi": month_zhi,
            "revealed": [],
        }

    # 本气透干取格
    pos = revealed(benqi_tg)
    if pos and benqi_tg in _GE_NAMES:
        return {
            "name": _GE_NAMES[benqi_tg],
            "basis": f"月令{month_zhi}本气{benqi}{benqi_tg}透于{'、'.join(pos)}",
            "confidence": 0.8,
            "month_zhi": month_zhi,
            "revealed": pos,
        }

    # 中气、余气透干取格
    for level, idx, conf in (("中气", 1, 0.7), ("余气", 2, 0.6)):
        if len(hidden) <= idx:
            continue
        h = hidden[idx]
        tg = ten_god(day_gan, h)
        if tg not in _GE_NAMES:
            continue
        pos = revealed(tg)
        if pos:
            return {
                "name": _GE_NAMES[tg],
                "basis": f"月令{month_zhi}{level}{h}{tg}透于{'、'.join(pos)}",
                "confidence": conf,
                "month_zhi": month_zhi,
                "revealed": pos,
            }

    # 均不透：以月令本气取格
    return {
        "name": _GE_NAMES.get(benqi_tg, "建禄格" if benqi_tg == "比肩" else "月刃格"),
        "basis": f"月令{month_zhi}本气{benqi}{benqi_tg}不透，以月令本气取格",
        "confidence": 0.5,
        "month_zhi": month_zhi,
        "revealed": [],
    }


# ---------------------------------------------------------------------------
# F14 yong_shen
# ---------------------------------------------------------------------------


def _candidate_categories(verdict: str, special: str | None, special_name: str | None, pattern_name: str) -> list[str]:
    if special == "从格":
        if special_name == "从财格":
            return ["财星", "食伤"]
        if special_name == "从杀格":
            return ["官杀", "财星"]
        if special_name == "从儿格":
            return ["食伤", "比劫"]
        return ["财星", "官杀", "食伤"]
    if special == "专旺":
        return ["比劫", "食伤"]
    if verdict in ("身旺", "偏旺"):
        return ["官杀", "食伤", "财星"]
    if verdict in ("身弱", "偏弱"):
        return ["印星", "比劫"]
    # 中和：按格局取用
    if "正官" in pattern_name or "七杀" in pattern_name:
        return ["印星", "比劫", "食伤"]
    if "财" in pattern_name:
        return ["比劫", "食伤"]
    if "印" in pattern_name:
        return ["官杀", "财星"]
    if "食神" in pattern_name or "伤官" in pattern_name:
        return ["财星", "印星"]
    if "建禄" in pattern_name or "月刃" in pattern_name:
        return ["官杀", "食伤", "财星"]
    return ["财星", "官杀", "食伤"]


def yong_shen(
    chart: dict[str, Any],
    strength_verdict: dict[str, Any],
    pattern: dict[str, Any],
    tiaohou_result: dict[str, Any],
    config: StrengthConfig | None = None,
) -> dict[str, Any]:
    """F14 扶抑法 + 调候修正 + 从格/专旺 -> 喜用忌仇闲神与分数。"""
    chart = ensure_chart_context(chart)
    cfg = config or StrengthConfig()
    items = _pillars_of(chart)
    day_gan = chart["day_gan"]
    day_wx = GAN_WUXING[day_gan]
    month_zhi = _month_zhi_of(chart)
    month_hidden = HIDE_GAN[month_zhi]
    month_benqi_wx = GAN_WUXING[month_hidden[0]]
    gans = [p["gan"] for _, p in items]

    stat = wuxing_stat(chart["pillars"], cfg)
    percent = {el: stat["wuxing_score"][el]["percent"] for el in WUXING_ORDER}

    cat_element = {
        "比劫": day_wx,
        "印星": SHENG_ME[day_wx],
        "食伤": SHENG[day_wx],
        "财星": KE[day_wx],
        "官杀": KE_ME[day_wx],
    }
    verdict = strength_verdict["verdict"]
    special = strength_verdict.get("special")
    special_name = strength_verdict.get("special_name")
    cats = _candidate_categories(verdict, special, special_name, pattern["name"])
    candidate_elements = [cat_element[c] for c in cats]
    orig_candidates = set(candidate_elements)

    tiaohou_el = tiaohou_result.get("primary") if tiaohou_result.get("applied") else None
    effective = list(candidate_elements)
    if tiaohou_el and tiaohou_el not in effective:
        effective.append(tiaohou_el)

    # Step 2：逐五行打分（0–100）
    scores: dict[str, float] = {}
    details: list[str] = []
    for el in WUXING_ORDER:
        if el in effective:
            base = 50.0 + percent[el]
        else:
            base = 50.0 - percent[el]
        score = base
        notes = [f"基础分 {round(base, 1)}"]
        if any(GAN_WUXING[g] == el for g in gans):
            score += 10.0
            notes.append("透干+10")
        if any(GAN_WUXING[h] == el for h in month_hidden):
            score += 10.0
            notes.append("月令通根+10")
        if el == month_benqi_wx:
            score += 10.0
            notes.append("得令+10")
        if tiaohou_el == el and el not in orig_candidates:
            score += 15.0
            notes.append("调候修正+15")
        score = round(max(0.0, min(100.0, score)), 1)
        scores[el] = score
        star = star_category(day_wx, el)
        details.append(f"【喜用】{el}（{star}，占比 {percent[el]}%）得分 {score}：" + "、".join(notes))

    # Step 3：角色分配
    ordered_effective = sorted(effective, key=lambda e: (-scores[e], WUXING_ORDER.index(e)))
    yong = ordered_effective[0]
    gen_yong = SHENG_ME[yong]
    if gen_yong in effective and gen_yong != yong:
        xi = gen_yong
    else:
        rest = [e for e in ordered_effective if e != yong]
        xi = rest[0] if rest else gen_yong

    forbidden_ji = {yong, xi, SHENG[yong], SHENG[xi]}
    pool = [e for e in WUXING_ORDER if e not in forbidden_ji]
    non_candidates = [e for e in pool if e not in effective]
    choose_pool = non_candidates if non_candidates else pool
    ji = sorted(choose_pool, key=lambda e: (scores[e], WUXING_ORDER.index(e)))[0]
    chou = SHENG_ME[ji]
    xian = next(e for e in WUXING_ORDER if e not in {yong, xi, ji, chou})

    def role(el: str) -> dict[str, Any]:
        star = star_category(day_wx, el)
        return {"element": el, "ten_gods": list(STAR_TEN_GODS[star]), "score": scores[el]}

    roles = {
        "yong": role(yong),
        "xi": role(xi),
        "ji": role(ji),
        "chou": role(chou),
        "xian": role(xian),
    }

    # Step 4：置信度：用神与第二名候选的分差映射到 0.5–0.9
    others = [e for e in ordered_effective if e != yong]
    second_score = scores[others[0]] if others else min(scores[e] for e in WUXING_ORDER if e != yong)
    gap = scores[yong] - second_score
    confidence = round(min(0.9, max(0.5, 0.5 + gap / 60.0)), 2)

    method = METHOD_DEFAULT if cfg.enable_tiaohou else "扶抑法(默认权重)"
    role_summary = (
        f"【喜用】用神{yong}（{role(yong)['score']}）｜喜神{xi}｜忌神{ji}｜仇神{chou}｜闲神{xian}；"
        f"候选五行：{'、'.join(candidate_elements)}"
    )

    return {
        **roles,
        "scores": scores,
        "method": method,
        "confidence": confidence,
        "details": details,
        "summary": role_summary,
    }


# ---------------------------------------------------------------------------
# F15 explain
# ---------------------------------------------------------------------------


def explain(strength_result: dict[str, Any]) -> list[str]:
    """F15 把各条判据拼成可读中文明细（供 bazi_strength.reasons 返回）。"""
    factors = strength_result["factors"]
    lines: list[str] = []
    for key, label, cap in (("de_ling", "得令", 40), ("de_di", "得地", DE_DI_CAP), ("de_shi", "得势", DE_SHI_CAP)):
        f = factors[key]
        lines.append(f"【旺衰】{label} {f['score']} 分（上限 {cap}）：{f['detail']}")
    verdict_line = (
        f"【旺衰】三因子合计 {strength_result['total_score']} 分（满分 100），判定为「{strength_result['verdict']}」"
    )
    if strength_result.get("special"):
        verdict_line += f"；特殊格局复核：{strength_result['special']}（{strength_result.get('special_name')}）"
    lines.append(verdict_line)

    pattern = strength_result["pattern"]
    lines.append(f"【格局】{pattern['name']}（置信度 {pattern['confidence']}）：{pattern['basis']}")

    th = strength_result["tiaohou"]
    if th.get("applied") and th.get("primary"):
        lines.append(f"【调候】{th['reason']}；首取{th['primary']}，已计入喜用打分")
    else:
        lines.append(f"【调候】{th['reason']}")

    ys = strength_result["yong_shen"]
    role_names = {"yong": "用神", "xi": "喜神", "ji": "忌神", "chou": "仇神", "xian": "闲神"}
    parts = []
    for key in ("yong", "xi", "ji", "chou", "xian"):
        r = ys[key]
        parts.append(f"{role_names[key]}{r['element']}（{'/'.join(r['ten_gods'])}，{r['score']} 分）")
    lines.append("【喜用】" + "；".join(parts))
    return lines


# ---------------------------------------------------------------------------
# 组合：旺衰与喜忌（T2 使用）
# ---------------------------------------------------------------------------


def build_strength(
    params: Any,
    birth: BirthInfo,
    chart: dict[str, Any],
    config: StrengthConfig | None = None,
    include_reasons: bool = True,
) -> dict[str, Any]:
    """聚合 F07 + F11–F15，输出 StrengthResult 结构的 dict。"""
    cfg = config or StrengthConfig()
    chart = ensure_chart_context(chart)
    stat = wuxing_stat(chart["pillars"], cfg)
    ds = daymaster_strength(chart, stat, cfg)
    th = tiaohou(chart, cfg)
    pattern = determine_pattern(chart, ds)
    ys = yong_shen(chart, ds, pattern, th, cfg)

    result: dict[str, Any] = {
        "input": input_summary(birth),
        "wuxing_count": stat["wuxing_count"],
        "wuxing_score": stat["wuxing_score"],
        "factors": ds["factors"],
        "total_score": ds["total_score"],
        "verdict": ds["verdict"],
        "special": ds["special"],
        "special_name": ds["special_name"],
        "pattern": pattern,
        "tiaohou": th,
        "yong_shen": {k: ys[k] for k in ("yong", "xi", "ji", "chou", "xian")},
        "reasons": [],
        "method": ys["method"],
        "confidence": ys["confidence"],
    }
    reasons = explain(result) + [ys["summary"], *ys["details"]]
    result["reasons"] = reasons if include_reasons else []
    return result
