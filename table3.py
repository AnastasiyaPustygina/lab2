# -*- coding: utf-8 -*-
"""Этап 3.2: Таблица 3 (распределение эталона), слияние с датасетом, сверка профиль vs эталон."""
import csv, os
from collections import Counter
if os.path.exists("data/label_sheet.xlsx"):
    from openpyxl import load_workbook
    ws = load_workbook("data/label_sheet.xlsx").active
    lab = {str(r[1].value).strip(): r[3].value for r in ws.iter_rows(min_row=2)}
else:
    lab = {r["id"]: r["label_gold"] for r in csv.DictReader(open("data/label_sheet.csv", encoding="utf-8-sig"))}
ds = list(csv.DictReader(open("data/dataset.csv", encoding="utf-8-sig")))
bad = [i for i, v in lab.items() if str(v).strip() not in ("0", "1", "2")]
assert not bad, f"Нет метки или метка не 0/1/2 у: {bad}"
for r in ds: r["label_gold"] = str(lab[r["id"]]).strip(); r["gold_fix"] = ""
with open("data/dataset_gold.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ds[0])); w.writeheader(); w.writerows(ds)

names = {"0": "0 – не подходит", "1": "1 – частично", "2": "2 – подходит"}
def dist(rs, title):
    c = Counter(r["label_gold"] for r in rs); n = len(rs)
    print(f"\n{title} (n={n})")
    for k in "012": print(f"  {names[k]}: {c[k]} ({100*c[k]/n:.1f} %)" + ("   <-- меньше 5 %" if 100*c[k]/n < 5 else ""))
dist(ds, "Весь набор"); dist([r for r in ds if r["part"] == "debug"], "Отладочная часть"); dist([r for r in ds if r["part"] == "test"], "Тестовая часть")
with open("data/table3_gold_distribution.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["Задача", "Класс", "Число текстов", "Доля, %"])
    c = Counter(r["label_gold"] for r in ds)
    for k in "012": w.writerow(["Соответствие вакансии (порядковая)", names[k], c[k], round(100*c[k]/len(ds), 1)])
print("\nПрофиль (замысел) x эталон:")
ct = Counter((r["profile"], r["label_gold"]) for r in ds)
for lvl in ["сильный", "средний", "слабый", "нерелевантный"]:
    print(f"  {lvl:14s}", {k: ct[(lvl, k)] for k in "012"})
print("\nРасхождения профиля и эталона (сильный != 2 или нерелевантный != 0) - отметить в отчёте:")
for r in ds:
    if (r["profile"] == "сильный" and r["label_gold"] != "2") or (r["profile"] == "нерелевантный" and r["label_gold"] != "0"):
        print(f"  {r['id']}: профиль {r['profile']}, эталон {r['label_gold']}")
