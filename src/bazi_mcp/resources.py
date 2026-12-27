"""R1：可选 Resource `bazi://docs/guide`（口径说明，不承载任何排盘结果）。"""

from __future__ import annotations

from .app import mcp

GUIDE_TEXT = """# bazi-mcp 口径说明

## 1. 入参约定
- `year / month / day / hour / minute`：默认按公历（`calendar="solar"`）且为北京时间（UTC+8）；`calendar="lunar"` 时按农历年/月/日。
- `gender`：必填，仅 `"male"` / `"female"`，用于起运顺逆与虚岁计算。
- `lunar_leap`：仅农历有效；为 `true` 时该年必须有对应闰月，按闰月排盘；为 `false` 但该年恰有同名闰月时按平月处理，结果 `input.lunar_month_note` 会说明。
- `longitude`：出生地东经度数（西经为负，-180~180）。非空时启用真太阳时校正（经度差 + 均时差），校正后跨日则按校正后的日期重新排盘；结果 `input.true_solar_time_used / offset_minutes / adjusted_time / crossed_day` 标注。
- `zi_shi_rule`：1 或 2，直接透传 lunar-python `EightChar.setSect()`：
  - **2（默认）**：晚子时（23:00–23:59）日柱算当天，时柱按次日日干起时；
  - **1**：晚子时日柱算明天。
  两种口径下时柱相同，差异只在日柱。
- 年份支持范围 1900–2100，超出直接报错。

## 2. 计算口径
- 年柱：以立春换年（精确到交节时刻）；月柱：以十二「节」（立春、惊蛰、清明、立夏、芒种、小暑、立秋、白露、寒露、立冬、大雪、小寒）换月。
- 四柱、藏干、十神、纳音、十二长生、空亡、胎元/胎息/命宫/身宫、大运/小运/流年/流月均来自 lunar-python 1.5.0。
- 大运：阳男阴女顺行、阴男阳女逆行；`start_yun` 默认按天折起运（`getYun(gender, 1)`）；`DaYun[0]` 为起运前段（干支为空串），真实大运从 `DaYun[1]` 开始。
- 流年：按整年口径（取该年 7 月 1 日的精确年柱）；虚岁 = 流年 - 出生公历年 + 1。
- 流月：以立春为岁首的 12 个节气月（正月建寅），起止为该月「节」到下一节交节时刻。
- 流日：逐日取日柱，区间上限 31 天；流年区间上限 50 年；大运最多 10 步；`bazi_full.years` 1–10。
- target 解析：`YYYY`（流年）/`YYYY-MM`（流月，取 15 日所在节气月）/`YYYY-MM-DD`（流日）/`丁未`（干支）/`丙午运`（大运，可匹配起止年）。

## 3. 旺衰与喜用神规则说明（默认启发式，非唯一标准）
- 五行个数：四柱天干 4 字 + 地支藏干逐个计数。
- 加权力量：天干 1.0；藏干本气 1.2 / 中气 0.5 / 余气 0.3；月支整体 ×1.5，日支整体 ×1.2；归一化为百分比。
- 旺衰 = 得令(0–40) + 得地(0–35) + 得势(0–25)，满分 100：
  - 得令按「月支本气五行与日主关系」：同我 40 / 生我 30 / 我生 15 / 我克 10 / 克我 5；
  - 得地统计四支藏干中的比劫/印（本气 12/10，中气 8/6，余气 5/3），封顶 35；
  - 得势统计年/月/时干中的比劫/印（8/5），封顶 25；
  - 分级：≥80 身旺、65–79 偏旺、45–64 中和、30–44 偏弱、<30 身弱。
- 特殊格局复核：同类（比劫+印）占比 <10% 且日主无根 -> 从格（从财/从杀/从儿/从势）；同类占比 ≥55% 且同五行 ≥5 字或成同五行三合/三会 -> 专旺（曲直/炎上/稼穑/从革/润下）。
- 格局：月令本气透干取格；本气为比肩/劫财取建禄格/月刃格；本气不透看中气、余气透干；均不透以本气取格（置信度 0.5）；特殊格局覆盖。
- 调候：亥子丑与辰偏喜火，巳午未与戌偏喜水，寅卯申酉无固定调候。
- 喜用神：扶抑法按旺衰定候选五行，叠加透干/通根/得令加分与调候修正（+15）；用神=最高分候选，喜神=生用神者（或第二候选），忌神=候选外/受限池内最低分，仇神=生忌神者，闲神=其余。全部为启发式，输出带 `method / reasons / confidence`。
- 岁运作用：运干、运支本气分别按 用神+2 / 喜神+1 / 忌神-2 / 仇神-1 计分；运支冲原局日支或月支 -1、合原局日支或月支 +1；运干合去原局用神天干 -1。倾向：≥+3 吉、+1~+2 偏吉、0 平、-1~-2 偏凶、≤-3 凶。

## 4. 字段字典（常用）
- `pillars.{year,month,day,time}`：`gan, zhi, gan_zhi, gan_wuxing, zhi_wuxing, gan_yinyang, hidden_gan, hidden_wuxing, gan_ten_god, zhi_ten_gods, wuxing, nayin, di_shi, xun_kong`
- `relations[]`：`type`（天干五合/天干相冲/六合/三合/半合/三会/半会/六冲/六害/相刑/自刑）、`ganzhi`、`pillars`、`element`、`subtype`
- `shensha[]`：`name, pillars, based_on`（14 类：天乙贵人、文昌贵人、禄神、羊刃、桃花、驿马、华盖、将星、劫煞、亡神、魁罡、天德贵人、月德贵人、空亡）
- `strength`：`wuxing_count, wuxing_score, factors(de_ling/de_di/de_shi), verdict, special, pattern, tiaohou, yong_shen(yong/xi/ji/chou/xian), reasons, method, confidence`
- `dayun[]`：`gan_zhi, ten_god, start_age, end_age, start_year, end_year, xun_kong, relation_to_chart, favorability`
- `transit`：`target(level,label,gan_zhi), ten_god, relations, effect(score,label,items[{reason,delta}])`
- 时间字符串：`YYYY-MM-DD HH:MM` 或 `YYYY-MM-DD`；数值保留 1 位小数；字段名全部 snake_case。

## 5. 免责声明
命理分析仅供文化娱乐参考，不构成任何决策依据。
"""


@mcp.resource(
    "bazi://docs/guide",
    name="bazi-guide",
    description="bazi-mcp 口径说明：入参约定、计算口径、旺衰喜用规则、字段字典与免责声明",
    mime_type="text/markdown",
)
def bazi_guide() -> str:
    return GUIDE_TEXT
