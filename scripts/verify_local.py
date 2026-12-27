#!/usr/bin/env python3
"""verify_local.py：本地一键自检 bazi-mcp。

真实启动一个 MCP stdio 子进程（python -m bazi_mcp），用官方客户端 SDK 走完整协议握手，
校验 8 个 Tool、2 个 Prompt、1 个 Resource 及非法入参报错。全程不依赖外部网络。

用法：
    .venv/bin/python scripts/verify_local.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
BASE: dict[str, Any] = dict(year=1990, month=1, day=1, hour=8, minute=30, gender="male")

PASS = "  ✅"
FAIL = "  ❌"


class Checker:
    def __init__(self) -> None:
        self.failed = 0
        self.passed = 0

    def check(self, name: str, cond: bool, detail: str = "") -> None:
        if cond:
            self.passed += 1
            print(f"{PASS} {name}{('：' + detail) if detail else ''}")
        else:
            self.failed += 1
            print(f"{FAIL} {name}{('：' + detail) if detail else ''}")

    def summary(self) -> int:
        print(f"\n通过 {self.passed} 项，失败 {self.failed} 项")
        return 0 if self.failed == 0 else 1


async def run(c: Checker) -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "bazi_mcp"], cwd=str(ROOT), env=None)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            # 1. 握手
            init = await session.initialize()
            c.check("MCP 握手", init.server_info.name == "bazi-mcp", f"{init.server_info.name} {init.server_info.version}")

            # 2. tools/list
            tools = await session.list_tools()
            names = [t.name for t in tools.tools]
            expected = {
                "bazi_chart", "bazi_strength", "bazi_dayun", "bazi_liunian",
                "bazi_liuyue", "bazi_liuri", "bazi_transit", "bazi_full",
            }
            c.check("tools/list 返回 8 个 tool", len(names) == 8 and set(names) == expected, ", ".join(names))
            c.check(
                "8 个 tool 均有入参 schema 与描述",
                all(t.description and "year" in t.input_schema.get("properties", {}) for t in tools.tools),
            )

            async def call(name: str, args: dict[str, Any]) -> dict[str, Any]:
                r = await session.call_tool(name, args)
                if r.is_error:
                    raise RuntimeError(f"{name} 返回错误：{r.content[0].text}")
                return r.structured_content or {}

            # 3. 逐个调用 8 个 tool（基线盘 1990-01-01 08:30 男）
            d = await call("bazi_chart", BASE)
            c.check(
                "bazi_chart 四柱",
                d["four_pillars"] == {"year": "己巳", "month": "丙子", "day": "丙寅", "time": "壬辰"},
                " ".join(d["four_pillars"].values()),
            )
            c.check(
                "bazi_chart 胎元/命宫/身宫/神煞/免责声明",
                d["extras"]["tai_yuan"] == "丁卯" and d["extras"]["ming_gong"] == "丁丑"
                and d["extras"]["shen_gong"] == "己巳" and len(d["shensha"]) > 0 and "不构成" in d["meta"]["disclaimer"],
            )

            d = await call("bazi_strength", BASE)
            c.check(
                "bazi_strength 旺衰与喜用",
                d["verdict"]["level"] == "中和" if isinstance(d["verdict"], dict) else str(d["verdict"]) == "中和",
                f"喜用 {d['yong_shen']['yong']}/{d['yong_shen']['xi']}，忌 {d['yong_shen']['ji']}/{d['yong_shen']['chou']}",
            )
            c.check("bazi_strength 可解释字段", bool(d["reasons"]) and bool(d["method"]) and 0 < d["confidence"] <= 1,
                    f"method={d.get('method')} confidence={d.get('confidence')}")

            d = await call("bazi_dayun", BASE)
            c.check(
                "bazi_dayun 起运与大运",
                d["direction"] == "逆行" and d["start"]["start_desc"] == "8年3月10天"
                and d["start"]["start_solar"] == "1998-04-11" and d["dayun"][0]["gan_zhi"] == "乙亥",
                f"{d['direction']} {d['start']['start_desc']} 交运 {d['start']['start_solar']}，首运 {d['dayun'][0]['gan_zhi']}",
            )

            d = await call("bazi_liunian", {**BASE, "year_from": 2027, "year_to": 2029})
            gz = [it["gan_zhi"] for it in d["items"]]
            c.check("bazi_liunian 2027–2029 流年", gz == ["丁未", "戊申", "己酉"], " ".join(gz))

            d = await call("bazi_liuyue", {**BASE, "target_year": 2027})
            c.check("bazi_liuyue 2027 流月", len(d["items"]) == 12 and d["items"][0]["gan_zhi"] == "壬寅",
                    f"12 个月，首月 {d['items'][0]['gan_zhi']}（{d['items'][0].get('jieqi_start', '')} 起）")

            d = await call("bazi_liuri", {**BASE, "date_from": "2026-12-27"})
            c.check("bazi_liuri 2026-12-27 流日", d["items"][0]["gan_zhi"] == "乙亥", d["items"][0]["gan_zhi"])

            d = await call("bazi_transit", {**BASE, "target": "2027"})
            c.check(
                "bazi_transit 2027 岁运作用",
                d["target"]["gan_zhi"] == "丁未" and d["ten_god"]["gan"] == "劫财" and "effect" in d,
                f"十神 {d['ten_god']['gan']}，倾向 {d['effect'].get('label', '')}",
            )

            d = await call("bazi_full", BASE)
            c.check(
                "bazi_full 一站式汇总",
                "日主丙火" in d["summary"] and len(d["years"]) == 3 and d["current_dayun"] is not None,
                d["summary"],
            )

            # 4. 非法入参 → isError + 中文消息
            bad = await session.call_tool("bazi_chart", {**BASE, "month": 2, "day": 30})
            c.check(
                "非法日期返回 isError 与中文提示",
                bad.is_error is True and "非法公历日期" in bad.content[0].text,
                bad.content[0].text.replace("Error executing tool bazi_chart: ", ""),
            )

            # 5. prompts/list 与 prompts/get
            prompts = await session.list_prompts()
            pnames = [p.name for p in prompts.prompts]
            c.check("prompts/list 返回 2 个 Prompt", pnames == ["bazi_report", "bazi_period"], ", ".join(pnames))
            pr = await session.get_prompt("bazi_report", {"birth": "1990-01-01 08:30", "gender": "male", "focus": "事业"})
            text = pr.messages[0].content.text
            c.check(
                "prompts/get bazi_report 参数已填充",
                "1990-01-01 08:30" in text and "性别：男" in text and "关注方向：事业" in text and "$birth" not in text,
            )
            pr2 = await session.get_prompt("bazi_period", {"birth": "1990-01-01 08:30", "gender": "female", "period": "2027-03"})
            text2 = pr2.messages[0].content.text
            c.check("prompts/get bazi_period 参数已填充", "时段：2027-03" in text2 and "性别：女" in text2 and "$period" not in text2)

            # 6. resources/list 与 resources/read
            resources = await session.list_resources()
            uris = [str(r.uri) for r in resources.resources]
            c.check("resources/list 返回 bazi://docs/guide", uris == ["bazi://docs/guide"], ", ".join(uris))
            rr = await session.read_resource("bazi://docs/guide")
            gtext = rr.contents[0].text
            c.check("resources/read 返回指南文本", "入参约定" in gtext and "不构成任何决策依据" in gtext, f"{len(gtext)} 字符")


def main() -> int:
    c = Checker()
    print(f"启动服务：{sys.executable} -m bazi_mcp（cwd={ROOT}）\n")
    try:
        asyncio.run(run(c))
    except Exception as exc:  # noqa: BLE001
        print(f"\n{FAIL} 自检中断：{type(exc).__name__}: {exc}")
        return 1
    return c.summary()


if __name__ == "__main__":
    raise SystemExit(main())