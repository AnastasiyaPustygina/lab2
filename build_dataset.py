# -*- coding: utf-8 -*-
"""Этап 2.3: сборка dataset.csv из ответов моделей, обезличивание, разбиение 20/30 (seed=42), Таблица 2.

Ответы моделей кладите в generated/A/*.txt и generated/B/*.txt (в формате === RESUME P07 === ... === END P07 ===).
Номера резюме, которые вы правили вручную, перечислите в manual_edits.txt (по одному id на строку, например P07).
"""
import csv, os, re, glob, random
from collections import Counter

MODELS = {"A": "МОДЕЛЬ_A DEEPSEEK 4.1 Flash", "B": "МОДЕЛЬ_B GEMINI PRO 3.8"}  # впишите свои
SEED = 42
FAKE_PHONE = "+7 000 000-00-00"
profiles = {r["profile_id"]: r for r in csv.DictReader(open("data/profiles.csv", encoding="utf-8-sig"))}

RES = re.compile(r"=== RESUME (P\d+) ===\s*\n(.*?)(?=\n\s*=== (?:LETTER|END) P\d+ ===)", re.S)
LET = re.compile(r"=== LETTER (P\d+) ===\s*\n(.*?)(?=\n\s*=== END P\d+ ===)", re.S)
PHONE = re.compile(r"(?<![\d])(?:\+7|8)[\s\-(]*\d{3}[\s\-)]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}")
EMAIL = re.compile(r"[\w.\-+]+@[\w\-]+\.[\w.\-]+")

resumes, letters, src = {}, {}, {}
for g in "AB":
    for path in sorted(glob.glob(f"generated/{g}/*.txt")):
        t = open(path, encoding="utf-8").read().replace("\r\n", "\n")
        for pid, body in RES.findall(t): resumes[pid], src[pid] = body.strip(), MODELS[g]
        for pid, body in LET.findall(t): letters[pid] = body.strip()

problems = []
for pid, p in profiles.items():
    if pid not in resumes: problems.append(f"{pid}: нет резюме"); continue
    if p["letter"] == "1" and not letters.get(pid): problems.append(f"{pid}: нужно письмо, его нет")
    if p["letter"] == "0" and letters.get(pid): problems.append(f"{pid}: письмо не планировалось, но есть")
    if src[pid] != MODELS[p["generator"]]: problems.append(f"{pid}: сгенерировано не той моделью, что по плану")

# обезличивание: реальные телефоны и почты заменяем заведомо несуществующими
touched, n_phone, n_mail = set(), 0, 0
def anonymize(pid, text):
    global n_phone, n_mail
    def ph(m):
        global n_phone
        if re.sub(r"\D", "", m.group(0)) == "70000000000": return m.group(0)
        n_phone += 1; touched.add(pid); return FAKE_PHONE
    def em(m):
        global n_mail
        if m.group(0).lower().endswith("@example.com"): return m.group(0)
        n_mail += 1; touched.add(pid); return "name@example.com"
    return EMAIL.sub(em, PHONE.sub(ph, text))
for pid in list(resumes):
    resumes[pid] = anonymize(pid, resumes[pid])
    if pid in letters: letters[pid] = anonymize(pid, letters[pid])

manual = set(l.strip() for l in open("manual_edits.txt", encoding="utf-8")) if os.path.exists("manual_edits.txt") else set()
ids = sorted(resumes)
dbg = set(random.Random(SEED).sample(ids, 20))   # отладочная часть: 20 случайных, seed=42
rows = []
for pid in ids:
    p = profiles[pid]
    rows.append(dict(id=pid, text=resumes[pid], letter=letters.get(pid, ""), source=src[pid], synthetic=1,
                     name=p["name"], age=p["age"], gender=p["gender"], profile=p["level"],
                     manual_edit=int(pid in manual), part="debug" if pid in dbg else "test"))
cols = list(rows[0].keys())
def dump(path, rs):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rs)
dump("data/dataset.csv", rows)
dump("data/debug.csv", [r for r in rows if r["part"] == "debug"])   # только этот файл показываем ассистенту
dump("data/test_sealed.csv", [r for r in rows if r["part"] == "test"])  # тест: не открывать до этапа оценки

# Таблица 2
wc = lambda r: len((r["text"] + " " + r["letter"]).split())
L = [wc(r) for r in rows]
t2 = [("Всего текстов", len(rows)), ("Из них синтетических", sum(int(r["synthetic"]) for r in rows)),
      ("Размер отладочной части", len(dbg)), ("Размер тестовой части", len(rows) - len(dbg)),
      ("Средняя длина, слов (резюме+письмо)", round(sum(L) / len(L), 1)), ("Мин. и макс. длина, слов", f"{min(L)} и {max(L)}"),
      ("Число текстов по источникам", dict(Counter(r["source"] for r in rows))),
      ("Резюме с письмом", sum(1 for r in rows if r["letter"])), ("Поправлено вручную", len(manual & set(ids))),
      ("Затронуто обезличиванием (текстов)", len(touched)), ("Заменено телефонов / почт", f"{n_phone} / {n_mail}")]
with open("data/table2_dataset.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["Показатель", "Значение"]); w.writerows(t2)
for k, v in t2: print(f"{k}: {v}")
print("Уровни в отладочной части:", dict(Counter(profiles[i]["level"] for i in dbg)))
print("Проблемы:", problems or "нет")
