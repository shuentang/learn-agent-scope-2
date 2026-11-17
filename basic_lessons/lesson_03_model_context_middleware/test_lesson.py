"""模块 3、4：Model、Context 和 Middleware 的离线验收。"""

import asyncio
from unittest import IsolatedAsyncioTestCase

from agentscope.agent import Agent, InjectionConfig
from agentscope.message import TextBlock, UserMsg
from agentscope.model import ChatResponse

from lesson_app.models import DeterministicEmbeddingModel, ScriptedChatModel, StreamingTTSModel, build_provider_adapters
from lesson_app.middleware import VehicleContext, VehicleContextMiddleware
from lesson_app.service import run_context_compression_scenario, run_middleware_scenario


class ModelContextMiddlewareLessonTest(IsolatedAsyncioTestCase):
    """全部测试均为离线 mock，不使用真实厂商凭据。"""

    async def test_provider_adapters_are_constructed_without_network(self) -> None:
        chat, embedding, tts = build_provider_adapters()
        self.assertEqual(chat.model, "deepseek-chat")
        self.assertEqual(embedding.dimensions, 1536)
        self.assertEqual(tts.model, "tts-1")

    async def test_embedding_batches_preserve_input_order(self) -> None:
        model = DeterministicEmbeddingModel(batch_size=1)
        response = await model(["刹车", "滤芯"])
        self.assertEqual(model.batches, [["刹车"], ["滤芯"]])
        self.assertEqual(response.embeddings, [[2.0, 1.0, 0.0], [2.0, 1.0, 0.0]])

    async def test_tts_stream_has_incremental_final_marker(self) -> None:
        model = StreamingTTSModel(credential=None, model="lesson-tts")
        responses = [item async for item in await model.synthesize("测试")]
        self.assertEqual([item.is_last for item in responses], [False, True])
        self.assertTrue(all(item.content.source.media_type == "audio/mpeg" for item in responses))

    async def test_empty_chat_stream_returns_empty_final_message(self) -> None:
        model = ScriptedChatModel(responses=[[]])
        agent = Agent(name="empty-stream", system_prompt="课程实验", model=model, injection_config=InjectionConfig(inject_runtime_state=False))
        result = await agent.reply(UserMsg(name="user", content="你好"))
        self.assertEqual(result.get_text_content(), "")

    async def test_context_compression_replaces_old_context_with_summary(self) -> None:
        summary, before, after = await run_context_compression_scenario()
        self.assertIn("旧消息已归纳", summary)
        self.assertLess(after, before)

    async def test_runtime_injection_reaches_model_input(self) -> None:
        model = ScriptedChatModel([ChatResponse(content=[TextBlock(text="完成")], is_last=True)])
        agent = Agent(name="runtime-injection", system_prompt="课程实验", model=model, injection_config=InjectionConfig(inject_runtime_state=True, timezone="Asia/Shanghai"))
        await agent.reply(UserMsg(name="user", content="注入运行时状态"))
        hint_text = "\n".join(
            str(block.hint)
            for message in model.received_messages[0]
            for block in message.get_content_blocks("hint")
        )
        self.assertIn("current-time", hint_text)

    async def test_middleware_order_and_tool_input_are_observable(self) -> None:
        text, trace = await run_middleware_scenario()
        self.assertEqual(text, "配件查询完成")
        self.assertEqual(trace[0], "reply:before")
        self.assertEqual(trace[-1], "reply:after")
        self.assertIn("acting:before:lookup_part", trace)
        self.assertEqual(trace.count("reasoning:before"), 2)

    async def test_vehicle_context_is_injected_into_every_model_call(self) -> None:
        model = ScriptedChatModel([
            ChatResponse(content=[TextBlock(text="第一轮")], is_last=True),
            ChatResponse(content=[TextBlock(text="第二轮")], is_last=True),
        ])
        vehicle = VehicleContext(
            make="Toyota",
            model="Camry",
            year=2020,
            engine="2.5L A25A-FKS",
        )
        agent = Agent(
            name="vehicle-context",
            system_prompt="你是汽车诊断助手。",
            model=model,
            middlewares=[VehicleContextMiddleware(vehicle)],
            injection_config=InjectionConfig(inject_runtime_state=False),
        )
        await agent.reply(UserMsg(name="user", content="第一次诊断"))
        await agent.reply(UserMsg(name="user", content="第二次诊断"))

        for messages in model.received_messages:
            injected = [
                message for message in messages
                if message.name == "vehicle_context"
            ]
            self.assertEqual(len(injected), 1)
            text = injected[0].get_text_content()
            self.assertIn("Camry", text)
            self.assertIn("A25A-FKS", text)
        self.assertFalse(
            any(message.name == "vehicle_context" for message in agent.state.context),
        )

    async def test_parallel_embedding_instances_do_not_share_batches(self) -> None:
        first, second = DeterministicEmbeddingModel(), DeterministicEmbeddingModel()
        await asyncio.gather(first(["A"]), second(["B"]))
        self.assertEqual(first.batches, [["A"]])
        self.assertEqual(second.batches, [["B"]])
