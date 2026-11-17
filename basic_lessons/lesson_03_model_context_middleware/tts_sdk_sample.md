# -*- coding: utf-8 -*-
import os
import dashscope

# 以下为华北2（北京）地域的配置，调用时请将"{WorkspaceId}"替换为真实的业务空间ID，各地域的配置不同。
client = dashscope.Client(
    # 若没有将API Key配置到环境变量中，请将下行替换为自己的API Key：api_key="sk-xxx"
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    workspace="{WorkspaceId}",
    region="cn-beijing",
)

# 非流式调用，返回音频URL
result = client.audio.tts.http.synthesize(
    "今天是个好日子，适合构建人们喜爱的产品！",
    model="qwen-audio-3.0-tts-flash",  # 更换模型时，需同步更换为对应版本的音色
    voice="longanhuan_v3.6",
    format="wav",
    sample_rate=24000,
)

# 获取音频URL
print(f"音频 URL: {result.audio_url}")
print(f"音频 ID: {result.audio_id}")
if result.audio_id:
    request_id = result.audio_id.removeprefix("audio_")
    print(f"请求 Id: {request_id}")
print(f"过期时间: {result.expires_at}")