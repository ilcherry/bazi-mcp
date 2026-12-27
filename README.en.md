<p align="center">
  <img src="https://raw.githubusercontent.com/ilcherry/bazi-mcp/main/assets/logo.png" alt="bazi-mcp logo" width="160">
</p>

<h1 align="center">bazi-mcp</h1>

<p align="center">A deterministic BaZi (Four Pillars of Destiny) MCP server — local-first, zero external dependencies</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-%E2%89%A53.11-3776AB?logo=python&logoColor=white" alt="Python >= 3.11">
  <img src="https://img.shields.io/badge/MCP-2.4-6E56CF" alt="MCP 2.4">
  <img src="https://img.shields.io/badge/tests-128%20passed-brightgreen" alt="128 tests passed">
  <img src="https://img.shields.io/badge/lint-ruff%20clean-brightgreen" alt="ruff clean">
  <img src="https://img.shields.io/badge/License-MIT-yellowgreen" alt="MIT License">
</p>

<p align="center"><a href="https://github.com/ilcherry/bazi-mcp/blob/main/README.md">简体中文</a> | <strong>English</strong></p>

---

## Overview

`bazi-mcp` is a Python implementation of a **deterministic** BaZi (Four Pillars of Destiny) calculation service exposed over the MCP protocol. It never calls an LLM, never accesses the network, and requires no API key. Clients pass a birth date/time and gender; the server returns structured JSON (four pillars, Ten Gods, hidden stems, strength verdict, favorable elements, luck cycles, annual/monthly/daily transits, and transit interactions). Narrative interpretation is left to the client LLM via the bundled prompt templates.

## Features

- **Complete capability set**: 8 Tools + 2 Prompts + 1 Resource covering charting, strength/yong-shen analysis, luck cycles, annual/monthly/daily transits, transit interactions, and a one-shot report.
- **Deterministic**: pure calculation on top of `lunar-python`; no LLM, no network, no database.
- **Explainable**: subjective judgments (strength, favorable elements) ship with `reasons`, `method`, and a `confidence` score.
- **Configurable conventions**: solar/lunar calendar (including leap months), true solar time correction by longitude, and late-Zi-hour day boundary rule (`zi_shi_rule`).
- **Engineered for reliability**: 128 pytest cases, clean ruff checks, both `stdio` and `streamable-http` transports verified end to end.

## Requirements

- Python ≥ 3.11 (tested on 3.14.7)
- Dependencies: `lunar-python==1.5.0`, `mcp>=2.4,<3`, `pydantic>=2`

## Quick Start

```bash
cd bazi-mcp
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

bazi-mcp                              # default: stdio
python -m bazi_mcp                    # equivalent module entry

# optional: streamable-http mode (127.0.0.1:8000 by default)
BAZI_MCP_TRANSPORT=streamable-http BAZI_MCP_HOST=127.0.0.1 BAZI_MCP_PORT=8000 bazi-mcp
```

| Environment variable | Default | Description |
|---|---|---|
| `BAZI_MCP_TRANSPORT` | `stdio` | Transport: `stdio` / `streamable-http` / `sse` |
| `BAZI_MCP_HOST` | `127.0.0.1` | Bind address for HTTP/SSE mode |
| `BAZI_MCP_PORT` | `8000` | Port for HTTP/SSE mode |
| `BAZI_MCP_LOG_LEVEL` | `INFO` | Log level (logs go to stderr) |

## Client Configuration

Third parties do **not** need to clone the repo or fill in any local absolute path. Pick one of the options below (stdio is the default, no extra arguments needed).

**Option 1: run straight from GitHub with uvx (no install, works today)**

