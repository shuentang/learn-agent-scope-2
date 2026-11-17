"""通过 stdio 暴露汽车业务 MCP Tool，模拟独立远程服务。"""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations


def query_dtc(code: str) -> dict:
    """查询 DTC 故障码。"""
    data = {"P0302": {"description": "2 号气缸检测到失火", "possible_causes": ["火花塞", "点火线圈", "喷油器"]}}
    normalized = code.upper()
    result = data.get(normalized)
    if result is None:
        return {"code": normalized, "error": f"未找到故障码 {normalized}"}
    return {"code": normalized, **result}


def search_parts(keyword: str) -> dict:
    """查询候选配件类别。"""
    return {"keyword": keyword, "parts": ["火花塞", "点火线圈"], "fitment": "需要车型适配校验"}


def query_order(order_id: str) -> dict:
    """查询演示订单状态。"""
    return {"order_id": order_id, "status": "运输中", "source": "课程演示数据"}


mcp = MCPServer("Vehicle Service")
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False)
mcp.tool(description="查询汽车 DTC 故障码。", annotations=READ_ONLY)(query_dtc)
mcp.tool(description="查询候选汽车配件。", annotations=READ_ONLY)(search_parts)
mcp.tool(description="查询订单状态。", annotations=READ_ONLY)(query_order)


if __name__ == "__main__":
    mcp.run(transport="stdio")
