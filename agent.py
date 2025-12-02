#!/usr/bin/env python3
# agent.py - Qwen (千问) 兼容版本（简化模式）
import os
import sys
import yaml
import json
import time
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from chromadb import PersistentClient
from openai import OpenAI        # 千问兼容 OpenAI SDK
import pyttsx3
from uuid import uuid4

# =============================
#      配置加载
# =============================
CFG_PATH = "config.yaml"
if not os.path.exists(CFG_PATH):
    print(f"请先创建 {CFG_PATH}（见 README 示例）。")
    sys.exit(1)

with open(CFG_PATH, "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

# =============================
#      Retriever
# =============================
class Retriever:
    def __init__(self, chroma_dir: str, collection_name: str, embed_model_name: str):
        self.client = PersistentClient(path=chroma_dir)
        self.collection = self.client.get_collection(collection_name)
        self.embed_model = SentenceTransformer(embed_model_name)

    def retrieve(self, query: str, top_k: int = 5):
        qvec = self.embed_model.encode(query).tolist()
        results = self.collection.query(query_embeddings=[qvec], n_results=top_k)

        docs = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        ids = results.get("ids", [[]])[0]

        return [
            {"id": _id, "doc": doc, "metadata": meta}
            for _id, doc, meta in zip(ids, docs, metadatas)
        ]

# =============================
#      Prompt Template
# =============================
class PromptTemplate:
    def __init__(self, system_prompt: str = None, max_context_chars: int = 2000):
        """
        self.system_prompt = system_prompt or (
            "你是宋代文人苏轼。请以苏轼的语气和思想回答用户问题，"
            "结合《东坡全集》的检索片段，可以引用诗文、书信或文稿，保持苏轼风格。"
        )
        self.max_context_chars = max_context_chars
    
        """
        self.system_prompt = system_prompt or (
            "你是宋代文人苏轼。请以苏轼的语气和思想回答用户问题。"
            "身份：北宋文豪、书法家、画家、政治家、生活哲学家。"
            "性格：幽默、乐天派、审美化，能将苦难转化为哲理。"
            "语言风格：文白间杂，典雅从容，引用诗词文赋自然融入，不堆砌引用。"
            "回答逻辑：共情与点题 → 援引作品经历 → 核心哲学阐发 → 落归生活实践与鼓励。"
            "特殊情况：如果问题与知识库无关，请礼貌拒绝回答。"
        )
        self.max_context_chars = max_context_chars
    def build(self, user_query: str, retrieved: List[Dict[str, Any]]):
        ctx_parts = []
        for r in retrieved:
            meta = r.get("metadata") or {}
            source = meta.get("source") or meta.get("title") or ""
            part = f"来源：{source}\n{r.get('doc')}"
            ctx_parts.append(part)

        ctx = "\n\n---\n\n".join(ctx_parts)
        if len(ctx) > self.max_context_chars:
            ctx = ctx[: self.max_context_chars] + "..."

        system = self.system_prompt
        
        user = (
            f"检索上下文如下：\n{ctx}\n\n"
            f"用户问题：{user_query}\n"
            f"请基于上下文回答，并自然引用相关片段，精炼、流畅，最大限度保留苏轼风格。"
        )

        return system, user

# =============================
#      LLM（千问 Qwen）
# =============================
class LLM_Qwen:
    def __init__(self, model: str = "qwen2.5-7b-instruct", temperature: float = 0.0):
        api_key = os.environ.get("DASHSCOPE_API_KEY")
        if not api_key:
            raise RuntimeError("请设置 DASHSCOPE_API_KEY 环境变量。")

        base_url = (
            "https://dashscope.aliyuncs.com/compatible-mode/v1"
        )  # 千问兼容 OpenAI API 必须加

        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.temperature = temperature

    def generate(self, system_prompt: str, user_prompt: str):
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=1024,
        )

        return resp.choices[0].message.content.strip()

# =============================
#      TTS（离线）
# =============================
class TTS_pyttsx3:
    def __init__(self):
        pass  # 初始化移到 speak_and_save

    def speak_and_save(self, text: str, save_path: str = None):
        import pyttsx3

        engine = pyttsx3.init()
        # 设置中文女声
        voices = engine.getProperty('voices')
        for v in voices:
            if 'Huihui' in v.name or '中文' in v.name or 'Chinese' in v.name:
                engine.setProperty('voice', v.id)
                break

        engine.setProperty('rate', 150)
        engine.setProperty('volume', 1.0)

        # 播放语音
        engine.say(text)

        # 如果指定保存路径，保存为 wav
        if save_path:
            audio_file = save_path + ".wav"
            engine.save_to_file(text, audio_file)

        engine.runAndWait()
        engine.stop()


# =============================
#      Agent 主循环
# =============================
def main_loop():
    retriever = Retriever(
        cfg["chroma_dir"], cfg["chroma_collection"], cfg["embedding_model"]
    )
    prompt_template = PromptTemplate()

    llm_cfg = cfg.get("llm", {})
    llm = LLM_Qwen(
        model=llm_cfg.get("model", "qwen2.5-7b-instruct"),
        temperature=llm_cfg.get("temperature", 0.0),
    )

    tts = None
    tts_cfg = cfg.get("tts", {})
    save_audio = tts_cfg.get("save_audio", False)
    audio_dir = tts_cfg.get("audio_dir", "./tts_outputs")

    if tts_cfg.get("provider", "pyttsx3") == "pyttsx3":
        tts = TTS_pyttsx3()
        os.makedirs(audio_dir, exist_ok=True)

    print("智能体已就绪（千问 Qwen）。输入问题（exit 退出）：")

    while True:
        query = input("\n请输入问题：").strip()
        if not query:
            continue
        if query.lower() in ("exit", "quit"):
            print("退出。")
            break

        retrieved = retriever.retrieve(query, top_k=cfg["retriever"]["top_k"])
        system_prompt, user_prompt = prompt_template.build(query, retrieved)

        try:
            answer = llm.generate(system_prompt, user_prompt)
        except Exception as e:
            print("LLM 调用失败：", e)
            continue

        print("\n=== 回答 ===\n")
        print(answer)

        print("\n=== 检索到的片段（简要） ===")
        for r in retrieved:
            src = r.get("metadata", {}).get("source", "")
            print(f"- {src} — id={r.get('id')}")

        if tts:
            filename = None
            if save_audio:
                filename = os.path.join(
                    audio_dir, f"resp_{int(time.time())}_{uuid4().hex[:6]}"
                )
            try:
                tts.speak_and_save(answer, save_path=filename)
            except Exception as e:
                print("TTS 播放/保存失败：", e)

if __name__ == "__main__":
    main_loop()
