from collections import Counter

from openpyxl import load_workbook

wb = load_workbook("data/MoinSystems_AI_Public_Chatbot_RAG_Dataset_v2 (1).xlsx", data_only=True)
print("Sheets:", wb.sheetnames)
rows = list(wb["RAG_Knowledge"].iter_rows(values_only=True))
header = rows[0]
data = [r for r in rows[1:] if any(r)]
col = {h: i for i, h in enumerate(header)}

print("Columns:", header)
print("Data rows:", len(data))
ids = [r[col["ID"]] for r in data]
print("Duplicate IDs:", [k for k, v in Counter(ids).items() if v > 1])
print("Categories:", Counter(r[col["Category"]] for r in data))
print("Data Status:", Counter(r[col["Data Status"]] for r in data))
print("Content != Embedding Text:", sum(
    1 for r in data if r[col["Content"]] != r[col["Embedding Text"]]))
for name in ["ID", "Title", "Category", "Content", "Embedding Text"]:
    print("Empty", name, sum(1 for r in data if not r[col[name]]))