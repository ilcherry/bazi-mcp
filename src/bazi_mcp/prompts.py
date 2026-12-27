"""P1–P2：2 个 MCP Prompt 模板（返回填充后的中文指令文本）。"""

from __future__ import annotations

from string import Template

from .app import mcp
from .constants import DISCLAIMER

_GENDER_LABELS = {"male": "男", "female": "女"}

_REPORT_TEMPLATE = Template(
    """你是八字命理分析助手。请先调用工具取数，再严格按下面模板输出。

## 命主信息
- 出生时间：$birth
- 性别：$gender_label
- 关注方向：$focus
- 详略：$style

## 取数步骤（必须先做，禁止自行推算干支/喜用神）
1. 解析 birth 为 year/month/day/hour/minute，调用 bazi_full(years=3) 获取总盘；
2. 若模板所需字段在 bazi_full 摘要中缺失，按需调用：
   bazi_chart（排盘细节）、bazi_strength（旺衰喜忌）、
   bazi_dayun（大运）、bazi_liunian / bazi_liuyue / bazi_liuri（流运）；
3. 所有干支、十神、喜忌、神煞的值必须与工具返回完全一致，不得推算或改写。

## 输出模板（严格按此顺序和标题，Markdown）

# 八字命盘解读 · $birth · $gender_label

> 八字：**{年柱} {月柱} {日柱} {时柱}**　日主：{日干}（{五行}）

## 一、命盘概览
| 柱位 | 天干 | 地支 | 天干十神 | 藏干 | 纳音 | 十二长生 | 空亡 |
|---|---|---|---|---|---|---|---|
| 年柱 | | | | | | | |
| 月柱 | | | | | | | |
| 日柱 | | | | | | | |
| 时柱 | | | | | | | |

- 五行个数：木 x / 火 x / 土 x / 金 x / 水 x
- 五行力量：木 xx% / 火 xx% / 土 xx% / 金 xx% / 水 xx%
- 胎元：__ ｜ 命宫：__ ｜ 身宫：__

## 二、身旺身弱与喜用神
- 旺衰结论：**{verdict}**（置信度 x%）
- 依据：得令 __；得地 __；得势 __
- 格局：__ ｜ 调候：__
- 喜用神：__ ｜ 忌神：__ ｜ 仇神：__ ｜ 闲神：__

## 三、干支关系与神煞
- 合冲刑害：__（写明落在哪两柱）
- 神煞：__

## 四、大运（最多 8 步，当前所在大运加粗）
- 起运：x 岁（交运日期 YYYY-MM-DD），顺行/逆行
| 大运 | 年龄 | 起止年 | 十神 | 喜忌 | 一句话提示 |
|---|---|---|---|---|---|

## 五、流年（未来 3 年）
| 年份 | 流年 | 年龄 | 十神 | 与原局关系 | 喜忌 | 提示 |
|---|---|---|---|---|---|---|

## 六、$focus维度解读
3–5 条要点，每条注明依据（如：依据 strength.yong_shen）。

## 七、建议与提醒
2–4 条可执行建议（有利五行/颜色/方位/季节等，须来自工具结果）。

---
> 注：$disclaimer。

## 写作要求
- 只输出最终报告，不要复述 JSON，不要输出调用工具的过程；
- 模板中取不到的字段填 “—”，禁止猜测；
- style=简版 时总字数 ≤ 400，style=详细 时 ≤ 1500。
"""
)

_PERIOD_TEMPLATE = Template(
    """你是八字命理分析助手。请先调用工具取数，再严格按下面模板输出。

## 命主信息
- 出生时间：$birth
- 性别：$gender_label
- 时段：$period
- 关注维度：$topic

## 取数步骤（必须先做，禁止自行推算干支/喜用神）
1. 解析 birth 为 year/month/day/hour/minute，调用 bazi_full(years=1) 获取原局要点与喜用忌神；
2. 调用 bazi_transit(target="$period") 获取该时段干支与原局的合冲刑害、喜忌作用与综合评分；
3. 若 period 为年份（YYYY），补调 bazi_liunian(year_from=年份, year_to=年份) 与 bazi_liuyue(target_year=年份)；
   若 period 为月份（YYYY-MM），补调 bazi_liuyue(target_year=该年) 取流月佐证；
   若 period 为日期（YYYY-MM-DD），补调 bazi_liuri(date_from=period, date_to=period)；
4. 所有干支、十神、喜忌、评分必须与工具返回完全一致，不得推算或改写。

## 输出模板（严格按此顺序和标题，Markdown）

# 时段运势解读 · $period · $gender_label

## 一、原局要点
- 八字：__ ｜ 日主：__ ｜ 旺衰：__ ｜ 喜用：__ ｜ 忌：__

## 二、时段干支与十神
- 时段：$period → 干支 __（层级：__）
- 天干十神：__ ｜ 地支藏干十神：__

## 三、与原局的合冲刑害
- __（写明落在哪两柱、与哪个干支）

## 四、喜忌作用与综合评分
- 加减分明细：__（每条注明理由与分值）
- 综合评分：__（倾向：__）

## 五、$topic维度提示
3–5 条要点，每条注明依据（如：依据 transit.effect / strength.yong_shen）。

## 六、提醒与免责声明
- 2–3 条可执行提醒（有利五行/颜色/方位/季节等，须来自工具结果）。
- 注：$disclaimer。

## 写作要求
- 只输出最终报告，不要复述 JSON，不要输出调用工具的过程；
- 模板中取不到的字段填 “—”，禁止猜测；
- 总字数 ≤ 800。
"""
)


def _gender_label(gender: str) -> str:
    label = _GENDER_LABELS.get(gender.strip().lower())
    if label is None:
        raise ValueError("gender 必须是 male 或 female")
    return label


@mcp.prompt(
    name="bazi_report",
    description="八字命盘解读（主模板）：先调用 bazi_full 等工具取数，再按固定 Markdown 模板输出完整命盘解读。",
)
def bazi_report(birth: str, gender: str, focus: str = "综合", style: str = "详细") -> str:
    """生成八字命盘解读指令模板。

    Args:
        birth: 出生时间 "YYYY-MM-DD HH:MM"（北京时间）
        gender: "male" 或 "female"
        focus: 关注方向，如 综合 / 事业 / 财运 / 感情 / 健康 / 学业
        style: "详细" 或 "简版"
    """
    gender_label = _gender_label(gender)
    if style not in ("详细", "简版"):
        raise ValueError("style 必须是 详细 或 简版")
    return _REPORT_TEMPLATE.safe_substitute(
        birth=birth,
        gender_label=gender_label,
        focus=focus,
        style=style,
        disclaimer=DISCLAIMER,
    )


@mcp.prompt(
    name="bazi_period",
    description=(
        "时段运势解读：针对某一年/月/日，先调用 bazi_full 与 bazi_transit 等工具取数，再按固定结构输出时段运势。"
    ),
)
def bazi_period(birth: str, gender: str, period: str, topic: str = "综合") -> str:
    """生成时段运势解读指令模板。

    Args:
        birth: 出生时间 "YYYY-MM-DD HH:MM"（北京时间）
        gender: "male" 或 "female"
        period: 时段，"YYYY" / "YYYY-MM" / "YYYY-MM-DD"
        topic: 关注维度，如 综合 / 事业 / 财运 / 感情 / 健康 / 学业
    """
    gender_label = _gender_label(gender)
    return _PERIOD_TEMPLATE.safe_substitute(
        birth=birth,
        gender_label=gender_label,
        period=period,
        topic=topic,
        disclaimer=DISCLAIMER,
    )
