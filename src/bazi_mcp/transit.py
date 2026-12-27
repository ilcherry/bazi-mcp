"""F16–F23：运势（起运/大运/小运/流年/流月/流日）与岁运作用。"""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

from lunar_python import Solar

from .chart import _iter_pillars, ensure_chart_context
from .constants import (
    BANHE_PAIRS,
    DIZHI,
    GAN_CHONG_PAIRS,
    GAN_WUHE_PAIRS,
    GAN_WUXING,
    HIDE_GAN,
    PILLAR_CN,
    SANHE_GROUPS,
    SANHUI_GROUPS,
    TIANGAN,
    ZHI_LIUCHONG,
    ZHI_LIUHAI,
    ZHI_LIUHE,
    ZHI_XING,
    ZIXING_ZHI,
    jiazi_index,
    ten_god,
)
from .validate import YEAR_MAX, YEAR_MIN, parse_date, validate_liunian_range, validate_liuri_range, validate_year_value

ROLE_LABELS: dict[str, str] = {"yong": "用神", "xi": "喜神", "ji": "忌神", "chou": "仇神", "xian": "闲神"}
ROLE_DELTA: dict[str, float] = {"yong": 2.0, "xi": 1.0, "ji": -2.0, "chou": -1.0, "xian": 0.0}

