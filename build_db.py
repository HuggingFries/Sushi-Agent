# build_db_cpu_full.py
from chromadb import PersistentClient
import json
from tqdm import tqdm
from sentence_transformers import SentenceTransformer

# 初始化持久化客户端
client = PersistentClient(path="./dongpo_chroma")

# 获取或创建集合
collection = client.get_or_create_collection("dongpo_collection")

# 载入 JSON
with open("sushi_knowledge.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# 初始化 embedding 模型（CPU 版）
embed_model = SentenceTransformer("shibing624/text2vec-base-chinese")

# 批量大小（CPU 上建议 32~64）
batch_size = 32

for i in tqdm(range(0, len(data), batch_size), desc="Embedding batches"):
    batch = data[i:i+batch_size]

    # 只保留非空内容
    batch = [item for item in batch if item['content'].strip()]
    if not batch:
        continue

    # 拼接 content + source
    texts = [f"{item['content']}（{item['metadata']['source']}）。" for item in batch]

    # 生成向量
    vectors = embed_model.encode(texts).tolist()

    # 处理 metadata，确保所有值都是 Chroma 支持的类型
    metadatas_fixed = []
    for item in batch:
        md = item['metadata'].copy()
        if isinstance(md.get("keywords"), list):
            # 将列表转成字符串，用空格分隔
            md["keywords"] = " ".join(md["keywords"])
        metadatas_fixed.append(md)

    # 写入 Chroma
    collection.add(
        ids=[item['metadata']['chunk_id'] for item in batch],
        documents=texts,
        metadatas=metadatas_fixed,
        embeddings=vectors
    )

print("《东坡全集》向量数据库构建完成。")
