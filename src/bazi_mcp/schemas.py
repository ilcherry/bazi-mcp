"""Pydantic 模型：入参、配置、内部结果与接口契约。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class BirthInput(BaseModel):
    """公共入参（8 个 tool 共用）。"""

    year: int
    month: int
    day: int
    hour: int
    minute: int
    gender: Literal["male", "female"]
    calendar: Literal["solar", "lunar"] = "solar"
    lunar_leap: bool = False
    longitude: float | None = None
    zi_shi_rule: Literal[1, 2] = 2
    lunar_month_note: str | None = None


class StrengthConfig(BaseModel):
    """旺衰/喜用算法配置（默认启发式，可调整）。"""

    gan_weight: float = 1.0
    hidden_weights: tuple[float, float, float] = (1.2, 0.5, 0.3)
    month_branch_multiplier: float = 1.5
    day_branch_multiplier: float = 1.2
    enable_tiaohou: bool = True
    enable_congge: bool = True
    dayun_sect: Literal[1, 2] = 1
    shensha_set: str = "default"


class BirthInfo(BaseModel):
    """解析后的出生信息（含 lunar-python 对象）。"""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    solar: Any  # lunar_python.Solar
    lunar: Any  # lunar_python.Lunar
    ec: Any  # lunar_python.EightChar
    input_params: BirthInput
    input_solar: str  # 原始输入对应的公历时间 "YYYY-MM-DD HH:MM"
    adjusted_time: str | None  # 启用真太阳时后的排盘时间
    true_solar_time_used: bool
    offset_minutes: float
    crossed_day: bool
    zi_shi_rule: int
    gender: str
    calendar: str
    lunar_date: str | None = None
    lunar_month_note: str | None = None
    jieqi: dict[str, Any] = Field(default_factory=dict)


class Pillar(BaseModel):
    """单柱细节。"""

    gan: str
    zhi: str
    gan_zhi: str
    gan_wuxing: str
    zhi_wuxing: str
    gan_yinyang: str
    hidden_gan: list[str]
    hidden_wuxing: list[str]
    gan_ten_god: str
    zhi_ten_gods: list[str]
    wuxing: str
    nayin: str
    di_shi: str
    xun_kong: str


class Relation(BaseModel):
    type: str
    ganzhi: list[str]
    pillars: list[str]
    element: str | None = None
    subtype: str | None = None


class Shensha(BaseModel):
    name: str
    pillars: list[str]
    based_on: str


class ChartResult(BaseModel):
    input: dict[str, Any]
    day_master: dict[str, Any]
    four_pillars: dict[str, str]
    pillars: dict[str, Pillar]
    relations: list[Relation]
    extras: dict[str, Any]
    shensha: list[Shensha]
    jieqi: dict[str, Any]


class StrengthResult(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    wuxing_count: dict[str, int]
    wuxing_score: dict[str, dict[str, float]]
    factors: dict[str, dict[str, Any]]
    total_score: float
    verdict: str
    special: str | None = None
    special_name: str | None = None
    pattern: dict[str, Any]
    tiaohou: dict[str, Any]
    yong_shen: dict[str, Any]
    reasons: list[str]
    method: str
    confidence: float


class DayunResult(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    direction: str
    start: dict[str, Any]
    dayun: list[dict[str, Any]]
    xiaoyun: list[dict[str, Any]] = Field(default_factory=list)


class LiunianItem(BaseModel):
    year: int
    gan_zhi: str
    age: int
    ten_god: str
    relations_to_natal: list[dict[str, Any]]
    favorability: dict[str, Any]
    da_yun_gan_zhi: str | None = None


class LiuyueItem(BaseModel):
    index: int
    month_cn: str
    gan_zhi: str
    jieqi_start: str
    jieqi_end: str
    ten_god: str
    favorability: dict[str, Any]


class LiuriItem(BaseModel):
    date: str
    gan_zhi: str
    ten_god: str
    relations_to_natal: list[dict[str, Any]]
    favorability: dict[str, Any]


class TransitTarget(BaseModel):
    level: str
    label: str
    gan_zhi: str
    extra: dict[str, Any] = Field(default_factory=dict)


class TransitEffectItem(BaseModel):
    reason: str
    delta: float


class TransitEffect(BaseModel):
    score: float
    label: str
    items: list[TransitEffectItem]


class FullReport(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    summary: str
    chart: dict[str, Any]
    strength: dict[str, Any]
    dayun: dict[str, Any]
    current_dayun: dict[str, Any] | None = None
    years: list[dict[str, Any]]
    meta: dict[str, Any]
