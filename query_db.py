# query_db_simple.py
from chromadb import PersistentClient
from sentence_transformers import SentenceTransformer

# 初始化持久化数据库
client = PersistentClient(path="./dongpo_chroma")
collection = client.get_collection("dongpo_collection")

# 初始化 embedding 模型（与建库一致）
embed_model = SentenceTransformer("shibing624/text2vec-base-chinese")

# 用户输入问题
query = input("请输入问题：")

# 将问题转为向量
query_vec = embed_model.encode(query).tolist()

# 向量检索 Top-7
results = collection.query(
    query_embeddings=[query_vec],
    n_results=7
)

# 输出检索结果
print("\n=== 检索结果 ===")
for i, (doc, _id) in enumerate(zip(results["documents"][0], results["ids"][0])):
    print(f"\n[{i+1}] chunk_id: {_id}")
    print(doc)
