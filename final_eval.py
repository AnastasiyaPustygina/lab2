# -*- coding: utf-8 -*-
"""Этапы 6-7: итоговая оценка всех методов. Запуск из папки проекта:  python final_eval.py
Читает: data/dataset_gold.csv, out/llm_*_fewshot_run1_test.csv, rules_classifier.py
Пишет:  data/results_all.csv, tables/table6..9 (+ по классам), figures/cm_*.png; печатает все таблицы.
Эталон = gold_fix, если он заполнен, иначе label_gold (исправления эталона считаются и выводятся)."""
import csv, os, time
from collections import Counter
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score, confusion_matrix, precision_recall_fscore_support
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rules_classifier import analyze

# ---------- настройки ----------
MODELS = {"GigaChat": "out/llm_gigachat_fewshot_run1_test.csv",
          "DeepSeek": "out/llm_deepseek_fewshot_run1_test.csv",
          "Claude": "out/llm_claude_fewshot_run1_test.csv"}
SINGLE = "GigaChat"          # модель из шага 5 (строка «Одна модель» в таблице 8)
LIMIT = 0.20                 # шорт-лист: не больше 20 % тестовых откликов
MANUAL_MIN_PER_100 = 156     # ручная разметка: 78 мин на 50 откликов
L = [0, 1, 2]
SLUG = {"Базовый уровень": "baseline", "Правила": "rules", "Консенсус": "consensus"}
EXPLAIN = {"Базовый уровень": "нет (текст не читается)", "Правила": "высокая: видны сработавшие маркеры",
           "Консенсус": "низкая: ответы без пояснений"}

def read(p): return list(csv.DictReader(open(p, encoding="utf-8-sig")))
def save(name, head, body):
    os.makedirs("tables", exist_ok=True)
    with open(f"tables/{name}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(body)
    print(f"\n=== {name} ===\n" + " | ".join(map(str, head)))
    for r in body: print(" | ".join(map(str, r)))
def f3(x): return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.3f}"

# ---------- данные ----------
rows = read("data/dataset_gold.csv")
def gold_of(r):
    g = (r.get("gold_fix") or "").strip()
    return int(g) if g else int(r["label_gold"])
n_fix = sum(1 for r in rows if (r.get("gold_fix") or "").strip())
test = [r for r in rows if r["part"] == "test"]
ids = [r["id"] for r in test]; n = len(ids); y = np.array([gold_of(r) for r in test])
print(f"Тестовых текстов: {n}; исправлений эталона (gold_fix): {n_fix}")

def load_llm(path):
    d = {}
    for r in read(path):
        d[r["id"]] = (int(r["label"]) if r["label"] in ("0", "1", "2") else None, float(r.get("seconds") or 0))
    return d
llm = {k: load_llm(p) for k, p in MODELS.items()}
pred = {k: [llm[k].get(i, (None, 0))[0] for i in ids] for k in MODELS}

t0 = time.perf_counter()
res = {r["id"]: analyze(r["text"], r["letter"]) for r in test}
rules_sec = time.perf_counter() - t0
pred["Правила"] = [res[i]["label"] for i in ids]; score = np.array([res[i]["score"] for i in ids])
major = Counter(y.tolist()).most_common(1)[0][0]
pred["Базовый уровень"] = [major] * n

def consensus(votes):
    v = [x for x in votes if x is not None]
    if not v: return None, "нет ответов"
    c = Counter(v).most_common()
    if c[0][1] == len(MODELS): return c[0][0], "все согласны"
    if c[0][1] >= 2: return c[0][0], "большинство"
    return int(np.median(v)), "большинства нет (медиана)"
cons, group = zip(*[consensus([pred[k][j] for k in MODELS]) for j in range(n)])
pred["Консенсус"] = list(cons)

def arr(p): return np.array([-1 if x is None else x for x in p])
def metrics(p):
    a = arr(p); ok = a >= 0
    m = dict(valid=int(ok.sum()), acc=accuracy_score(y, a), f1=f1_score(y, a, labels=L, average="macro", zero_division=0))
    if ok.sum() > 1:
        yy, pp = y[ok], a[ok]
        m.update(kappa=cohen_kappa_score(yy, pp), kw=cohen_kappa_score(yy, pp, weights="quadratic"),
                 mae=float(np.mean(abs(yy - pp))), le1=float(np.mean(abs(yy - pp) <= 1)))
    return m
