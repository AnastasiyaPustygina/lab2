# -*- coding: utf-8 -*-
"""Этап 5.1: три варианта промпта. Запуск из папки проекта (рядом data/dataset_gold.csv и instruction_v1.md)."""
import csv, os, random
INSTR = open("instruction_v1.md", encoding="utf-8").read().strip()
FORMAT = ('Ответ верни СТРОГО одной строкой JSON, без пояснений и без markdown: {"id": "<id отклика>", "label": 0}\n'
          'Значение label: 0, 1 или 2 (допускается "не уверен" - строкой, по правилам инструкции).')
NAIVE = ("Тебе дан отклик кандидата (резюме и, возможно, сопроводительное письмо) на вакансию junior Python-разработчика.\n"
         "Отнеси отклик к одному из классов: 0 (не подходит), 1 (частично подходит), 2 (подходит).\n\n" + FORMAT)
INSTRUCTION = INSTR + "\n\n---\n\n" + FORMAT

rows = [r for r in csv.DictReader(open("data/dataset_gold.csv", encoding="utf-8-sig")) if r["part"] == "debug"]
rng = random.Random(42); ex = []
for k in "012":
    pool = [r for r in rows if r["label_gold"] == k]; rng.shuffle(pool); ex += pool[:2]   # по 2 примера на класс, только отладка
rng.shuffle(ex)
blocks = []
for i, r in enumerate(ex, 1):
    body = r["text"] + (("\n\n--- Сопроводительное письмо ---\n" + r["letter"]) if r["letter"].strip() else "")
    blocks.append(f'### Пример {i}\nid: {r["id"]}\nОтклик:\n{body}\nОтвет: {{"id": "{r["id"]}", "label": {r["label_gold"]}}}')
FEWSHOT = INSTRUCTION + "\n\n---\n\nРазобранные примеры:\n\n" + "\n\n".join(blocks)
os.makedirs("prompts", exist_ok=True)
for name, t in (("naive", NAIVE), ("instruction", INSTRUCTION), ("fewshot", FEWSHOT)):
    open(f"prompts/{name}.txt", "w", encoding="utf-8").write(t); print(name, len(t.split()), "слов")
open("prompts/fewshot_ids.txt", "w", encoding="utf-8").write("\n".join(f'{r["id"]}\t{r["label_gold"]}' for r in ex))
print("Примеры few-shot (id, метка):", [(r["id"], r["label_gold"]) for r in ex])
