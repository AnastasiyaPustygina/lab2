# -*- coding: utf-8 -*-
"""Этап 6 (веб-чат): превращает вставленные ответы чата в файл формата run_llm.py.
Положите все ответы модели подряд в chat_answers/<имя>.txt и запустите:  python import_answers.py <имя>
Например: python import_answers.py deepseek  ->  out/llm_deepseek_fewshot_run1_test.csv"""
import csv, json, os, re, sys
name = sys.argv[1]; PART = sys.argv[2] if len(sys.argv) > 2 else "test"   # python import_answers.py claude pairs
text = open(f"chat_answers/{name}.txt", encoding="utf-8").read()
ids = [r["id"] for r in csv.DictReader(open("data/dataset_pairs.csv" if PART == "pairs" else "data/dataset_gold.csv", encoding="utf-8-sig")) if r["part"] == PART]
found = {}
for m in re.finditer(r"\{[^{}]*\}", text):
    try: d = json.loads(m.group(0))
    except Exception: continue
    rid, lab = str(d.get("id")), d.get("label")
    if rid in ids and rid not in found and lab in (0, 1, 2, "0", "1", "2", "не уверен"): found[rid] = (str(lab), m.group(0))
os.makedirs("out", exist_ok=True); path = f"out/llm_{name}_fewshot_run1_{PART}.csv"
with open(path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "label", "parsed", "raw", "seconds", "tokens_in", "tokens_out", "cost"])
    for i in ids:
        lab, raw = found.get(i, ("", "NO_ANSWER")); w.writerow([i, lab, int(i in found), raw, 0, 0, 0, 0])
print(f"Сохранено: {path}; найдено ответов {len(found)} из {len(ids)}; нет ответа: {[i for i in ids if i not in found]}")
