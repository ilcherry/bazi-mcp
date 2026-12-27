<p align="center">
  <img src="https://raw.githubusercontent.com/ilcherry/bazi-mcp/main/assets/logo.png" alt="bazi-mcp logo" width="160">
</p>

<h1 align="center">bazi-mcp</h1>

<p align="center">基于 MCP（Model Context Protocol）的八字排盘与命理分析服务 · 确定性计算、本地运行、零外部依赖</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-%E2%89%A53.11-3776AB?logo=python&logoColor=white" alt="Python >= 3.11">
  <img src="https://img.shields.io/badge/MCP-2.4-6E56CF" alt="MCP 2.4">
  <img src="https://img.shields.io/badge/tests-128%20passed-brightgreen" alt="128 tests passed">
  <img src="https://img.shields.io/badge/lint-ruff%20clean-brightgreen" alt="ruff clean">
  <img src="https://img.shields.io/badge/License-MIT-yellowgreen" alt="MIT License">
</p>

<p align="center"><strong>简体中文</strong> | <a href="https://github.com/ilcherry/bazi-mcp/blob/main/README.en.md">English</a></p>

---

## 项目简介

`bazi-mcp` 用 Python 实现，把"排八字"做成一个**不调用大模型、不联网、可解释**的确定性计算服务：客户端传入出生时间与性别，服务返回结构化 JSON（四柱、十神、藏干、旺衰、喜用神、大运、流年、流月、流日、岁运作用等）；断语与解读文案由客户端 LLM 结合内置 Prompt 模板生成。

## 功能特性

- **能力完整**：8 个 Tools + 2 个 Prompts + 1 个 Resource，覆盖排盘、旺衰喜用、大运、流年、流月、流日、岁运作用与一站式报告。
- **确定性计算**：不调用任何 LLM，不访问网络，不依赖数据库，不需要 API Key。
- **可解释**：旺衰、喜用神等主观判断附 `reasons`（判据）、`method`（方法）与 `confidence`（置信度）。
- **口径可控**：支持公历/农历（含闰月）、真太阳时校正（经度）、晚子时换日规则（`zi_shi_rule`）。
- **工程可靠**：128 个 pytest 用例、ruff 无告警；已实测 stdio 与 streamable-http 两种传输方式。

## 环境要求

- Python ≥ 3.11（实测 3.14.7）
- 依赖：`lunar-python==1.5.0`、`mcp>=2.4,<3`、`pydantic>=2`

## 快速开始

```bash
cd bazi-mcp
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 启动（默认 stdio）
bazi-mcp
# 或
python -m bazi_mcp

# 可选：streamable-http 模式（默认 127.0.0.1:8000）
BAZI_MCP_TRANSPORT=streamable-http BAZI_MCP_HOST=127.0.0.1 BAZI_MCP_PORT=8000 bazi-mcp
```

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `BAZI_MCP_TRANSPORT` | `stdio` | 传输方式：`stdio` / `streamable-http` / `sse` |
| `BAZI_MCP_HOST` | `127.0.0.1` | HTTP / SSE 模式监听地址 |
| `BAZI_MCP_PORT` | `8000` | HTTP / SSE 模式监听端口 |
| `BAZI_MCP_LOG_LEVEL` | `INFO` | 日志级别（日志输出到 stderr） |

## 接入 MCP 客户端

第三方使用**不需要克隆仓库，也不需要填本机绝对路径**，按下面任一方式配置即可（默认 stdio，无需额外参数）。

**方式一：uvx 从 GitHub 直接运行（免安装，现在就能用）**

