"""将真实 DeepSeek 模型与模块 2 Toolkit 组合。"""

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import DeepSeekCredential
from agentscope.model import DeepSeekChatModel
from agentscope.tool import Toolkit

from .config import DeepSeekSettings


def build_deepseek_toolkit_agent(settings: DeepSeekSettings, toolkit: Toolkit) -> Agent:
    """创建能读取 Skill 并调用 Python/MCP Tool 的真实模型 Agent。"""
    model = DeepSeekChatModel(
        credential=DeepSeekCredential(api_key=settings.api_key, base_url=settings.base_url),
        model=settings.model,
        stream=True,
        client_kwargs={"timeout": settings.timeout_seconds},
    )
    return Agent(
        name="deepseek-toolkit-lesson-agent",
        system_prompt=(
            "你是汽车服务助手。先判断用户意图：故障诊断、配件查询或售后订单。"
            "处理这三类请求时，必须先调用 Skill 工具读取对应技能："
            "automotive-diagnosis、parts-recommendation 或 aftersales。"
            "然后只调用该技能中允许的 MCP Tool，并依据 Tool 结果用简洁中文回答。"
            "用户提供 VIN 时调用 normalize_vin。不要编造 Tool 未返回的事实。"
        ),
        model=model,
        toolkit=toolkit,
        react_config=ReActConfig(max_iters=settings.max_loop),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )
