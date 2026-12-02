# -*- coding: utf-8 -*-
"""Этап 3.1: лист для ручной разметки эталона. Профиль, источник и часть (debug/test) в листе НЕ показываются."""
import csv, random
rows = list(csv.DictReader(open("data/dataset.csv", encoding="utf-8-sig")))
random.Random(1).shuffle(rows)                      # случайный порядок показа
sheet = []
for n, r in enumerate(rows, 1):
    body = r["text"] + (("\n\n--- Сопроводительное письмо ---\n" + r["letter"]) if r["letter"].strip() else "")
    sheet.append({"n": n, "id": r["id"], "text": body, "label_gold": "", "comment": ""})
try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment
    wb = Workbook(); ws = wb.active; ws.title = "разметка"
    ws.append(["n", "id", "текст отклика", "label_gold (0/1/2)", "комментарий (фраза-доказательство, сомнения)"])
    for s in sheet: ws.append([s["n"], s["id"], s["text"], None, None])
    for col, w in zip("ABCDE", (5, 8, 110, 14, 50)): ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"; wb.save("data/label_sheet.xlsx"); print("Создан data/label_sheet.xlsx")
except ImportError:
    with open("data/label_sheet.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sheet[0])); w.writeheader(); w.writerows(sheet)
    print("openpyxl не найден (pip install openpyxl); создан data/label_sheet.csv")
