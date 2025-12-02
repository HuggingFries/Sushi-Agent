## 文件结构

东坡全集.epub # 原始电子书
data_process_epub.py # 清洗 & 生成 JSON
build_db.py # 构建向量数据库
query_db.py # 问答检索
agent.py # 待开发

## 快速上手

### 1. 安装依赖

```
conda create -n sushi-agent python=3.10 -y
conda activate sushi-agent
pip install -r requirements.txt
```

### 2. 数据清洗
首先创建文件夹xhtml_files，然后将“东坡全集.epub”修改拓展名为“东坡全集.zip”，解压后，将“东坡全集/OEBPS/Text”中的所有文件复制到文件夹xhtml_files中，接着运行
```
python data_process_epub.py
```

结果将会保存到 sushi_knowledge.json。

### 3. 构建数据库
```
python build_db.py
```

数据库将保存到 ./dongpo_chroma

### 4. 问答检索
```
python query_db.py
```

系统会提示输入问题，例如：

```
请输入问题：苏轼的诗歌中如何描写山水景物？
```

