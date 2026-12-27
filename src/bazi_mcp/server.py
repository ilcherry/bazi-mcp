"""协议接入层：导入能力模块完成注册，并提供 main() 启动入口。"""

from __future__ import annotations

import logging
import os

from . import prompts, resources, tools  # noqa: F401  # 导入即注册
from .app import mcp

logger = logging.getLogger("bazi_mcp.server")

_SUPPORTED_TRANSPORTS = ("stdio", "streamable-http", "sse")


def main() -> None:
    """E1 启动入口：读环境变量 BAZI_MCP_TRANSPORT（默认 stdio）-> mcp.run()。"""
    logging.basicConfig(
        level=os.environ.get("BAZI_MCP_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    transport = os.environ.get("BAZI_MCP_TRANSPORT", "stdio").strip().lower() or "stdio"
    if transport == "streamable_http":
        transport = "streamable-http"
    if transport not in _SUPPORTED_TRANSPORTS:
        raise SystemExit(f"不支持的 BAZI_MCP_TRANSPORT：{transport}（可选 stdio / streamable-http / sse）")

    if transport == "stdio":
        logger.info("bazi-mcp starting (transport=stdio)")
        mcp.run(transport="stdio")
        return

    host = os.environ.get("BAZI_MCP_HOST", "127.0.0.1")
    port = int(os.environ.get("BAZI_MCP_PORT", "8000"))
    logger.info("bazi-mcp starting (transport=%s host=%s port=%s)", transport, host, port)
    mcp.run(transport=transport, host=host, port=port)


if __name__ == "__main__":
    main()
