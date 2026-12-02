# -*- coding: utf-8 -*-
"""Оценка правил и базового уровня. По умолчанию ТОЛЬКО отладочная часть. Тест: python eval_rules.py --final (один раз)."""
import csv, sys, hashlib, collections
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score, confusion_matrix
from rules_classifier import analyze
final = "--final" in sys.argv; part = "test" if final else "debug"
rows = [r for r in csv.DictReader(open("data/dataset_gold.csv", encoding="utf-8-sig")) if r["part"] == part]
y = [int(r["label_gold"]) for r in rows]
def metrics(y, p, name):
    print(f"{name:28s} acc={accuracy_score(y,p):.3f} macroF1={f1_score(y,p,average='macro',labels=[0,1,2],zero_division=0):.3f} "
          f"kappa_w={cohen_kappa_score(y,p,weights='quadratic'):.3f} MAE={np.mean(np.abs(np.array(y)-np.array(p))):.3f} "
          f"|err|<=1: {np.mean(np.abs(np.array(y)-np.array(p))<=1):.2f}")
major = collections.Counter(y).most_common(1)[0][0]
res = [analyze(r["text"], r["letter"]) for r in rows]; p = [x["label"] for x in res]
print(f"Часть: {part}, n={len(y)}; самый частый класс эталона: {major}")
metrics(y, [major] * len(y), "Базовый уровень"); metrics(y, p, "Правила")
print("Матрица ошибок (строки: эталон 0,1,2; столбцы: правила):\n", confusion_matrix(y, p, labels=[0, 1, 2]))
print("\nОшибки правил:")
for r, x, g in zip(rows, res, y):
    if x["label"] != g:
        print(f"  {r['id']}: эталон {g}, правила {x['label']} ({x['reason']}; подтверждено: {x['confirmed']})")
        for k, v in x["evidence"].items(): print(f"       {k}: {v}")
from sklearn.metrics import classification_report
print("\nПо классам:\n", classification_report(y, p, labels=[0, 1, 2], zero_division=0))
print("\nMD5 правил:", hashlib.md5(open("rules_classifier.py", "rb").read()).hexdigest(), "(зафиксируйте перед --final)")