Install [uv](https://docs.astral.sh/uv/) first (it ships `uvx`): `curl -LsSf https://astral.sh/uv/install.sh | sh` on macOS / Linux, or see the docs for Windows. Then configure your client:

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

`uvx` creates an isolated environment, installs dependencies and caches them: the first launch is a bit slower, later ones start instantly, and uninstalling is just deleting this config block. Pin a release by appending a tag: `git+https://github.com/ilcherry/bazi-mcp.git@v0.1.0`.

**Option 2: install from PyPI (simplest once published)**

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

Or install it globally so the command is simply `bazi-mcp`:

```bash
pipx install bazi-mcp        # or: uv tool install bazi-mcp / pip install bazi-mcp
```

**Option 3: local source + virtualenv (developers)**

```bash
cd bazi-mcp && python3 -m venv .venv && source .venv/bin/activate && pip install -e .
```

```json
{
  "mcpServers": {
    "bazi": {
      "command": "/absolute/path/to/bazi-mcp/.venv/bin/bazi-mcp",
      "args": []
    }
  }
}
```

Or use the module entry point: `command` = `/absolute/path/to/bazi-mcp/.venv/bin/python`, `args` = `["-m", "bazi_mcp"]`.

**Option 4: streamable-http (remote / containerized, nothing to install on the client)**

Deploy the server and start it in HTTP mode:

```bash
BAZI_MCP_TRANSPORT=streamable-http BAZI_MCP_HOST=0.0.0.0 BAZI_MCP_PORT=8000 bazi-mcp
```

Clients that support remote MCP servers can then use `"url": "https://your-domain/mcp"` (or `http://127.0.0.1:8000/mcp` locally). Note: HTTP mode currently has no authentication — put it behind an authenticating reverse proxy or gateway before exposing it publicly.

## Shared Parameters (all 8 Tools)

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `year` | int | yes | — | 1900–2100; lunar year when `calendar="lunar"` |
| `month` | int | yes | — | 1–12 |
| `day` | int | yes | — | Validated against month length (solar) or actual lunar month length |
| `hour` | int | yes | — | 0–23 |
| `minute` | int | yes | — | 0–59 |
| `gender` | str | yes | — | `"male"` or `"female"` only |
| `calendar` | str | no | `"solar"` | `"solar"` or `"lunar"` |
| `lunar_leap` | bool | no | `false` | Lunar only; the given year must actually have that leap month |
| `longitude` | float \| null | no | `null` | Birth longitude in degrees east (-180–180); enables true solar time correction |
| `zi_shi_rule` | int | no | `2` | `2` = late Zi hour keeps the current day pillar; `1` = advances to next day |

- Input time is interpreted as Beijing time (UTC+8).
- When true solar time correction crosses midnight, the chart is recomputed with the corrected date and reported in `input` (`true_solar_time_used / offset_minutes / adjusted_time / crossed_day`).
- Every Tool result includes `input` (calculation basis) and `meta` (`zi_shi_rule / true_solar_time_used / method / disclaimer`). Invalid arguments return `isError: true` with a readable Chinese message.

## Tools (8)

| Tool | Description | Extra parameters | Result fields |
|---|---|---|---|
| `bazi_chart` | Four Pillars chart: stems/branches, hidden stems, Ten Gods, five elements, NaYin, twelve life stages, void branches, TaiYuan/TaiXi/MingGong/ShenGong, stem/branch interactions, ShenSha, solar terms | `include_shensha: bool = true` | `input, day_master, four_pillars, pillars, relations, extras, shensha, jieqi, meta` |
| `bazi_strength` | Strength and favorable elements: element counts and weighted scores, season/root/support factors, strength level, special patterns (follow/dominant), structure, seasonal adjustment (TiaoHou), Yong/Xi/Ji/Chou/Xian elements with reasons | `include_reasons: bool = true` | `wuxing_count, wuxing_score, factors, total_score, verdict, special, pattern, tiaohou, yong_shen, reasons, method, confidence, input, meta` |
| `bazi_dayun` | Luck cycles: starting age, start date, direction, each 10-year pillar with Ten God / year range / favorability, plus pre-luck XiaoYun | `count: int = 8` (1–10), `include_xiaoyun: bool = true` | `input, direction, start, dayun[], xiaoyun[], meta` |
| `bazi_liunian` | Annual transits over a year range: pillar, nominal age, Ten God, interactions with natal chart, favorability | `year_from: int \| null` (defaults to this year), `year_to: int \| null` (defaults to `year_from+9`, range ≤ 50 years) | `input, year_from, year_to, items[], meta` |
| `bazi_liuyue` | Monthly transits: 12 solar-term months of a Gregorian year with pillar, term start/end, Ten God, interactions, favorability | `target_year: int \| null` (defaults to this year) | `input, year, items[], meta` |
| `bazi_liuri` | Daily transits: one day or a range (max 31 days) with day pillar, Ten God, interactions, favorability | `date_from: str` (`YYYY-MM-DD`, required), `date_to: str \| null` | `input, date_from, date_to, items[], meta` |
| `bazi_transit` | Transit interaction: overlays a luck/annual/monthly/daily pillar onto the natal chart; computes Ten God, interactions, score delta on favorable elements, and tendency | `target: str` (required; `YYYY` / `YYYY-MM` / `YYYY-MM-DD` / `丁未` / `癸酉运`) | `input, target, ten_god, relations[], effect, meta` |
| `bazi_full` | One-shot report (default entry): chart summary, strength/yong-shen, luck cycles, current luck cycle, next N annual transits, and a Chinese summary | `years: int = 3` (1–10) | `input, summary, chart, strength, dayun, current_dayun, years[], meta` |

> The query year of `bazi_liuyue` is named `target_year` to avoid clashing with the shared birth-year parameter `year`.

## Prompts (2)

| Prompt | Arguments | Purpose |
|---|---|---|
| `bazi_report` | `birth` (`YYYY-MM-DD HH:MM`), `gender`, `focus` (default "综合"), `style` ("详细" / "简版") | Main chart reading template: instructs the model to fetch data via tools first, then render a fixed Markdown structure |
| `bazi_period` | `birth`, `gender`, `period` (`2027` / `2027-03` / `2027-03-15`), `topic` (default "综合") | Period reading template: natal essentials → transit pillar and Ten God → interactions → favorability score → dimension notes → reminders |

## Resources (1, optional)

- `bazi://docs/guide` (`bazi-guide`, `text/markdown`): parameter conventions, calculation rules, strength/yong-shen heuristics, field dictionary, and disclaimer. Holds no chart results.

## Example

**Tool call**

```json
{
  "name": "bazi_full",
  "arguments": {
    "year": 1990, "month": 1, "day": 1, "hour": 8, "minute": 30, "gender": "male", "years": 3
  }
}
```

**Result summary (1990-01-01 08:30, male)**

- Four pillars: **己巳 丙子 丙寅 壬辰**, day master 丙火; TaiYuan 丁卯, MingGong 丁丑, ShenGong 己巳
- Strength: balanced; structure: Direct Officer; favorable 火/木, unfavorable 金/土
- Luck start: age 9 (8 years, 3 months, 10 days), reverse direction, start date 1998-04-11; current cycle 癸酉 (2018–2027)
- Next three years: 2027 丁未 (slightly favorable), 2028 戊申 (unfavorable), 2029 己酉 (unfavorable)

**Sample conversation**

> User: Read the BaZi chart for a male born 1990-01-01 at 08:30, and tell me the favorable elements and the outlook for 2027–2029.
>
> Client LLM: calls `bazi_full(year=1990, month=1, day=1, hour=8, minute=30, gender="male", years=3)` and renders the reading with the `bazi_report` template.

## Local Verification

```bash
# 1) Protocol-level smoke check: spawns a real stdio subprocess and validates handshake, 8 Tools, 2 Prompts, 1 Resource, invalid input (19 checks)
.venv/bin/python scripts/verify_local.py

# 2) Unit tests and regression (128 cases)
.venv/bin/pytest -q

# 3) Lint and format check
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests

# 4) Visual debugging (MCP Inspector; needs network on first run)
npx -y @modelcontextprotocol/inspector .venv/bin/bazi-mcp
```

## Development & Testing

```bash
pip install -e ".[dev]"
pytest              # unit tests + regression + protocol smoke
ruff check src tests
ruff format --check src tests
```

Test coverage: `test_validate.py`, `test_time_utils.py`, `test_chart.py`, `test_strength.py`, `test_transit.py`, `test_tools.py`, `test_mcp_protocol.py`. The fixed regression baseline is a male born 1990-01-01 08:30.

## Project Structure

```text
bazi-mcp/
├── pyproject.toml
├── README.md               # Simplified Chinese documentation
├── README.en.md            # English documentation (this file)
├── .gitignore
├── assets/
│   └── logo.png            # Project logo
├── scripts/
│   └── verify_local.py     # protocol-level local smoke check
├── src/bazi_mcp/
│   ├── __init__.py         # version
│   ├── __main__.py         # python -m bazi_mcp entry
│   ├── app.py              # MCPServer singleton
│   ├── server.py           # main() entry (transport selection)
│   ├── tools.py            # T1–T8 tools
│   ├── prompts.py          # P1–P2 prompts
│   ├── resources.py        # R1 guide resource
│   ├── schemas.py          # Pydantic models
│   ├── constants.py        # stems/branches/elements/hidden stems/Ten Gods/ShenSha tables
│   ├── validate.py         # input validation
│   ├── time_utils.py       # time parsing, true solar time, Zi-hour rule, four pillars
│   ├── chart.py            # chart, Ten Gods, hidden stems, NaYin, relations, ShenSha, extras
│   ├── strength.py         # strength, structure, TiaoHou, favorable elements
│   ├── transit.py          # luck cycles, XiaoYun, annual/monthly/daily transits, interactions
│   └── report.py           # one-shot report aggregation
└── tests/
    ├── conftest.py
    └── test_*.py           # 7 test files, 128 cases
```

## Implementation Notes & Deviations

- **`target_year` naming**: the query year of `bazi_liuyue` is named `target_year`, because the design document's `year` collides with the shared birth-year parameter.
- **`structured_output=True`**: enabled on all 8 Tools. With mcp 2.4.1, a bare `dict` return annotation does not produce `structuredContent` by default; enabling it returns both a JSON text block and `structuredContent`.
- **Required parameters**: `date_from` (`bazi_liuri`) and `target` (`bazi_transit`) are required and placed after `gender`, before the optional parameters.
- **List results**: `bazi_dayun / bazi_liunian / bazi_liuyue / bazi_liuri` use the `{input, ..., items, meta}` envelope.
- **Extra fields**: `bazi_dayun.start` carries `sect`; `bazi_full.meta` carries `current_year / years_from / years_to`.

## Disclaimer

BaZi analysis is provided for cultural entertainment only and must not be used as a basis for any decision.

## Publishing to PyPI (maintainers)

One-time setup before the first release: add a Trusted Publisher at <https://pypi.org/manage/account/publishing/> with PyPI Project Name `bazi-mcp`, Owner `ilcherry`, Repository `bazi-mcp`, Workflow name `publish.yml`, Environment name `pypi`. After that, every release is just:

```bash
git tag v0.1.0 && git push origin v0.1.0
```

GitHub Actions (`.github/workflows/publish.yml`) runs the tests, builds with `uv build`, and publishes to PyPI over OIDC — no tokens stored in the repo. Verify with `uvx bazi-mcp`. Note PyPI does not render relative image paths, so the README logo points to `raw.githubusercontent.com`; make sure `assets/logo.png` is committed.

## License

MIT — see [LICENSE](LICENSE).