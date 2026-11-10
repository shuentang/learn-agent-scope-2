"""真实 DeepSeek Agent 工厂。"""

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import DeepSeekCredential
from agentscope.model import DeepSeekChatModel
from agentscope.tool import Toolkit

from .config import DeepSeekSettings
from .tools import ConfirmWeatherTool


def build_deepseek_agent(
    settings: DeepSeekSettings,
    *,
    with_weather_tool: bool,
) -> Agent:
    """按 .env 构建使用真实 DeepSeek 模型的 Agent。"""
    model = DeepSeekChatModel(
        credential=DeepSeekCredential(
            api_key=settings.api_key,
            base_url=settings.base_url,
        ),
        model=settings.model,
        stream=True,
        client_kwargs={"timeout": settings.timeout_seconds},
    )
    tools = [ConfirmWeatherTool()] if with_weather_tool else []
    return Agent(
        name="deepseek-lesson-agent",
        system_prompt=(
            "你是 AgentScope 初级课程 Agent。需要查询天气时，必须调用 "
            "confirm_weather；收到 Tool 结果后，再用简洁中文说明结果。"
        ),
        model=model,
        toolkit=Toolkit(tools=tools),
        react_config=ReActConfig(max_iters=settings.max_loop),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )
