"""课程场景的 Pydantic 输出契约。"""

from pydantic import BaseModel, Field


class WeatherReport(BaseModel):
    """真实模型通过内置结构化输出 Tool 返回的结果。"""

    city: str
    temperature_celsius: float
    source: str = Field(description="数据来源说明")


class LiveRunResult(BaseModel):
    """一次课程场景的可观察结果。"""

    scenario: str
    reply_id: str
    text: str
    event_types: list[str]