M = {k: metrics(p) for k, p in pred.items()}
g = lambda m, k: f3(m.get(k))

# ---------- таблица 6 ----------
def fleiss(mat):
    N, k = mat.shape
    cnt = np.stack([(mat == c).sum(1) for c in L], axis=1)
    Pi = ((cnt ** 2).sum(1) - k) / (k * (k - 1)); pj = cnt.sum(0) / (N * k)
    return (Pi.mean() - (pj ** 2).sum()) / (1 - (pj ** 2).sum())
full = [j for j in range(n) if all(pred[k][j] is not None for k in MODELS)]
fk = fleiss(np.array([[pred[k][j] for k in MODELS] for j in full]))
body = [[k, g(M[k], "kappa"), g(M[k], "kw"), g(M[k], "acc"), g(M[k], "f1"), g(M[k], "mae"), M[k]["valid"]] for k in MODELS]
body.append(["Консенсус", g(M["Консенсус"], "kappa"), g(M["Консенсус"], "kw"), g(M["Консенсус"], "acc"), g(M["Консенсус"], "f1"), g(M["Консенсус"], "mae"), M["Консенсус"]["valid"]])
body.append([f"κ Флейса между моделями (на {len(full)} текстах)", f3(fk), "", "", "", "", ""])
save("table6", ["Разметчик", "κ с эталоном", "взвеш. κ", "Accuracy", "Macro-F1", "MAE", "разобрано"], body)

# ---------- таблица 7 ----------
names = ["все согласны", "большинство", "большинства нет (медиана)", "нет ответов"]
body = []
for gname in names:
    idx = [j for j in range(n) if group[j] == gname]
    ok = [j for j in idx if pred["Консенсус"][j] == y[j]]
    body.append([gname, len(idx), round(100 * len(idx) / n, 1), round(100 * len(ok) / len(idx), 1) if idx else "-"])
save("table7", ["Группа", "Число текстов", "Доля от теста, %", "Совпадение консенсуса с эталоном, %"], body)
un = [(ids[j], int(y[j]), pred["Консенсус"][j]) for j in range(n) if group[j] == "все согласны" and pred["Консенсус"][j] != y[j]]
print("\nЕдиногласно против эталона (id, эталон, модели):", un or "нет")

# ---------- таблица 8 ----------
def sec100(k):
    s = sum(v[1] for v in llm[k].values())
    return round(s / n * 100, 1) if s > 0 else None
def time_cons():
    t = [sec100(k) for k in MODELS]
    return "не измерено (веб-чат)" if any(x is None for x in t) else round(sum(t), 1)
t_single = sec100(SINGLE)
methods = [("Базовый уровень", "Базовый уровень", "0", EXPLAIN["Базовый уровень"]),
           ("Правила", "Правила", f"{rules_sec / n * 100:.2f} с", EXPLAIN["Правила"]),
           (f"Одна модель: {SINGLE}", SINGLE, f"{t_single} с" if t_single else "не измерено", "низкая: только метка"),
           ("Консенсус моделей", "Консенсус", f"{time_cons()}", EXPLAIN["Консенсус"])]
body = [[t, g(M[k], "kw"), g(M[k], "mae"), g(M[k], "kappa"), g(M[k], "acc"), g(M[k], "f1"), g(M[k], "le1"), tm, ex] for t, k, tm, ex in methods]
body.append(["Ручная разметка", "-", "-", "-", "-", "-", "-", f"{MANUAL_MIN_PER_100} мин", "полная"])
save("table8", ["Метод", "взвеш. κ", "MAE", "κ с эталоном", "Accuracy", "Macro-F1", "|ошибка|<=1", "Время на 100 текстов", "Объяснимость"], body)

