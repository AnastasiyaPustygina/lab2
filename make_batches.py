# -*- coding: utf-8 -*-
"""Этап 6 (веб-чат): пакеты по 10 откликов тестовой части для ручной вставки в чат модели.
Запуск из папки проекта (нужны prompts/fewshot.txt и data/dataset_gold.csv). Результат: chat_batches/batch_1..3.txt"""
import csv, os
system = open("prompts/fewshot.txt", encoding="utf-8").read()
rows = [r for r in csv.DictReader(open("data/dataset_gold.csv", encoding="utf-8-sig")) if r["part"] == "test"]
BATCH_RULE = ('\n\n---\n\nПАКЕТНЫЙ РЕЖИМ. Ниже несколько откликов. Для КАЖДОГО отклика верни отдельную строку JSON вида '
              '{"id": "<id>", "label": 0} - по одной строке на отклик, в том же порядке, без пояснений и без markdown.')
os.makedirs("chat_batches", exist_ok=True)
for k in range(0, len(rows), 10):
    parts = []
    for r in rows[k:k + 10]:
        body = r["text"] + (("\n\n--- Сопроводительное письмо ---\n" + r["letter"]) if r["letter"].strip() else "")
        parts.append(f"id: {r['id']}\nОтклик:\n{body}")
    head = (system + BATCH_RULE + "\n\n=== ОТКЛИКИ ===\n\n") if k == 0 else ("Следующий пакет откликов. Тот же формат: по строке JSON на отклик.\n\n=== ОТКЛИКИ ===\n\n")
    open(f"chat_batches/batch_{k // 10 + 1}.txt", "w", encoding="utf-8").write(head + "\n\n-----\n\n".join(parts) + "\n")
print("Готово:", sorted(os.listdir("chat_batches")))
