# 初级模块 3 + 4：Model、Context、Middleware

本目录合并原课程的模块 3 和 4。默认离线 mock；传入 `--mode live` 后读取根目录 `.env`，调用 DeepSeek Chat、DashScope Embedding 与 CosyVoice TTS。

```powershell
cd agentscope
.venv/Scripts/python.exe -m unittest discover -s ../basic_lessons/lesson_03_model_context_middleware -p test_lesson.py -q
.venv/Scripts/python.exe ../basic_lessons/lesson_03_model_context_middleware/lesson.py
.venv/Scripts/python.exe ../basic_lessons/lesson_03_model_context_middleware/lesson.py --mode live
```

- Model：离线 mock 验证 Chat 流、Embedding 批处理和 TTS 增量块；真实模式调用 DeepSeek Chat、DashScope Embedding、CosyVoice TTS。
- Context：`Agent.compress_context()` 生成结构化 summary 并保留最近上下文；运行时状态注入会进入模型输入。
- Middleware：`on_reply`、`on_reasoning`、`on_acting` 的进入和退出顺序可观察；Tool 输入也可观察。
- `VehicleContextMiddleware`：在每次模型调用前临时注入车型、年款和发动机信息，不写入持久对话 context。

源码依据：`model/_base.py::ChatModelBase`、`embedding/_embedding_base.py::EmbeddingModelBase.__call__`、`tts/_tts_base.py::TTSModelBase.synthesize`、`agent/_agent.py::Agent.compress_context`、`_compress_context_impl`、`_inject_runtime_state`、`middleware/_base.py::MiddlewareBase`。
