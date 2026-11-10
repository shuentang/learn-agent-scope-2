"""模块 1 的配置、真实模型装配和 HITL Tool 测试。"""

import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

from agentscope.permission import PermissionBehavior, PermissionContext

from lesson_app.config import DeepSeekSettings, load_env_file
from lesson_app.model_factory import build_deepseek_agent
from lesson_app.schemas import WeatherReport
from lesson_app.tools import ConfirmWeatherTool


class ReActAgentLessonTest(IsolatedAsyncioTestCase):
    """不调用网络的课程测试。"""

    async def test_settings_reads_required_deepseek_fields(self) -> None:
        with TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text(
                "LLM_URL=https://example.test\n"
                "LLM_API_KEY=test-key\n"
                "LLM_MODEL=deepseek-chat\n"
                "LLM_TIMEOUT_SECONDS=10\n"
                "AGENT_MAX_LOOP=3\n",
                encoding="utf-8",
            )
            keys = (
                "LLM_URL",
                "LLM_API_KEY",
                "LLM_MODEL",
                "LLM_TIMEOUT_SECONDS",
                "AGENT_MAX_LOOP",
            )
            previous = {key: os.environ.pop(key, None) for key in keys}
            try:
                settings = DeepSeekSettings.from_env(env_path)
            finally:
                for key, value in previous.items():
                    if value is not None:
                        os.environ[key] = value
                    else:
                        os.environ.pop(key, None)
            self.assertEqual(settings.model, "deepseek-chat")
            self.assertEqual(settings.max_loop, 3)

    async def test_process_environment_has_priority_over_env_file(self) -> None:
        with TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text("LESSON_TEST_VALUE=file-value\n", encoding="utf-8")
            os.environ["LESSON_TEST_VALUE"] = "process-value"
            self.addCleanup(os.environ.pop, "LESSON_TEST_VALUE", None)
            load_env_file(env_path)
            self.assertEqual(os.environ["LESSON_TEST_VALUE"], "process-value")

    async def test_hitl_tool_requests_confirmation(self) -> None:
        tool = ConfirmWeatherTool()
        decision = await tool.check_permissions({}, PermissionContext())
        self.assertEqual(decision.behavior, PermissionBehavior.ASK)
        self.assertFalse(tool.is_read_only)

    async def test_real_agent_uses_deepseek_model_and_toolkit(self) -> None:
        settings = DeepSeekSettings(
            base_url="https://example.test",
            api_key="test-key",
            model="deepseek-chat",
            timeout_seconds=10,
            max_loop=3,
            log_level="INFO",
        )
        agent = build_deepseek_agent(settings, with_weather_tool=True)
        self.assertEqual(agent.model.model, "deepseek-chat")
        self.assertIsNotNone(await agent.toolkit.get_tool("confirm_weather"))

    async def test_weather_report_validates_structured_output(self) -> None:
        report = WeatherReport.model_validate(
            {"city": "Hangzhou", "temperature_celsius": 25.0, "source": "课程模拟数据"},
        )
        self.assertEqual(report.temperature_celsius, 25.0)

    async def test_parallel_agent_construction_is_isolated(self) -> None:
        settings = DeepSeekSettings(
            base_url="https://example.test",
            api_key="test-key",
            model="deepseek-chat",
            timeout_seconds=10,
            max_loop=3,
            log_level="INFO",
        )
        first, second = await asyncio.gather(
            asyncio.to_thread(build_deepseek_agent, settings, with_weather_tool=False),
            asyncio.to_thread(build_deepseek_agent, settings, with_weather_tool=False),
        )
        self.assertIsNot(first, second)
        self.assertIsNot(first.state, second.state)
