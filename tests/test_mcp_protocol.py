"""test_mcp_protocol.py：MCPServer 注册与协议级冒烟（tools/list、prompts/list、tools/call 等）。"""

from __future__ import annotations

import asyncio
import json

import pytest
from mcp.server.mcpserver.exceptions import ToolError

import bazi_mcp.server  # noqa: F401  # 导入即完成 tools/prompts/resources 注册
from bazi_mcp.app import mcp

EXPECTED_TOOLS = {
    "bazi_chart",
    "bazi_strength",
    "bazi_dayun",
    "bazi_liunian",
    "bazi_liuyue",
    "bazi_liuri",
    "bazi_transit",
    "bazi_full",
}
BASE_ARGS = {"year": 1990, "month": 1, "day": 1, "hour": 8, "minute": 30, "gender": "male"}


def _run(coro):
    return asyncio.run(coro)


def test_tools_list_has_8_tools_with_descriptions():
    tools = _run(mcp.list_tools())
    assert {t.name for t in tools} == EXPECTED_TOOLS
    assert len(tools) == 8
    for t in tools:
        assert t.description and len(t.description) > 10
        props = t.input_schema.get("properties", {})
        for required_param in ("year", "month", "day", "hour", "minute", "gender"):
            assert required_param in props
        required = set(t.input_schema.get("required", []))
        assert {"year", "month", "day", "hour", "minute", "gender"}.issubset(required)
        assert t.output_schema is not None
    by_name = {t.name: t for t in tools}
    assert "include_shensha" in by_name["bazi_chart"].input_schema["properties"]
    assert "include_reasons" in by_name["bazi_strength"].input_schema["properties"]
    assert "count" in by_name["bazi_dayun"].input_schema["properties"]
    assert "year_from" in by_name["bazi_liunian"].input_schema["properties"]
    assert "target_year" in by_name["bazi_liuyue"].input_schema["properties"]
    assert "date_from" in by_name["bazi_liuri"].input_schema["properties"]
    assert "target" in by_name["bazi_transit"].input_schema["properties"]
    assert "years" in by_name["bazi_full"].input_schema["properties"]
    # date_from / target 必填
    assert "date_from" in by_name["bazi_liuri"].input_schema["required"]
    assert "target" in by_name["bazi_transit"].input_schema["required"]


def test_prompts_list_has_2_prompts():
    prompts = _run(mcp.list_prompts())
    assert {p.name for p in prompts} == {"bazi_report", "bazi_period"}
    assert len(prompts) == 2
    by_name = {p.name: p for p in prompts}
    report_args = {a.name for a in by_name["bazi_report"].arguments}
    assert report_args == {"birth", "gender", "focus", "style"}
    period_args = {a.name for a in by_name["bazi_period"].arguments}
    assert period_args == {"birth", "gender", "period", "topic"}


def test_resources_list_contains_guide():
    resources = _run(mcp.list_resources())
    uris = {str(r.uri) for r in resources}
    assert "bazi://docs/guide" in uris
    guide = next(r for r in resources if str(r.uri) == "bazi://docs/guide")
    assert guide.name == "bazi-guide"
    assert guide.mime_type == "text/markdown"


def test_tools_call_bazi_chart():
    r = _run(mcp.call_tool("bazi_chart", BASE_ARGS))
    assert r.is_error is not True
    assert r.structured_content is not None
    data = r.structured_content
    assert data["four_pillars"] == {"year": "己巳", "month": "丙子", "day": "丙寅", "time": "壬辰"}
    # JSON 文本块与 structuredContent 一致
    text_block = r.content[0].text
    assert json.loads(text_block)["four_pillars"] == data["four_pillars"]


def test_tools_call_bazi_full():
    r = _run(mcp.call_tool("bazi_full", BASE_ARGS))
    assert r.is_error is not True
    data = r.structured_content
    assert "日主丙火" in data["summary"]
    assert len(data["years"]) == 3
    assert data["meta"]["disclaimer"]


def test_tools_call_invalid_returns_error():
    # 进程内直接调用 call_tool 会抛 ToolError；协议层转为 isError=true + 中文消息
    with pytest.raises(ToolError, match="非法公历日期：1990-02-30"):
        _run(mcp.call_tool("bazi_chart", {**BASE_ARGS, "month": 2, "day": 30}))
    with pytest.raises(ToolError, match="year 超出支持范围 1900–2100"):
        _run(mcp.call_tool("bazi_chart", {**BASE_ARGS, "year": 1800}))


def test_prompts_get_bazi_report():
    res = _run(mcp.get_prompt("bazi_report", {"birth": "1990-01-01 08:30", "gender": "male", "focus": "事业"}))
    assert len(res.messages) == 1
    msg = res.messages[0]
    assert msg.role == "user"
    text = msg.content.text
    assert "1990-01-01 08:30" in text
    assert "性别：男" in text
    assert "关注方向：事业" in text
    assert "详略：详细" in text
    assert "$birth" not in text and "$gender_label" not in text
    assert "bazi_full(years=3)" in text
    assert "八字命盘解读 · 1990-01-01 08:30 · 男" in text
    assert "事业维度解读" in text
    assert "不构成任何决策依据" in text


def test_prompts_get_bazi_period():
    res = _run(
        mcp.get_prompt(
            "bazi_period", {"birth": "1990-01-01 08:30", "gender": "female", "period": "2027-03", "topic": "财运"}
        )
    )
    text = res.messages[0].content.text
    assert "性别：女" in text
    assert "时段：2027-03" in text
    assert 'bazi_transit(target="2027-03")' in text
    assert "财运维度提示" in text
    assert "$period" not in text and "$topic" not in text


def test_read_resource_guide():
    contents = list(_run(mcp.read_resource("bazi://docs/guide")))
    assert len(contents) == 1
    text = contents[0].content
    assert "入参约定" in text
    assert "zi_shi_rule" in text
    assert "免责声明" in text
    assert "不构成任何决策依据" in text