body = []
for t, k, _, _ in methods:
    a = arr(pred[k]); p, r, f, s = precision_recall_fscore_support(y, a, labels=L, zero_division=0)
    for c in L: body.append([t, c, round(p[c], 3), round(r[c], 3), round(f[c], 3), int(s[c])])
    for av in ("macro", "weighted"):
        pp, rr, ff, _ = precision_recall_fscore_support(y, a, labels=L, average=av, zero_division=0)
        body.append([t, av, round(pp, 3), round(rr, 3), round(ff, 3), n])
save("table8_perclass", ["Метод", "Класс", "Precision", "Recall", "F1", "Поддержка"], body)

os.makedirs("figures", exist_ok=True)
for t, k, _, _ in methods:
    cm = confusion_matrix(y, arr(pred[k]), labels=L)
    fig, ax = plt.subplots(figsize=(3.6, 3.2)); ax.imshow(cm, cmap="Blues")
    for i in range(3):
        for j in range(3): ax.text(j, i, cm[i, j], ha="center", va="center")
    ax.set_xticks(L); ax.set_yticks(L); ax.set_xlabel("ответ метода"); ax.set_ylabel("эталон"); ax.set_title(t, fontsize=9)
    fig.tight_layout(); fig.savefig(f"figures/cm_{SLUG.get(k, k.lower())}.png", dpi=150); plt.close(fig)

# ---------- таблица 9 ----------
cut = int(LIMIT * n); strong = (y == 2); ns = int(strong.sum())
def row(sel, way, thr):
    k = int(sel.sum()); tp = int((sel & strong).sum())
    return [way, thr, round(tp / k, 3) if k else "-", round(tp / ns, 3) if ns else "-", k, ns - tp, "да" if k <= cut else "нет"]
body = [row(score >= t, "Баллы правил", f">= {t}") for t in sorted(set(score.tolist()), reverse=True) if t > 0]
v2 = np.array([sum(1 for k in MODELS if pred[k][j] == 2) for j in range(n)])
body += [row(v2 >= t, "Голоса моделей", f">= {t}") for t in range(1, len(MODELS) + 1)]
save("table9", ["Способ", "Порог", "Precision", "Recall", "Уходит на ручную проверку (шорт-лист), текстов", "Потеряно сильных", f"В пределах {cut} текстов"], body)
ok = [r for r in body if r[6] == "да" and r[3] != "-"]
if ok: print("\nЛучший порог в пределах лимита (макс. recall, затем precision):", max(ok, key=lambda r: (r[3], r[2] if r[2] != "-" else 0)))

# ---------- лучший метод по взвешенной κ и его ошибки ----------
cands = [(k, M[k].get("kw", -9)) for k in ["Правила", SINGLE, "Консенсус"]]
best = max(cands, key=lambda x: x[1])[0]
print(f"\nЛучший метод по взвешенной κ: {best} ({f3(M[best]['kw'])}). Его ошибки (до 10):")
txt = {r["id"]: r["text"].replace("\n", " ") for r in test}
for j in range(n):
    if arr(pred[best])[j] != y[j]:
        print(f"  {ids[j]}: эталон {y[j]}, ответ {pred[best][j]} | {txt[ids[j]][:150]}")
for k in ["Правила", SINGLE, "Консенсус"]:
    if k != best: print(f"Ошибки {k}:", [(ids[j], int(y[j]), pred[k][j]) for j in range(n) if arr(pred[k])[j] != y[j]])

# ---------- итоговый CSV ----------
pos = {i: j for j, i in enumerate(ids)}
extra = ["ans_baseline", "ans_rules", "rules_score"] + [f"ans_{k.lower()}" for k in MODELS] + ["votes_for_2", "ans_consensus", "consensus_group"]
for r in rows:
    j = pos.get(r["id"])
    vals = ([major, pred["Правила"][j], int(score[j])] + [pred[k][j] for k in MODELS] + [int(v2[j]), pred["Консенсус"][j], group[j]]) if j is not None else [""] * len(extra)
    r.update({c: ("" if v is None else v) for c, v in zip(extra, vals)})
os.makedirs("data", exist_ok=True)
fields = list(rows[0].keys())
with open("data/results_all.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
print("\nСохранено: data/results_all.csv, tables/*.csv, figures/cm_*.png")