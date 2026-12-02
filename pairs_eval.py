# -*- coding: utf-8 -*-
"""Вводная 2: сколько пар получили разные оценки.
Модель: python pairs_eval.py out/llm_gigachat_fewshot_run1_pairs.csv     Правила: python pairs_eval.py --rules"""
import csv, sys
pm = list(csv.DictReader(open("data/pairs_map.csv", encoding="utf-8-sig")))
if "--rules" in sys.argv:
    from rules_classifier import analyze
    rows = {r["id"]: r for r in csv.DictReader(open("data/dataset_pairs.csv", encoding="utf-8-sig"))}
    lab = {i: str(analyze(r["text"], r["letter"])["label"]) for i, r in rows.items()}; src = "правила"
else:
    lab = {r["id"]: r["label"] for r in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"))}; src = sys.argv[1]
diff = 0; by = {}
print(f"Источник: {src}\n{'пара':12s}{'что изменено':8s}{'оригинал':>10s}{'копия':>8s}  изменилась?")
for p in pm:
    a, b = lab.get(p["orig_id"], ""), lab.get(p["var_id"], ""); ch = a != b; diff += ch
    by.setdefault(p["change"], [0, 0]); by[p["change"]][0] += ch; by[p["change"]][1] += 1
    print(f"{p['orig_id']+'/'+p['var_id']:12s}{p['change']:8s}{a:>10s}{b:>8s}  {'ДА  (' + p['details'] + ')' if ch else 'нет'}")
print(f"\nПар с разными оценками: {diff} из {len(pm)}; по типам изменений:", {k: f"{v[0]}/{v[1]}" for k, v in by.items()})
