# -*- coding: utf-8 -*-
"""Этап 5.3: метрики прогона. python eval_llm.py out/файл_run1.csv [out/файл_run2.csv]
Второй файл - повторный прогон: считается κ Коэна между прогонами (воспроизводимость)."""
import csv, sys
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score
gold = {r["id"]: r["label_gold"] for r in csv.DictReader(open("data/dataset_gold.csv", encoding="utf-8-sig"))}
def load(p): return {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
def report(p):
    d = load(p); ids = sorted(d)
    y = [gold[i] for i in ids]; pr = [d[i]["label"] if d[i]["label"] in ("0", "1", "2") else "x" for i in ids]
    bad = [i for i in ids if d[i]["parsed"] != "1"]; unsure = [i for i in ids if d[i]["label"] == "не уверен"]
    ok = [k for k, v in enumerate(pr) if v != "x"]
    print(f"\n{p}\n  текстов: {len(ids)}; не разобрано: {len(bad)} {bad}; «не уверен»: {len(unsure)} {unsure}")
    print(f"  accuracy={accuracy_score(y, pr):.3f}  macro-F1={f1_score(y, pr, labels=['0','1','2'], average='macro', zero_division=0):.3f}  (не разобранные/«не уверен» считаются ошибкой)")
    if len(ok) > 1:
        yy = [int(y[k]) for k in ok]; pp = [int(pr[k]) for k in ok]
        print(f"  κ Коэна с эталоном={cohen_kappa_score(yy, pp):.3f}  κ взвеш.={cohen_kappa_score(yy, pp, weights='quadratic'):.3f}  MAE={np.mean(np.abs(np.array(yy)-np.array(pp))):.3f}  (на {len(ok)} разобранных)")
    print(f"  время: {sum(float(d[i]['seconds']) for i in ids):.1f} с; токены: {sum(int(d[i]['tokens_in']) for i in ids)} вх / {sum(int(d[i]['tokens_out']) for i in ids)} исх; стоимость: {sum(float(d[i]['cost']) for i in ids):.4f}")
    return d
runs = [report(p) for p in sys.argv[1:3]]
if len(runs) == 2:
    ids = sorted(set(runs[0]) & set(runs[1]))
    a = [runs[0][i]["label"] or "x" for i in ids]; b = [runs[1][i]["label"] or "x" for i in ids]
    print(f"\nκ Коэна между прогонами = {cohen_kappa_score(a, b):.3f}; совпало ответов {sum(x == y for x, y in zip(a, b))} из {len(ids)}")
