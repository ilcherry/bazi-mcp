"""常量数据层：天干地支、五行、藏干、十神、神煞、调候与默认权重表。

本模块只放静态数据与纯查表函数，不依赖其它业务模块。
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 基础字表
# ---------------------------------------------------------------------------

TIANGAN: list[str] = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DIZHI: list[str] = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
WUXING_ORDER: list[str] = ["木", "火", "土", "金", "水"]

GAN_WUXING: dict[str, str] = {
    "甲": "木",
    "乙": "木",
    "丙": "火",
    "丁": "火",
    "戊": "土",
    "己": "土",
    "庚": "金",
    "辛": "金",
    "壬": "水",
    "癸": "水",
}
ZHI_WUXING: dict[str, str] = {
    "子": "水",
    "丑": "土",
    "寅": "木",
    "卯": "木",
    "辰": "土",
    "巳": "火",
    "午": "火",
    "未": "土",
    "申": "金",
    "酉": "金",
    "戌": "土",
    "亥": "水",
}
GAN_YINYANG: dict[str, str] = {
    "甲": "阳",
    "乙": "阴",
    "丙": "阳",
    "丁": "阴",
    "戊": "阳",
    "己": "阴",
    "庚": "阳",
    "辛": "阴",
    "壬": "阳",
    "癸": "阴",
}
ZHI_YINYANG: dict[str, str] = {
    "子": "阳",
    "丑": "阴",
    "寅": "阳",
    "卯": "阴",
    "辰": "阳",
    "巳": "阴",
    "午": "阳",
    "未": "阴",
    "申": "阳",
    "酉": "阴",
    "戌": "阳",
    "亥": "阴",
}

# 地支藏干：顺序为本气 -> 中气 -> 余气
HIDE_GAN: dict[str, list[str]] = {
    "子": ["癸"],
    "丑": ["己", "癸", "辛"],
    "寅": ["甲", "丙", "戊"],
    "卯": ["乙"],
    "辰": ["戊", "乙", "癸"],
    "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"],
    "未": ["己", "丁", "乙"],
    "申": ["庚", "壬", "戊"],
    "酉": ["辛"],
    "戌": ["戊", "辛", "丁"],
    "亥": ["壬", "甲"],
}

# 五行生克：SHENG[x] = x 所生；KE[x] = x 所克
SHENG: dict[str, str] = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE: dict[str, str] = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
SHENG_ME: dict[str, str] = {v: k for k, v in SHENG.items()}  # 生我者
KE_ME: dict[str, str] = {v: k for k, v in KE.items()}  # 克我者

# 十神 -> 五行类别名（用于喜用神输出）
STAR_TEN_GODS: dict[str, list[str]] = {
    "比劫": ["比肩", "劫财"],
    "印星": ["正印", "偏印"],
    "食伤": ["食神", "伤官"],
    "财星": ["正财", "偏财"],
    "官杀": ["七杀", "正官"],
}

# 六十甲子与纳音（每两柱共一个纳音，共 30 个）
JIAZI: list[str] = [TIANGAN[i % 10] + DIZHI[i % 12] for i in range(60)]
NAYIN_30: list[str] = [
    "海中金",
    "炉中火",
    "大林木",
    "路旁土",
    "剑锋金",
    "山头火",
    "涧下水",
    "城头土",
    "白蜡金",
    "杨柳木",
    "泉中水",
    "屋上土",
    "霹雳火",
    "松柏木",
    "长流水",
    "沙中金",
    "山下火",
    "平地木",
    "壁上土",
    "金箔金",
    "覆灯火",
    "天河水",
    "大驿土",
    "钗钏金",
    "桑柘木",
    "大溪水",
    "沙中土",
    "天上火",
    "石榴木",
    "大海水",
]

# 十二长生
CHANG_SHENG_SEQ: list[str] = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
CHANG_SHENG_START: dict[str, str] = {
    "甲": "亥",
    "丙": "寅",
    "戊": "寅",
    "庚": "巳",
    "壬": "申",
    "乙": "午",
    "丁": "酉",
    "己": "酉",
    "辛": "子",
    "癸": "卯",
}

# ---------------------------------------------------------------------------
# 干支关系表
# ---------------------------------------------------------------------------

GAN_WUHE_PAIRS: dict[frozenset[str], str] = {
    frozenset("甲己"): "土",
    frozenset("乙庚"): "金",
    frozenset("丙辛"): "水",
    frozenset("丁壬"): "木",
    frozenset("戊癸"): "火",
}
GAN_CHONG_PAIRS: frozenset[frozenset[str]] = frozenset(
    {frozenset("甲庚"), frozenset("乙辛"), frozenset("丙壬"), frozenset("丁癸")}
)
ZHI_LIUHE: dict[frozenset[str], str] = {
    frozenset("子丑"): "土",
    frozenset("寅亥"): "木",
    frozenset("卯戌"): "火",
    frozenset("辰酉"): "金",
    frozenset("巳申"): "水",
    frozenset("午未"): "土",
}
ZHI_LIUCHONG: frozenset[frozenset[str]] = frozenset(
    {frozenset("子午"), frozenset("丑未"), frozenset("寅申"), frozenset("卯酉"), frozenset("辰戌"), frozenset("巳亥")}
)
ZHI_LIUHAI: frozenset[frozenset[str]] = frozenset(
    {frozenset("子未"), frozenset("丑午"), frozenset("寅巳"), frozenset("卯辰"), frozenset("申亥"), frozenset("酉戌")}
)
# 相刑（两两）：子卯=无礼之刑；寅巳申=无恩之刑；丑未戌=恃势之刑
ZHI_XING: dict[frozenset[str], str] = {
    frozenset("子卯"): "无礼之刑",
    frozenset("寅巳"): "无恩之刑",
    frozenset("巳申"): "无恩之刑",
    frozenset("寅申"): "无恩之刑",
    frozenset("丑未"): "恃势之刑",
    frozenset("未戌"): "恃势之刑",
    frozenset("丑戌"): "恃势之刑",
}
ZIXING_ZHI: frozenset[str] = frozenset({"辰", "午", "酉", "亥"})

# 三合局：(三支, 合化五行)
SANHE_GROUPS: list[tuple[tuple[str, str, str], str]] = [
    (("申", "子", "辰"), "水"),
    (("亥", "卯", "未"), "木"),
    (("寅", "午", "戌"), "火"),
    (("巳", "酉", "丑"), "金"),
]
# 半合：必须包含中神（子午卯酉）的组合
BANHE_PAIRS: dict[frozenset[str], str] = {}
for _trio, _el in SANHE_GROUPS:
    BANHE_PAIRS[frozenset((_trio[0], _trio[1]))] = _el
    BANHE_PAIRS[frozenset((_trio[1], _trio[2]))] = _el

# 三会方：(三支, 会方五行)
SANHUI_GROUPS: list[tuple[tuple[str, str, str], str]] = [
    (("寅", "卯", "辰"), "木"),
    (("巳", "午", "未"), "火"),
    (("申", "酉", "戌"), "金"),
    (("亥", "子", "丑"), "水"),
]

# ---------------------------------------------------------------------------
# 神煞表（自建，默认 14 类）
# ---------------------------------------------------------------------------

TIANYI_GUIREN: dict[str, list[str]] = {
    "甲": ["丑", "未"],
    "戊": ["丑", "未"],
    "庚": ["丑", "未"],
    "乙": ["子", "申"],
    "己": ["子", "申"],
    "丙": ["亥", "酉"],
    "丁": ["亥", "酉"],
    "壬": ["卯", "巳"],
    "癸": ["卯", "巳"],
    "辛": ["寅", "午"],
}
WENCHANG_GUIREN: dict[str, str] = {
    "甲": "巳",
    "乙": "午",
    "丙": "申",
    "戊": "申",
    "丁": "酉",
    "己": "酉",
    "庚": "亥",
    "辛": "子",
    "壬": "寅",
    "癸": "卯",
}
LUSHEN: dict[str, str] = {
    "甲": "寅",
    "乙": "卯",
    "丙": "巳",
    "戊": "巳",
    "丁": "午",
    "己": "午",
    "庚": "申",
    "辛": "酉",
    "壬": "亥",
    "癸": "子",
}
YANGREN: dict[str, str] = {  # 仅阳干
    "甲": "卯",
    "丙": "午",
    "戊": "午",
    "庚": "酉",
    "壬": "子",
}

# 三合局分组成员 -> 三合五行（用于桃花/驿马/华盖/将星/劫煞/亡神按年支日支起例）
ZHI_SANHE_ELEMENT: dict[str, str] = {}
for _trio, _el in SANHE_GROUPS:
    for _z in _trio:
        ZHI_SANHE_ELEMENT[_z] = _el

TAOHUA: dict[str, str] = {"水": "酉", "火": "卯", "金": "午", "木": "子"}
YIMA: dict[str, str] = {"水": "寅", "火": "申", "金": "亥", "木": "巳"}
HUAGAI: dict[str, str] = {"水": "辰", "火": "戌", "金": "丑", "木": "未"}
JIANGXING: dict[str, str] = {"水": "子", "火": "午", "金": "酉", "木": "卯"}
JIESHA: dict[str, str] = {"水": "巳", "火": "亥", "金": "寅", "木": "申"}
WANGSHEN: dict[str, str] = {"水": "亥", "火": "巳", "金": "申", "木": "寅"}

KUIGANG: frozenset[str] = frozenset({"庚辰", "庚戌", "壬辰", "戊戌"})

TIANDE_GUIREN: dict[str, str] = {
    "寅": "丁",
    "卯": "申",
    "辰": "壬",
    "巳": "辛",
    "午": "亥",
    "未": "甲",
    "申": "癸",
    "酉": "寅",
    "戌": "丙",
    "亥": "乙",
    "子": "巳",
    "丑": "庚",
}
YUEDE_GUIREN: dict[str, str] = {
    "寅": "丙",
    "午": "丙",
    "戌": "丙",
    "申": "壬",
    "子": "壬",
    "辰": "壬",
    "亥": "甲",
    "卯": "甲",
    "未": "甲",
    "巳": "庚",
    "酉": "庚",
    "丑": "庚",
}

# 神煞固定输出顺序（同名神煞多处命中合并为一条）
SHENSHA_ORDER: list[str] = [
    "天乙贵人",
    "文昌贵人",
    "禄神",
    "羊刃",
    "桃花",
    "驿马",
    "华盖",
    "将星",
    "劫煞",
    "亡神",
    "魁罡",
    "天德贵人",
    "月德贵人",
    "空亡",
]

# ---------------------------------------------------------------------------
# 旺衰 / 调候 / 权重默认值
# ---------------------------------------------------------------------------

# 得令：月支本气五行与日主的关系 -> 得分
DE_LING_TABLE: dict[str, int] = {
    "同我": 40,
    "生我": 30,
    "我生": 15,
    "我克": 10,
    "克我": 5,
}
RELATION_STAGE: dict[str, str] = {"同我": "旺地", "生我": "相地", "我生": "休地", "我克": "囚地", "克我": "死地"}
RELATION_VERB: dict[str, str] = {
    "同我": "同于日主",
    "生我": "生日主",
    "我生": "受日主生",
    "我克": "受日主克",
    "克我": "克日主",
}

# 得地：藏干位置(0=本气,1=中气,2=余气) -> {比劫, 印}
DE_DI_TABLE: list[dict[str, int]] = [
    {"比劫": 12, "印": 10},
    {"比劫": 8, "印": 6},
    {"比劫": 5, "印": 3},
]
DE_DI_CAP = 35

# 得势：年干/月干/时干
DE_SHI_TABLE: dict[str, int] = {"比劫": 8, "印": 5}
DE_SHI_CAP = 25

VERDICT_THRESHOLDS: list[tuple[int, str]] = [
    (80, "身旺"),
    (65, "偏旺"),
    (45, "中和"),
    (30, "偏弱"),
    (0, "身弱"),
]
VERDICT_BOUNDARIES: list[int] = [30, 45, 65, 80]

# 调候：按月支
TIAOHOU_TABLE: dict[str, dict[str, object]] = {
    "亥": {"primary": "火", "reason": "亥月为冬，天寒地冻，调候首取火暖局", "applied": True},
    "子": {"primary": "火", "reason": "子月为冬，天寒地冻，调候首取火暖局", "applied": True},
    "丑": {"primary": "火", "reason": "丑月为冬末湿土，天寒，调候首取火暖局", "applied": True},
    "寅": {"primary": None, "reason": "寅月为初春，木旺寒暖适中，无固定调候", "applied": False},
    "卯": {"primary": None, "reason": "卯月为仲春，木旺寒暖适中，无固定调候", "applied": False},
    "辰": {"primary": "火", "reason": "辰月为湿土，调候偏喜火暖", "applied": True},
    "巳": {"primary": "水", "reason": "巳月为初夏，火旺燥热，调候首取水润局", "applied": True},
    "午": {"primary": "水", "reason": "午月为盛夏，火旺燥热，调候首取水润局", "applied": True},
    "未": {"primary": "水", "reason": "未月为夏末燥土，气候燥热，调候首取水润局", "applied": True},
    "申": {"primary": None, "reason": "申月为初秋，金旺气候偏燥，视寒暖微调", "applied": False},
    "酉": {"primary": None, "reason": "酉月为仲秋，金旺气候偏燥凉，视寒暖微调", "applied": False},
    "戌": {"primary": "水", "reason": "戌月为燥土，气候干燥，调候偏喜水润", "applied": True},
}

# 默认权重
DEFAULT_WEIGHTS: dict[str, object] = {
    "gan_weight": 1.0,
    "hidden_weights": (1.2, 0.5, 0.3),
    "month_branch_multiplier": 1.5,
    "day_branch_multiplier": 1.2,
}

# 专旺格名：日主五行 -> 格名
ZHUANWANG_NAMES: dict[str, str] = {"木": "曲直格", "火": "炎上格", "土": "稼穑格", "金": "从革格", "水": "润下格"}

DISCLAIMER = "命理分析仅供文化娱乐参考，不构成任何决策依据"
METHOD_DEFAULT = "扶抑法(默认权重)+调候"

PILLAR_KEYS: list[str] = ["year", "month", "day", "time"]
PILLAR_CN: dict[str, str] = {"year": "年", "month": "月", "day": "日", "time": "时"}


# ---------------------------------------------------------------------------
# 纯查表函数
# ---------------------------------------------------------------------------


def wuxing_relation(day_wx: str, other_wx: str) -> str:
    """返回 other_wx 相对 day_wx 的五行关系：同我/生我/我生/我克/克我。"""
    if day_wx == other_wx:
        return "同我"
    if SHENG[day_wx] == other_wx:
        return "我生"
    if KE[day_wx] == other_wx:
        return "我克"
    if SHENG[other_wx] == day_wx:
        return "生我"
    return "克我"


def ten_god(day_gan: str, target_gan: str) -> str:
    """以 day_gan 为日主，计算 target_gan 的十神。"""
    day_wx = GAN_WUXING[day_gan]
    target_wx = GAN_WUXING[target_gan]
    same = GAN_YINYANG[day_gan] == GAN_YINYANG[target_gan]
    if day_wx == target_wx:
        return "比肩" if same else "劫财"
    if SHENG[day_wx] == target_wx:
        return "食神" if same else "伤官"
    if KE[day_wx] == target_wx:
        return "偏财" if same else "正财"
    if KE[target_wx] == day_wx:
        return "七杀" if same else "正官"
    return "偏印" if same else "正印"


def star_category(day_wx: str, other_wx: str) -> str:
    """五行类别名：比劫 / 印星 / 食伤 / 财星 / 官杀。"""
    rel = wuxing_relation(day_wx, other_wx)
    return {"同我": "比劫", "生我": "印星", "我生": "食伤", "我克": "财星", "克我": "官杀"}[rel]


def jiazi_index(gan: str, zhi: str) -> int:
    """返回干支在六十甲子中的序号；非法组合抛 ValueError。"""
    for i, gz in enumerate(JIAZI):
        if gz == gan + zhi:
            return i
    raise ValueError(f"非法干支组合：{gan}{zhi}")


def nayin_for(gan: str, zhi: str) -> str:
    """纳音五行名。"""
    return NAYIN_30[jiazi_index(gan, zhi) // 2]


def xun_kong_for(gan: str, zhi: str) -> str:
    """旬空（空亡）两地支。"""
    idx = jiazi_index(gan, zhi)
    san = TIANGAN.index(gan)
    xun_start = idx - san  # 该旬起始（甲）在六十甲子中的序号
    return DIZHI[(xun_start + 10) % 12] + DIZHI[(xun_start + 11) % 12]


def di_shi_for(day_gan: str, zhi: str) -> str:
    """十二长生：以 day_gan 为基准，返回 zhi 所处长生十二宫。"""
    start = DIZHI.index(CHANG_SHENG_START[day_gan])
    z = DIZHI.index(zhi)
    step = (z - start) % 12 if GAN_YINYANG[day_gan] == "阳" else (start - z) % 12
    return CHANG_SHENG_SEQ[step]
