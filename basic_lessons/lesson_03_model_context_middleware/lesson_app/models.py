"""课程使用的可控 Model 与厂商适配器构造函数。"""

import base64
from collections.abc import AsyncGenerator
from typing import Any

from pydantic import BaseModel

from agentscope.credential import CredentialBase, DashScopeCredential, DeepSeekCredential, OpenAICredential
from agentscope.embedding import DashScopeEmbeddingModel, EmbeddingModelBase, EmbeddingResponse, EmbeddingUsage, OpenAIEmbeddingModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import Base64Source, DataBlock
from agentscope.model import ChatModelBase, ChatResponse, DeepSeekChatModel, StructuredResponse
from agentscope.tts import DashScopeCosyVoiceTTSModel, OpenAITTSModel, TTSModelBase, TTSResponse

from .config import LiveModelSettings


class ScriptedChatModel(ChatModelBase):
    """按预设响应工作并记录输入的 Chat Model。"""

    class Parameters(BaseModel):
        """本地模型不接受额外参数。"""

    def __init__(
        self,
        responses: list[ChatResponse | list[ChatResponse]],
        context_size: int = 160,
    ) -> None:
        super().__init__(credential=CredentialBase(), model="lesson-scripted-chat", parameters=self.Parameters(), stream=True, context_size=context_size)
        self.formatter = OpenAIChatFormatter()
        self.responses = list(responses)
        self.received_messages: list[list] = []

    async def _call_api(self, model_name: str, messages: list, **kwargs: Any) -> ChatResponse | AsyncGenerator[ChatResponse, None]:
        self.received_messages.append(list(messages))
        response = self.responses.pop(0)
        if isinstance(response, list):
            async def stream() -> AsyncGenerator[ChatResponse, None]:
                for item in response:
                    yield item
            return stream()
        return response

    async def _call_api_with_structured_output(self, model_name: str, messages: list, structured_model: type[BaseModel] | dict, **kwargs: Any) -> StructuredResponse:
        return StructuredResponse(content={"task_overview": "课程上下文压缩实验", "current_state": "旧消息已归纳", "important_discoveries": "summary 进入下一次模型输入", "next_steps": "保留最近上下文", "context_to_preserve": "租户标识保持隔离"})


class DeterministicEmbeddingModel(EmbeddingModelBase[str]):
    """用于验证批处理与并发的确定性 Embedding Model。"""

    def __init__(self, batch_size: int = 1) -> None:
        super().__init__(credential=CredentialBase(), model="lesson-deterministic-embedding", dimensions=3, parameters=self.Parameters(), context_size=128, batch_size=batch_size, max_retries=0, retry_delay=0)
        self.batches: list[list[str]] = []

    async def _call_api(self, inputs: list[str], **kwargs: Any) -> EmbeddingResponse:
        self.batches.append(list(inputs))
        return EmbeddingResponse(embeddings=[[float(len(text)), 1.0, 0.0] for text in inputs], usage=EmbeddingUsage(tokens=sum(len(text) for text in inputs), time=0))


class StreamingTTSModel(TTSModelBase):
    """返回两个音频增量块的本地 TTS Model。"""

    async def synthesize(self, text: str | None = None, **kwargs: Any) -> AsyncGenerator[TTSResponse, None]:
        async def stream() -> AsyncGenerator[TTSResponse, None]:
            for chunk, is_last in ((b"first", False), (b"second", True)):
                yield TTSResponse(content=DataBlock(source=Base64Source(data=base64.b64encode(chunk).decode("ascii"), media_type="audio/mpeg")), is_last=is_last)
        return stream()


def build_provider_adapters() -> tuple[DeepSeekChatModel, OpenAIEmbeddingModel, OpenAITTSModel]:
    """只构造厂商适配器，禁止在本函数中发起网络请求。"""
    chat = DeepSeekChatModel(credential=DeepSeekCredential(api_key="test-key", base_url="https://example.test"), model="deepseek-chat")
    credential = OpenAICredential(api_key="test-key", base_url="https://example.test")
    embedding = OpenAIEmbeddingModel(credential=credential, model="text-embedding-3-small", dimensions=1536)
    tts = OpenAITTSModel(credential=credential, model="tts-1")
    return chat, embedding, tts


def build_live_models(settings: LiveModelSettings) -> tuple[DeepSeekChatModel, DashScopeEmbeddingModel, DashScopeCosyVoiceTTSModel]:
    """按 .env 构造真实模型；构造本身不会发起请求。"""
    chat = DeepSeekChatModel(
        credential=DeepSeekCredential(api_key=settings.llm_api_key, base_url=settings.llm_url),
        model=settings.llm_model,
        stream=True,
        client_kwargs={"timeout": settings.llm_timeout_seconds},
    )
    credential = DashScopeCredential(api_key=settings.dashscope_api_key, base_url=settings.dashscope_url)
    embedding = DashScopeEmbeddingModel(
        credential=credential,
        model=settings.embedding_model,
        dimensions=1024,
    )
    if settings.tts_model.endswith("-flas"):
        raise RuntimeError(
            "DASHSCOPE_TTS_MODEL 可能少了末尾的 'h'；"
            "请检查是否应为 qwen-audio-3.0-tts-flash。",
        )
    tts = DashScopeCosyVoiceTTSModel(
        credential=credential,
        model=settings.tts_model,
        parameters=DashScopeCosyVoiceTTSModel.Parameters(voice=settings.tts_voice),
        stream=True,
    )
    return chat, embedding, tts