本机需先有 [uv](https://docs.astral.sh/uv/)（自带 `uvx` 命令）：macOS / Linux 执行 `curl -LsSf https://astral.sh/uv/install.sh | sh`，Windows 见官方文档。客户端配置：

```json
{
  "mcpServers": {
    "bazi": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/ilcherry/bazi-mcp.git", "bazi-mcp"]
    }
  }
}
```

`uvx` 会自动建隔离环境、装依赖并缓存，首次启动稍慢，之后秒起；卸载只需删掉这段配置。需要锁定版本时在仓库地址后加 tag：`git+https://github.com/ilcherry/bazi-mcp.git@v0.1.0`。

**方式二：从 PyPI 安装（发布后最省事）**

```json
{
  "mcpServers": {
    "bazi": {
      "command": "uvx",
      "args": ["bazi-mcp"]
    }
  }
}
```

也可以全局常驻安装，装完命令直接就是 `bazi-mcp`：

```bash
pipx install bazi-mcp        # 或 uv tool install bazi-mcp / pip install bazi-mcp
```

**方式三：本地源码 + 虚拟环境（开发者）**

```bash
cd bazi-mcp && python3 -m venv .venv && source .venv/bin/activate && pip install -e .
```

```json
{
  "mcpServers": {
    "bazi": {
      "command": "/绝对路径/bazi-mcp/.venv/bin/bazi-mcp",
      "args": []
    }
  }
}
```

或者用模块方式启动：`command` 填 `/绝对路径/bazi-mcp/.venv/bin/python`，`args` 填 `["-m", "bazi_mcp"]`。

**方式四：streamable-http（远程 / 容器部署，客户端零安装）**

把服务部署到服务器并以 HTTP 模式启动：

```bash
BAZI_MCP_TRANSPORT=streamable-http BAZI_MCP_HOST=0.0.0.0 BAZI_MCP_PORT=8000 bazi-mcp
```

客户端支持远程 MCP 时直接配置 `"url": "https://你的域名/mcp"`（本机则 `http://127.0.0.1:8000/mcp`）。注意当前 HTTP 模式无鉴权，公网暴露前请在前面加一层带鉴权的反向代理或网关。

## 公共入参（8 个 Tool 共用）

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `year` | int | 是 | — | 1900–2100；`calendar="lunar"` 时为农历年 |
| `month` | int | 是 | — | 1–12 |
| `day` | int | 是 | — | 公历按当月天数校验；农历按该月实际天数校验 |
| `hour` | int | 是 | — | 0–23 |
| `minute` | int | 是 | — | 0–59 |
| `gender` | str | 是 | — | 仅 `"male"` / `"female"` |
| `calendar` | str | 否 | `"solar"` | `"solar"` 公历 / `"lunar"` 农历 |
| `lunar_leap` | bool | 否 | `false` | 仅农历有效；为 `true` 时该年必须有对应闰月 |
| `longitude` | float \| null | 否 | `null` | 出生地东经度数（-180–180）；非空启用真太阳时校正 |
| `zi_shi_rule` | int | 否 | `2` | `2`=晚子时日柱算当天；`1`=晚子时日柱算明天 |

- 输入时间统一按北京时间（UTC+8）理解。
- 启用真太阳时且跨日时，按校正后的日期重新排盘，并在返回的 `input` 中标注 `true_solar_time_used / offset_minutes / adjusted_time / crossed_day`。
- 每个 Tool 的返回都包含 `input`（口径信息）与 `meta`（`zi_shi_rule / true_solar_time_used / method / disclaimer`）；非法入参返回 `isError: true` 及中文错误消息。

## Tools（8 个）

| Tool | 说明 | 特有参数 | 返回字段 |
|---|---|---|---|
| `bazi_chart` | 四柱排盘：四柱干支、藏干、十神、五行、纳音、十二长生、空亡、胎元/胎息/命宫/身宫、干支合冲刑害、神煞、节气 | `include_shensha: bool = true` | `input, day_master, four_pillars, pillars, relations, extras, shensha, jieqi, meta` |
| `bazi_strength` | 旺衰与喜忌：五行个数与加权力量、得令/得地/得势、旺衰分级、从格/专旺判定、格局、调候、喜用/忌/仇/闲神及判据 | `include_reasons: bool = true` | `wuxing_count, wuxing_score, factors, total_score, verdict, special, pattern, tiaohou, yong_shen, reasons, method, confidence, input, meta` |
| `bazi_dayun` | 大运：起运岁数、交运日期、顺逆、每步大运干支/十神/起止年/喜忌，附起运前小运 | `count: int = 8`（1–10）、`include_xiaoyun: bool = true` | `input, direction, start, dayun[], xiaoyun[], meta` |
| `bazi_liunian` | 流年：年份区间的流年干支、虚岁、十神、与原局关系、喜忌 | `year_from: int \| null`（默认今年）、`year_to: int \| null`（默认 `year_from+9`，区间 ≤ 50 年） | `input, year_from, year_to, items[], meta` |
| `bazi_liuyue` | 流月：某公历年 12 个节气月干支、节气起止时间、十神、与原局关系、喜忌 | `target_year: int \| null`（默认今年） | `input, year, items[], meta` |
| `bazi_liuri` | 流日：某天或区间（最多 31 天）的日干支、十神、与原局关系、喜忌 | `date_from: str`（`YYYY-MM-DD`，必填）、`date_to: str \| null` | `input, date_from, date_to, items[], meta` |
| `bazi_transit` | 岁运作用：把大运/流年/流月/流日干支叠加原局，算十神、合冲刑害、喜用加减分与综合倾向 | `target: str`（必填；`YYYY` / `YYYY-MM` / `YYYY-MM-DD` / `丁未` / `癸酉运`） | `input, target, ten_god, relations[], effect, meta` |
| `bazi_full` | 一站式聚合（默认入口）：排盘摘要、旺衰喜用、起运大运、当前大运、未来 N 年流年与中文总结 | `years: int = 3`（1–10） | `input, summary, chart, strength, dayun, current_dayun, years[], meta` |

> `bazi_liuyue` 的查询年份参数命名为 `target_year`，以免与公共出生年参数 `year` 重名。

## Prompts（2 个）

| Prompt | 参数 | 用途 |
|---|---|---|
| `bazi_report` | `birth`（`YYYY-MM-DD HH:MM`）、`gender`、`focus`（默认"综合"）、`style`（"详细" / "简版"） | 八字命盘解读主模板：引导模型先调工具取数，再按固定 Markdown 结构输出 |
| `bazi_period` | `birth`、`gender`、`period`（`2027` / `2027-03` / `2027-03-15`）、`topic`（默认"综合"） | 时段运势解读模板：原局要点 → 时段干支十神 → 合冲刑害 → 喜忌评分 → 维度提示 → 提醒 |

## Resources（1 个，可选）

- `bazi://docs/guide`（`bazi-guide`，`text/markdown`）：入参约定、计算口径、旺衰喜用规则、字段字典与免责声明；不承载排盘结果。

## 快速示例

**客户端调用**

```json
{
  "name": "bazi_full",
  "arguments": {
    "year": 1990, "month": 1, "day": 1, "hour": 8, "minute": 30, "gender": "male", "years": 3
  }
}
```

**返回摘要（1990-01-01 08:30 男）**

- 四柱：**己巳 丙子 丙寅 壬辰**，日主丙火；胎元丁卯、命宫丁丑、身宫己巳
- 旺衰：中和；格局正官格；喜用火木，忌金土
- 起运：9 岁（8 年 3 月 10 天），阴男逆行，交运 1998-04-11；当前行癸酉大运（2018–2027）
- 未来 3 年流年：2027 丁未（偏吉）、2028 戊申（凶）、2029 己酉（凶）

**示例对话**

> 用户：帮我排一下 1990 年 1 月 1 日早上 8:30 出生的男性八字，看五行喜忌和 2027–2029 年运势。
>
> 客户端 LLM：调用 `bazi_full(year=1990, month=1, day=1, hour=8, minute=30, gender="male", years=3)`，再按 `bazi_report` 模板生成命盘解读。

## 本地验证

```bash
# 1) 协议级一键自检：真实启动 stdio 子进程，校验握手、8 Tools、2 Prompts、1 Resource、非法入参（19 项）
.venv/bin/python scripts/verify_local.py

# 2) 单元测试与回归（128 个用例）
.venv/bin/pytest -q

# 3) 代码检查与格式检查
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests

# 4) 可视化调试（MCP Inspector，首次运行需联网）
npx -y @modelcontextprotocol/inspector .venv/bin/bazi-mcp
```

## 开发与测试

```bash
pip install -e ".[dev]"
pytest              # 单元测试 + 回归 + 协议冒烟
ruff check src tests
ruff format --check src tests
```

测试覆盖：`test_validate.py`、`test_time_utils.py`、`test_chart.py`、`test_strength.py`、`test_transit.py`、`test_tools.py`、`test_mcp_protocol.py`。固定回归基线为 1990-01-01 08:30 男。

## 项目结构

```text
bazi-mcp/
├── pyproject.toml
├── README.md               # 简体中文文档（本文件）
├── README.en.md            # English documentation
├── .gitignore
├── assets/
│   └── logo.png            # 项目 Logo
├── scripts/
│   └── verify_local.py     # 本地协议级自检脚本
├── src/bazi_mcp/
│   ├── __init__.py         # 版本号
│   ├── __main__.py         # python -m bazi_mcp 入口
│   ├── app.py              # MCPServer 单例
│   ├── server.py           # main() 启动入口（解析传输方式）
│   ├── tools.py            # T1–T8 八个 Tool
│   ├── prompts.py          # P1–P2 两个 Prompt
│   ├── resources.py        # R1 指南资源
│   ├── schemas.py          # Pydantic 数据模型
│   ├── constants.py        # 干支/五行/藏干/十神/神煞/调候/权重表
│   ├── validate.py         # 入参校验
│   ├── time_utils.py       # 时间解析、真太阳时、早晚子时、四柱
│   ├── chart.py            # 排盘、十神、藏干、纳音、关系、神煞、胎元命宫
│   ├── strength.py         # 旺衰、格局、调候、喜用神
│   ├── transit.py          # 大运、小运、流年、流月、流日、岁运作用
│   └── report.py           # 一站式报告汇总
└── tests/
    ├── conftest.py
    └── test_*.py           # 7 个测试文件，128 个用例
```

## 实现约定与差异说明

- **`target_year` 命名**：`bazi_liuyue` 的查询年份参数命名为 `target_year`（方案文档中与公共参数 `year` 重名，无法在同一签名中共存）。
- **`structured_output=True`**：8 个 Tool 显式开启；在 mcp 2.4.1 中裸 `dict` 返回注解默认不生成 `structuredContent`，开启后同时返回 JSON 文本块与 `structuredContent`。
- **必填参数顺序**：`bazi_liuri` 的 `date_from`、`bazi_transit` 的 `target` 为必填，位于 `gender` 之后、可选参数之前。
- **列表型返回**：`bazi_dayun / bazi_liunian / bazi_liuyue / bazi_liuri` 统一为 `{input, ..., items, meta}` 结构，便于携带口径字段与默认年份。
- **大运附加字段**：`bazi_dayun.start` 包含 `sect`（起运算法口径）；`bazi_full.meta` 包含 `current_year / years_from / years_to`。

## 免责声明

命理分析仅供文化娱乐参考，不构成任何决策依据。

## 发布到 PyPI（维护者）

首次发布前的一次性配置：在 <https://pypi.org/manage/account/publishing/> 添加 Trusted Publisher，`PyPI Project Name` 填 `bazi-mcp`，`Owner` 填 `ilcherry`，`Repository` 填 `bazi-mcp`，`Workflow name` 填 `publish.yml`，`Environment name` 填 `pypi`。之后每次发版只需：

```bash
git tag v0.1.0 && git push origin v0.1.0
```

GitHub Actions（`.github/workflows/publish.yml`）会自动跑测试 → `uv build` → 通过 OIDC 发布到 PyPI，无需在仓库里存 Token。发完用 `uvx bazi-mcp` 验证。注意 PyPI 页面不显示相对路径图片，README 里的 logo 已改为 `raw.githubusercontent.com` 绝对地址，`assets/logo.png` 需要提交进仓库。

## License

MIT，详见 [LICENSE](LICENSE)。