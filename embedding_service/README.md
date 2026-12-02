# 本地 BGE-M3 OpenAI-compatible Embedding 服务

该服务使用 `FlagEmbedding.BGEM3FlagModel` 加载本地 `bge-m3`，Docker 镜像使用 CUDA 12.4 + PyTorch 2.5.1，并通过 GPU 推理，提供：

- `POST /v1/embeddings`：兼容 OpenAI Embeddings 请求格式；
- `GET /v1/models`：返回本地模型信息；
- `GET /healthz`：容器健康检查。

## 一键启动

Windows 用户可以双击 `start_embedding_service.bat`。脚本会自动使用 `embedding` Conda 环境、加载 `D:\model\bge-m3`，并以 CUDA + FP16 启动服务。

也可以在 PowerShell 执行：

```powershell
cd C:\Users\Administrator\Desktop\S03LearnSelf\L05_agentscope-learning\embedding_service
Set-ExecutionPolicy -Scope Process Bypass
.\start_embedding_service.ps1
```

启动后打开 [Swagger 文档](http://127.0.0.1:8000/docs) 可以直接测试接口。

## API 调用文档

### `POST /v1/embeddings`

请求体：

```json
{
  "model": "bge-m3",
  "input": ["发动机故障灯亮了", "检查发动机控制模块的通信线路"],
  "encoding_format": "float"
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `model` | string | 是 | 固定为 `bge-m3` |
| `input` | string 或 string[] | 是 | 一条或多条文本，批量最多 64 条 |
| `encoding_format` | string | 否 | `float` 或 `base64`，默认 `float` |
| `dimensions` | integer | 否 | BGE-M3 不支持该参数 |

服务使用 `normalize_embeddings=True`，因此 `embedding` 默认已经归一化，向量范数约等于 `1.0`。`usage` 仅用于兼容 OpenAI 返回结构，token 数是本地估算值。

### 健康检查和模型列表

```text
GET http://127.0.0.1:8000/healthz
GET http://127.0.0.1:8000/v1/models
```

### Python 调用

```powershell
python -m pip install openai
```

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="local-key",
)

result = client.embeddings.create(
    model="bge-m3",
    input=["发动机故障灯亮了", "检查发动机控制模块的通信线路"],
)

for item in result.data:
    print(item.index, len(item.embedding), item.embedding[:5])
```

### curl 调用

```powershell
$body = @{ model = "bge-m3"; input = "发动机故障灯亮了" } | ConvertTo-Json
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/embeddings `
  -ContentType "application/json" `
  -Body $body
```

默认输出 `float` 数组，模型加载时设置 `normalize_embeddings=True`，因此返回向量已归一化。服务不支持 `dimensions`，因为 BGE-M3 的输出维度由模型决定。`encoding_format=base64` 可返回 float32 二进制的 Base64 表示。

## Windows 11 + Docker Desktop + NVIDIA GPU

在 PowerShell 中执行：

```powershell
cd C:\Users\Administrator\Desktop\S03LearnSelf\L05_agentscope-learning\embedding_service
docker compose build
docker compose up -d
Invoke-RestMethod http://127.0.0.1:8000/healthz
```

先确认 Docker 可以访问 GPU：

```powershell
docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi
```

首次启动会把约 2.3 GB 的模型加载到 GPU 显存。RTX 3060 需要确认显存足够；如果显存不足，可把 `MODEL_MAX_LENGTH` 调小，或改用 CPU 配置。模型目录通过 `docker-compose.yml` 只读挂载：`D:/model/bge-m3 -> /models/bge-m3`。

## curl 调用

```powershell
$body = @{ model = "bge-m3"; input = @("发动机故障灯亮了", "检查通信线路") } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/embeddings -ContentType "application/json" -Body $body
```

## Python 调用

```powershell
pip install -r requirements-client.txt
python client_example.py
```

示例使用官方 `openai` Python client，只修改 `base_url` 即可。未设置 `EMBEDDING_API_KEY` 时，服务不校验 Authorization；设置后需要使用 `Bearer <key>`。

## 本地测试

```powershell
python -m pip install fastapi uvicorn httpx pytest pytest-asyncio numpy
python -m pytest -q
```

测试使用 FakeModel 验证接口契约，不会把 fake 结果当作真实 BGE-M3 推理结果。真实验证需要先完成 Docker 构建和启动，再调用上面的 curl 或 Python 示例。
