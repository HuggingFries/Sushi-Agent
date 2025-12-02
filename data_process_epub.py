import keyword
import os
import zipfile
import json
import re
import shutil
from bs4 import BeautifulSoup
#from keybert import KeyBERT
from tqdm import tqdm

# === 基础设置 ===
epub_path = "东坡全集.epub"           # 源文件
extract_dir = "./epub_temp"          # 临时解压目录
target_subdir = "OEBPS/Text"         # EPUB 内部路径
output_file = "sushi_knowledge.json" # 输出JSON

keywords = ['苏轼', '东坡']

# === 初始化模型 ===
#kw_model = KeyBERT(model='shibing624/text2vec-base-chinese')

# === 解压 EPUB ===
with zipfile.ZipFile(epub_path, 'r') as zip_ref:
    zip_ref.extractall(extract_dir)

target_dir = os.path.join(extract_dir, target_subdir)

# === 工具函数 ===
def split_into_sentences(text):
    return [s.strip() for s in re.split(r'(?<=[。！？])', text) if s.strip()]

def chunk_sentences(sentences, min_len=2, max_len=4):
    chunks, i = [], 0
    while i < len(sentences):
        remaining = len(sentences) - i
        if remaining <= max_len:
            if remaining < min_len and chunks:
                chunks[-1] += ''.join(sentences[i:])
            else:
                chunks.append(''.join(sentences[i:]))
            break
        chunks.append(''.join(sentences[i:i+max_len]))
        i += max_len
    return chunks

# === 数据处理 ===
exclude_keywords = ["出版","总目","前言","导言","注释","译文","赏析","叙录","版权","后记","附录","年表","图书","索引"]

all_chunks = []
chunk_counter = 1

# === 遍历 XHTML 文件 ===
xhtml_files = sorted([f for f in os.listdir(target_dir) if f.endswith(".xhtml")])

for filename in tqdm(xhtml_files, desc="Processing XHTML files"):
    file_path = os.path.join(target_dir, filename)
    with open(file_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "lxml-xml")

    body_text = soup.get_text()
    if any(word in body_text for word in exclude_keywords):
        continue

    for h3 in soup.find_all("h3", class_="txtheading-1-c"):
        title = h3.get_text(strip=True)
        paragraphs = []
        sibling = h3.find_next_sibling()
        while sibling and sibling.name == "p":
            paragraphs.append(sibling.get_text(strip=True))
            sibling = sibling.find_next_sibling()
            if sibling and sibling.name == "h3":
                break

        content_text = "\n".join(paragraphs)
        if not content_text:
            continue

        sentences = split_into_sentences(content_text)
        chunks = chunk_sentences(sentences)

        for chunk_text in chunks:
            #keywords = [kw for kw, _ in kw_model.extract_keywords(
            #    chunk_text, keyphrase_ngram_range=(1,3), top_n=5)]
            all_chunks.append({
                "content": chunk_text,
                "metadata": {
                    "source": title,
                    "keywords": keywords,
                    "chunk_id": f"sdsq_{chunk_counter:04d}"
                }
            })
            chunk_counter += 1

# === 输出 JSON ===
with open(output_file, "w", encoding="utf-8") as f:
    json.dump(all_chunks, f, ensure_ascii=False, indent=2)

print(f"\n共生成 {len(all_chunks)} 条 JSON 数据，已保存至 {output_file}")

# === 清理临时目录 ===
shutil.rmtree(extract_dir)
print("已清理临时目录。")
