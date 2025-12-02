import fitz  # pip install PyMuPDF
import glob

pdf_files = sorted(glob.glob("*.pdf"))  # 假设论文都在 papers 文件夹
with open("merged.txt", "w", encoding="utf-8") as fout:
    for pdf_path in pdf_files:
        doc = fitz.open(pdf_path)
        fout.write(f"===== {pdf_path} =====\n\n")  # 加文件名分隔
        for page in doc:
            text = page.get_text()
            fout.write(text + "\n")
        fout.write("\n\n---\n\n")
