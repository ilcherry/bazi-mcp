"""公共夹具：基线命盘（1990-01-01 08:30 男）与默认配置。"""

from __future__ import annotations

import pytest

from bazi_mcp.chart import build_chart
from bazi_mcp.schemas import StrengthConfig
from bazi_mcp.strength import build_strength
from bazi_mcp.time_utils import resolve_birth
from bazi_mcp.validate import validate_input

BASE_KW = dict(year=1990, month=1, day=1, hour=8, minute=30, gender="male")


@pytest.fixture
def default_config() -> StrengthConfig:
    return StrengthConfig()


@pytest.fixture
def baseline_params():
    return validate_input(**BASE_KW)


@pytest.fixture
def baseline_birth(baseline_params):
    return resolve_birth(baseline_params)


@pytest.fixture
def baseline_chart(baseline_params, baseline_birth):
    return build_chart(baseline_params, baseline_birth)


@pytest.fixture
def baseline_strength(baseline_params, baseline_birth, baseline_chart):
    return build_strength(baseline_params, baseline_birth, baseline_chart)


def make_chart(year, month, day, hour, minute, gender="male", **kwargs):
    """辅助：构建完整 chart 字典（测试用）。"""
    include_shensha = kwargs.pop("include_shensha", True)
    params = validate_input(year=year, month=month, day=day, hour=hour, minute=minute, gender=gender, **kwargs)
    birth = resolve_birth(params)
    return params, birth, build_chart(params, birth, include_shensha=include_shensha)


def synthetic_chart(day_gan: str, pillars: list[tuple[str, str]]) -> dict:
    """由 [(gan, zhi), ...]（年→月→日→时）构造最小 chart 字典。"""
    keys = ["year", "month", "day", "time"]
    p = {
        k: {
            "gan": g,
            "zhi": z,
            "gan_zhi": g + z,
            "gan_wuxing": "",
            "zhi_wuxing": "",
            "hidden_gan": [],
            "hidden_zhi": [],
        }
        for k, (g, z) in zip(keys, pillars, strict=True)
    }
    return {
        "day_gan": day_gan,
        "day_zhi": pillars[2][1],
        "year_gan": pillars[0][0],
        "year_zhi": pillars[0][1],
        "month_gan": pillars[1][0],
        "month_zhi": pillars[1][1],
        "time_gan": pillars[3][0],
        "time_zhi": pillars[3][1],
        "pillars": p,
        "day_master": {"gan": day_gan},
    }