LIUYUE_CN: list[str] = ["正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "冬月", "腊月"]
JIE_NAMES: list[str] = ["立春", "惊蛰", "清明", "立夏", "芒种", "小暑", "立秋", "白露", "寒露", "立冬", "大雪"]


def gender_num(gender: str) -> int:
    return 1 if gender == "male" else 0


def _fmt_minute(solar: Any) -> str:
    date_part = f"{solar.getYear():04d}-{solar.getMonth():02d}-{solar.getDay():02d}"
    return f"{date_part} {solar.getHour():02d}:{solar.getMinute():02d}"


def _pillars_list(chart: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    return _iter_pillars(chart["pillars"])


# ---------------------------------------------------------------------------
# F16 start_yun
# ---------------------------------------------------------------------------


def start_yun(ec: Any, gender: str, sect: int = 1) -> dict[str, Any]:
    """F16 起运：顺逆、起运年月日、交运公历日期、虚岁起运。"""
    yun = ec.getYun(gender_num(gender), sect)
    direction = "顺行" if yun.isForward() else "逆行"
    start_desc = f"{yun.getStartYear()}年{yun.getStartMonth()}月{yun.getStartDay()}天"
    start_solar = yun.getStartSolar().toYmd()
    dys = yun.getDaYun()
    if len(dys) > 1 and dys[1].getGanZhi():
        start_age = int(dys[1].getStartAge())
    else:
        start_age = int(yun.getStartYear()) + 1
    return {
        "direction": direction,
        "start_desc": start_desc,
        "start_solar": start_solar,
        "start_age": start_age,
        "sect": sect,
    }


# ---------------------------------------------------------------------------
# 岁运作用：与原局关系 + 喜忌加减分
# ---------------------------------------------------------------------------


def transit_relations(target_gan: str, target_zhi: str, pillars: Any) -> list[dict[str, Any]]:
    """岁运干支与原局四柱的合冲刑害（复用 7.5 规则表，逐柱输出）。"""
    items = _iter_pillars(pillars)
    rels: list[dict[str, Any]] = []

    # 天干：五合 / 相冲
    for key, p in items:
        nz_gan = p["gan"]
        pair = frozenset((target_gan, nz_gan))
        if target_gan == nz_gan:
            continue
        if pair in GAN_WUHE_PAIRS:
            rels.append(
                {
                    "type": "天干五合",
                    "with": f"{PILLAR_CN[key]}干",
                    "target_gan": target_gan,
                    "natal_gan": nz_gan,
                    "element": GAN_WUHE_PAIRS[pair],
                }
            )
        if pair in GAN_CHONG_PAIRS:
            rels.append(
                {
                    "type": "天干相冲",
                    "with": f"{PILLAR_CN[key]}干",
                    "target_gan": target_gan,
                    "natal_gan": nz_gan,
                }
            )

    # 地支两两：六合 / 六冲 / 六害 / 相刑 / 自刑
    for key, p in items:
        natal_zhi = p["zhi"]
        pos = f"{PILLAR_CN[key]}支"
        if natal_zhi == target_zhi:
            if target_zhi in ZIXING_ZHI:
                rels.append({"type": "自刑", "with": pos, "target_zhi": target_zhi, "natal_zhi": natal_zhi})
            continue
        pair = frozenset((target_zhi, natal_zhi))
        if pair in ZHI_LIUHE:
            rels.append(
                {
                    "type": "六合",
                    "with": pos,
                    "target_zhi": target_zhi,
                    "natal_zhi": natal_zhi,
                    "element": ZHI_LIUHE[pair],
                }
            )
        if pair in ZHI_LIUCHONG:
            rels.append({"type": "六冲", "with": pos, "target_zhi": target_zhi, "natal_zhi": natal_zhi})
        if pair in ZHI_LIUHAI:
            rels.append({"type": "六害", "with": pos, "target_zhi": target_zhi, "natal_zhi": natal_zhi})
        if pair in ZHI_XING:
            rels.append(
                {
                    "type": "相刑",
                    "with": pos,
                    "target_zhi": target_zhi,
                    "natal_zhi": natal_zhi,
                    "subtype": ZHI_XING[pair],
                }
            )

    branch_items = [(key, p["zhi"]) for key, p in items]

    # 三合 / 半合
    for trio, el in SANHE_GROUPS:
        if target_zhi not in trio:
            continue
        needed = [z for z in trio if z != target_zhi]
        hits = [(key, z) for key, z in branch_items if z in needed]
        present = {z for _, z in hits}
        if len(present) == 2:
            sel = [next((key, z) for key, z in hits if z == want) for want in needed]
            rels.append(
                {
                    "type": "三合",
                    "with": "、".join(f"{PILLAR_CN[key]}支" for key, _ in sel),
                    "target_zhi": target_zhi,
                    "natal_zhi": needed,
                    "element": el,
                }
            )
        else:
            for key, z in hits:
                pair = frozenset((target_zhi, z))
                if pair in BANHE_PAIRS:
                    rels.append(
                        {
                            "type": "半合",
                            "with": f"{PILLAR_CN[key]}支",
                            "target_zhi": target_zhi,
                            "natal_zhi": z,
                            "element": BANHE_PAIRS[pair],
                        }
                    )

    # 三会 / 半会
    for trio, el in SANHUI_GROUPS:
        if target_zhi not in trio:
            continue
        needed = [z for z in trio if z != target_zhi]
        hits = [(key, z) for key, z in branch_items if z in needed]
        present = {z for _, z in hits}
        if len(present) == 2:
            sel = [next((key, z) for key, z in hits if z == want) for want in needed]
            rels.append(
                {
                    "type": "三会",
                    "with": "、".join(f"{PILLAR_CN[key]}支" for key, _ in sel),
                    "target_zhi": target_zhi,
                    "natal_zhi": needed,
                    "element": el,
                }
            )
        else:
            for key, z in hits:
                rels.append(
                    {
                        "type": "半会",
                        "with": f"{PILLAR_CN[key]}支",
                        "target_zhi": target_zhi,
                        "natal_zhi": z,
                        "element": el,
                    }
                )
    return rels


def _score_to_label(score: float) -> str:
    if score >= 3:
        return "吉"
    if score >= 1:
        return "偏吉"
    if score <= -3:
        return "凶"
    if score <= -1:
        return "偏凶"
    return "平"


def compute_effect(gan: str, zhi: str, chart: dict[str, Any], strength: dict[str, Any]) -> dict[str, Any]:
    """喜忌加减分（启发式，非断言）：返回 {score, label, items}。"""
    ys = strength["yong_shen"]
    element_role: dict[str, str] = {ys[r]["element"]: r for r in ("yong", "xi", "ji", "chou", "xian")}
    items_list: list[tuple[str, float]] = []
    score = 0.0

    # 运干五行
    gan_wx = GAN_WUXING[gan]
    role = element_role.get(gan_wx, "xian")
    delta = ROLE_DELTA[role]
    if delta != 0:
        items_list.append((f"运干{gan}{gan_wx}为{ROLE_LABELS[role]}", delta))
        score += delta

    # 运支本气五行
    benqi = HIDE_GAN[zhi][0]
    benqi_wx = GAN_WUXING[benqi]
    role2 = element_role.get(benqi_wx, "xian")
    delta2 = ROLE_DELTA[role2]
    if delta2 != 0:
        items_list.append((f"运支{zhi}本气{benqi}{benqi_wx}为{ROLE_LABELS[role2]}", delta2))
        score += delta2

    # 运支六冲 / 六合 原局日支或月支
    pillar_map = dict(_pillars_list(chart))
    for key in ("month", "day"):
        natal_zhi = pillar_map[key]["zhi"]
        if natal_zhi == zhi:
            continue
        pair = frozenset((zhi, natal_zhi))
        if pair in ZHI_LIUCHONG:
            items_list.append((f"运支{zhi}冲原局{PILLAR_CN[key]}支{natal_zhi}", -1.0))
            score -= 1.0
        if pair in ZHI_LIUHE:
            items_list.append((f"运支{zhi}合原局{PILLAR_CN[key]}支{natal_zhi}", 1.0))
            score += 1.0

    # 运干合去原局用神天干
    yong_wx = ys["yong"]["element"]
    for key, p in _pillars_list(chart):
        natal_gan = p["gan"]
        if natal_gan == gan:
            continue
        if GAN_WUXING[natal_gan] == yong_wx and frozenset((gan, natal_gan)) in GAN_WUHE_PAIRS:
            items_list.append((f"运干{gan}合去原局{PILLAR_CN[key]}干{natal_gan}（用神{yong_wx}）", -1.0))
            score -= 1.0

    score = round(score, 1)
    return {
        "score": score,
        "label": _score_to_label(score),
        "items": [{"reason": r, "delta": d} for r, d in items_list],
    }


# ---------------------------------------------------------------------------
# F17 dayun_list / F18 xiaoyun_list
# ---------------------------------------------------------------------------


def dayun_list(
    ec: Any,
    gender: str,
    chart: dict[str, Any],
    strength: dict[str, Any],
    count: int = 8,
    sect: int = 1,
) -> list[dict[str, Any]]:
    """F17 大运：跳过 DaYun[0]（起运前段），取 dys[1:1+count]。"""
    chart = ensure_chart_context(chart)
    day_gan = chart["day_gan"]
    yun = ec.getYun(gender_num(gender), sect)
    dys = yun.getDaYun()[1 : 1 + count]
    result: list[dict[str, Any]] = []
    for dy in dys:
        gz = dy.getGanZhi()
        if not gz:
            continue
        gan, zhi = gz[0], gz[1]
        effect = compute_effect(gan, zhi, chart, strength)
        result.append(
            {
                "gan_zhi": gz,
                "ten_god": ten_god(day_gan, gan),
                "start_age": int(dy.getStartAge()),
                "end_age": int(dy.getEndAge()),
                "start_year": int(dy.getStartYear()),
                "end_year": int(dy.getEndYear()),
                "xun_kong": dy.getXunKong(),
                "relation_to_chart": transit_relations(gan, zhi, chart["pillars"]),
                "favorability": {"score": effect["score"], "label": effect["label"]},
            }
        )
    return result


def xiaoyun_list(
    ec: Any,
    gender: str,
    chart: dict[str, Any],
    strength: dict[str, Any],
    sect: int = 1,
) -> list[dict[str, Any]]:
    """F18 小运：取 DaYun[0].getXiaoYun()（起运前逐岁干支）。"""
    chart = ensure_chart_context(chart)
    day_gan = chart["day_gan"]
    yun = ec.getYun(gender_num(gender), sect)
    dys = yun.getDaYun()
    if not dys:
        return []
    result: list[dict[str, Any]] = []
    for xy in dys[0].getXiaoYun():
        gz = xy.getGanZhi()
        if not gz:
            continue
        effect = compute_effect(gz[0], gz[1], chart, strength)
        result.append(
            {
                "age": int(xy.getAge()),
                "year": int(xy.getYear()),
                "gan_zhi": gz,
                "ten_god": ten_god(day_gan, gz[0]),
                "favorability": {"score": effect["score"], "label": effect["label"]},
            }
        )
    return result


def build_dayun_result(
    birth: Any,
    chart: dict[str, Any],
    strength: dict[str, Any],
    count: int = 8,
    include_xiaoyun: bool = True,
    sect: int = 1,
) -> dict[str, Any]:
    """聚合 F16–F18，输出 T3 结构（不含 input）。"""
    ec = birth.ec
    start = start_yun(ec, birth.gender, sect)
    dayun = dayun_list(ec, birth.gender, chart, strength, count=count, sect=sect)
    xiaoyun = xiaoyun_list(ec, birth.gender, chart, strength, sect=sect) if include_xiaoyun else []
    return {
        "direction": start["direction"],
        "start": {
            "start_desc": start["start_desc"],
            "start_solar": start["start_solar"],
            "start_age": start["start_age"],
            "sect": sect,
        },
        "dayun": dayun,
        "xiaoyun": xiaoyun,
    }


# ---------------------------------------------------------------------------
# F19 liunian_list / F20 liuyue_list / F21 liuri_list
# ---------------------------------------------------------------------------


def _liunian_map(ec: Any, gender: str, sect: int = 1) -> dict[int, dict[str, Any]]:
    """从 getYun().getDaYun() 的流年数据构建 {year: {...}}。"""
    yun = ec.getYun(gender_num(gender), sect)
    mapping: dict[int, dict[str, Any]] = {}
    for dy in yun.getDaYun():
        dy_gz = dy.getGanZhi() or None
        for ln in dy.getLiuNian():
            mapping[int(ln.getYear())] = {
                "gan_zhi": ln.getGanZhi(),
                "age": int(ln.getAge()),
                "da_yun_gan_zhi": dy_gz,
            }
    return mapping


def _find_dayun_ganzhi(ec: Any, gender: str, sect: int, year: int) -> str | None:
    yun = ec.getYun(gender_num(gender), sect)
    for dy in yun.getDaYun():
        gz = dy.getGanZhi()
        if gz and dy.getStartYear() <= year <= dy.getEndYear():
            return gz
    return None


def year_ganzhi(year: int) -> str:
    """指定公历年的流年干支（7 月 1 日必在立春后，取精确年柱，按整年口径）。"""
    return Solar.fromYmd(year, 7, 1).getLunar().getYearInGanZhiExact()


def liunian_list(
    birth: Any,
    chart: dict[str, Any],
    strength: dict[str, Any],
    year_from: int,
    year_to: int,
    sect: int = 1,
) -> list[dict[str, Any]]:
    """F19 流年：指定公历年份区间的流年干支、虚岁、十神、与原局关系、喜忌。"""
    year_from, year_to = validate_liunian_range(year_from, year_to)
    chart = ensure_chart_context(chart)
    ec = birth.ec
    day_gan = chart["day_gan"]
    birth_year = int(birth.solar.getYear())
    lib_map = _liunian_map(ec, birth.gender, sect)
    result: list[dict[str, Any]] = []
    for year in range(year_from, year_to + 1):
        entry = lib_map.get(year)
        if entry:
            gz = entry["gan_zhi"]
            da_yun = entry["da_yun_gan_zhi"]
        else:
            gz = year_ganzhi(year)
            da_yun = _find_dayun_ganzhi(ec, birth.gender, sect, year)
        gan, zhi = gz[0], gz[1]
        effect = compute_effect(gan, zhi, chart, strength)
        result.append(
            {
                "year": year,
                "gan_zhi": gz,
                "age": year - birth_year + 1,
                "ten_god": ten_god(day_gan, gan),
                "relations_to_natal": transit_relations(gan, zhi, chart["pillars"]),
                "favorability": {"score": effect["score"], "label": effect["label"]},
                "da_yun_gan_zhi": da_yun,
            }
        )
    return result


def _month_ganzhi_sequence(year: int) -> list[str]:
    """某公历年（以立春为岁首）12 个节气月的月柱干支：五虎遁起正月。"""
    year_gan = year_ganzhi(year)[0]
    first_gan_index = ((TIANGAN.index(year_gan) % 5) * 2 + 2) % 10
    out: list[str] = []
    for i in range(12):
        gan = TIANGAN[(first_gan_index + i) % 10]
        zhi = DIZHI[(2 + i) % 12]  # 正月建寅
        out.append(gan + zhi)
    return out


def _jie_boundaries(year: int) -> list[tuple[Any, Any]]:
    """返回该年 12 个节气月的 (节起 Solar, 节止 Solar)：立春(当年) ~ 立春(次年)。"""
    table = Solar.fromYmd(year, 7, 1).getLunar().getJieQiTable()
    starts = [table[name] for name in JIE_NAMES]
    xiaohan_next = table.get("XIAO_HAN")
    lichun_next = table.get("LI_CHUN")
    if xiaohan_next is None or lichun_next is None:
        next_table = Solar.fromYmd(year + 1, 7, 1).getLunar().getJieQiTable()
        xiaohan_next = next_table["小寒"]
        lichun_next = next_table["立春"]
    starts = [*starts, xiaohan_next]
    ends = [*starts[1:], lichun_next]
    return list(zip(starts, ends, strict=True))


def liuyue_list(chart: dict[str, Any], strength: dict[str, Any], year: int) -> list[dict[str, Any]]:
    """F20 流月：某一公历年的 12 个节气月干支与节气起止区间。"""
    validate_year_value("year", year)
    chart = ensure_chart_context(chart)
    day_gan = chart["day_gan"]
    sequence = _month_ganzhi_sequence(year)
    bounds = _jie_boundaries(year)
    items: list[dict[str, Any]] = []
    for i, (start_solar, end_solar) in enumerate(bounds):
        gz = sequence[i]
        gan, zhi = gz[0], gz[1]
        effect = compute_effect(gan, zhi, chart, strength)
        items.append(
            {
                "index": i + 1,
                "month_cn": LIUYUE_CN[i],
                "gan_zhi": gz,
                "jieqi_start": _fmt_minute(start_solar),
                "jieqi_end": _fmt_minute(end_solar),
                "ten_god": ten_god(day_gan, gan),
                "favorability": {"score": effect["score"], "label": effect["label"]},
            }
        )
    return items


def liuri_list(
    chart: dict[str, Any],
    strength: dict[str, Any],
    date_from: str,
    date_to: str | None = None,
) -> list[dict[str, Any]]:
    """F21 流日：逐日流日干支（区间上限 31 天）。"""
    if date_to is None:
        date_to = date_from
    d_from, d_to = validate_liuri_range(date_from, date_to)
    chart = ensure_chart_context(chart)
    day_gan = chart["day_gan"]
    items: list[dict[str, Any]] = []
    cur = d_from
    while cur <= d_to:
        solar = Solar.fromYmd(cur.year, cur.month, cur.day)
        gz = solar.getLunar().getDayInGanZhi()
        gan, zhi = gz[0], gz[1]
        effect = compute_effect(gan, zhi, chart, strength)
        items.append(
            {
                "date": cur.isoformat(),
                "gan_zhi": gz,
                "ten_god": ten_god(day_gan, gan),
                "relations_to_natal": transit_relations(gan, zhi, chart["pillars"]),
                "favorability": {"score": effect["score"], "label": effect["label"]},
            }
        )
        cur += dt.timedelta(days=1)
    return items


# ---------------------------------------------------------------------------
# F22 resolve_transit_target
# ---------------------------------------------------------------------------

_TARGET_HELP = "支持 YYYY / YYYY-MM / YYYY-MM-DD / 干支 / 干支运"
_RE_YEAR = re.compile(r"^(\d{4})$")
_RE_MONTH = re.compile(r"^(\d{4})-(\d{1,2})$")
_RE_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_RE_GANZHI_YUN = re.compile(r"^([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])运$")
_RE_GANZHI = re.compile(r"^([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])$")


def _check_target_year(year: int) -> None:
    if year < YEAR_MIN or year > YEAR_MAX:
        raise ValueError(f"年份 {year} 超出支持范围 {YEAR_MIN}–{YEAR_MAX}")


def resolve_transit_target(target: str, birth: Any = None) -> dict[str, Any]:
    """F22 解析 target："2027" / "2027-03" / "2027-03-15" / "丁未" / "丙午运" -> {level,label,gan_zhi}。"""
    text = str(target).strip() if target is not None else ""

    m = _RE_YEAR.match(text)
    if m:
        year = int(m.group(1))
        _check_target_year(year)
        return {"level": "liunian", "label": f"{year}年", "gan_zhi": year_ganzhi(year)}

    m = _RE_MONTH.match(text)
    if m:
        year, month = int(m.group(1)), int(m.group(2))
        _check_target_year(year)
        if not 1 <= month <= 12:
            raise ValueError(f"无法解析 target：{text}（{_TARGET_HELP}）")
        # 该公历月 15 日所在节气月的月柱，避开月初月末交节歧义
        ec_mid = Solar.fromYmdHms(year, month, 15, 12, 0, 0).getLunar().getEightChar()
        return {"level": "liuyue", "label": f"{year}年{month}月", "gan_zhi": ec_mid.getMonth()}

    m = _RE_DATE.match(text)
    if m:
        d = parse_date(f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}", "target")
        _check_target_year(d.year)
        gz = Solar.fromYmd(d.year, d.month, d.day).getLunar().getDayInGanZhi()
        return {"level": "liuri", "label": d.isoformat(), "gan_zhi": gz}

    m = _RE_GANZHI_YUN.match(text)
    if m:
        gz = m.group(1)
        jiazi_index(gz[0], gz[1])  # 非法干支组合会抛 ValueError
        out: dict[str, Any] = {"level": "dayun", "label": f"{gz}运", "gan_zhi": gz}
        if birth is not None:
            yun = birth.ec.getYun(gender_num(birth.gender), 1)
            for dy in yun.getDaYun():
                if dy.getGanZhi() == gz:
                    out["dayun_info"] = {
                        "start_age": int(dy.getStartAge()),
                        "end_age": int(dy.getEndAge()),
                        "start_year": int(dy.getStartYear()),
                        "end_year": int(dy.getEndYear()),
                    }
                    break
        return out

    m = _RE_GANZHI.match(text)
    if m:
        gz = m.group(1)
        try:
            jiazi_index(gz[0], gz[1])
        except ValueError as exc:
            raise ValueError(f"无法解析 target：{text}（{_TARGET_HELP}）") from exc
        return {"level": "ganzhi", "label": gz, "gan_zhi": gz}

    raise ValueError(f"无法解析 target：{text}（{_TARGET_HELP}）")


# ---------------------------------------------------------------------------
# F23 transit_relation
# ---------------------------------------------------------------------------


def transit_relation(target: dict[str, Any], chart: dict[str, Any], strength: dict[str, Any]) -> dict[str, Any]:
    """F23 岁运作用：十神、与原局合冲刑害、喜忌加减分、倾向标签。"""
    chart = ensure_chart_context(chart)
    gz = target["gan_zhi"]
    gan, zhi = gz[0], gz[1]
    day_gan = chart["day_gan"]
    hidden = list(HIDE_GAN[zhi])
    ten_god_block = {
        "gan": ten_god(day_gan, gan),
        "hidden_gan": hidden,
        "zhi_ten_gods": [ten_god(day_gan, h) for h in hidden],
    }
    relations = transit_relations(gan, zhi, chart["pillars"])
    effect = compute_effect(gan, zhi, chart, strength)
    target_out = {"level": target["level"], "label": target["label"], "gan_zhi": gz}
    if target.get("dayun_info"):
        target_out["dayun_info"] = target["dayun_info"]
    return {
        "target": target_out,
        "ten_god": ten_god_block,
        "relations": relations,
        "effect": effect,
    }
