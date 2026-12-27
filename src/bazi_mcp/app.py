"""MCP Server 单例：协议接入层的核心对象。"""

from mcp.server.mcpserver import MCPServer

from . import __version__

INSTRUCTIONS = (
    "bazi-mcp 是确定性的八字排盘与命理分析计算服务（不调用大模型）。"
    "输入公历/农历出生时间与性别，输出四柱、藏干、十神、五行、纳音、十二长生、空亡、"
    "胎元命宫身宫、干支合冲刑害、神煞、旺衰喜用、起运大运小运、流年流月流日与岁运作用。"
    "所有干支、十神、喜忌、神煞的值必须来自工具返回，不要自行推算；"
    "断语与解读文案由客户端 LLM 结合 Prompt 模板生成。"
    "命理分析仅供文化娱乐参考，不构成任何决策依据。"
)

mcp = MCPServer("bazi-mcp", instructions=INSTRUCTIONS, version=__version__)
