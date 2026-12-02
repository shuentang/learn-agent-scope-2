from openai import OpenAI


client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="local-key",  # 未设置 EMBEDDING_API_KEY 时可填写任意非空字符串
)

response = client.embeddings.create(
    model="bge-m3",
    input=["发动机故障灯亮了", "检查发动机控制模块的通信线路"],
)

print(len(response.data))
print(len(response.data[0].embedding))
print(response.data[0].embedding[:5])
