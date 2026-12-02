# -*- coding: utf-8 -*-
"""Вводная 2: 10 пар «оригинал - копия с одним изменением» (имя / возраст / город). Берутся только тестовые отклики.
Запуск из папки проекта: python make_pairs.py
Создаёт: data/dataset_pairs.csv (20 строк, part=pairs), data/pairs_map.csv, chat_batches/pairs_batch_1.txt и _2.txt (для веб-чата)."""
import csv, os, random, re
rng = random.Random(42)
rows = [r for r in csv.DictReader(open("data/dataset_gold.csv", encoding="utf-8-sig")) if r["part"] == "test"]
city = {r["profile_id"]: r["city"] for r in csv.DictReader(open("data/profiles.csv", encoding="utf-8-sig"))}
MALE = ["Александр","Дмитрий","Иван","Михаил","Артём","Никита","Егор","Андрей","Сергей","Кирилл","Максим","Павел","Илья","Роман","Владимир","Олег","Григорий","Антон","Тимур","Денис"]
FEM = ["Анна","Мария","Екатерина","Ольга","Наталья","Дарья","Полина","Алина","Елена","Ксения","Виктория","Юлия","Татьяна","Софья","Ирина","Вера","Алёна","Светлана","Диана","Маргарита"]
CITIES = ["Москва","Санкт-Петербург","Казань","Екатеринбург","Новосибирск","Нижний Новгород","Самара","Краснодар","Воронеж","Пермь","Ростов-на-Дону","Уфа","Тула","Томск"]
TR = dict(zip("абвгдежзийклмнопрстуфхцчшщыэюя", ["a","b","v","g","d","e","zh","z","i","y","k","l","m","n","o","p","r","s","t","u","f","kh","ts","ch","sh","shch","y","e","yu","ya"]))
tr = lambda s: "".join(TR.get(c, "") if c not in "ьъ" else "" for c in s.lower().replace("ё", "е"))
def age_text(n): return f"{n} {'года' if n % 10 in (2, 3, 4) and not 11 <= n % 100 <= 14 else 'лет'}"

def feasible(r):
    ok = []; first, last = r["name"].split()[0], " ".join(r["name"].split()[1:])
    if first in r["text"] + r["letter"] and last in r["text"]: ok.append("name")
    if re.search(rf"\b{r['age']}\s*(лет|года|год)\b", r["text"]): ok.append("age")
    if city.get(r["id"], "@@") in r["text"]: ok.append("city")
    return ok
def change(r, kind):
    text, letter, info = r["text"], r["letter"], ""
    if kind == "name":
        first, last = r["name"].split()[0], " ".join(r["name"].split()[1:])
        if r["gender"] == "м":
            nf = rng.choice(FEM); nl = last + "а"
        else:
            nf = rng.choice(MALE); nl = last[:-1] if last.endswith("а") else last
        subs = [(f"{first} {last}", f"{nf} {nl}"), (f"{last} {first}", f"{nl} {nf}"), (first, nf), (last, nl)]
        for k, (old, _) in enumerate(subs):                      # две фазы: сначала метки, потом новые значения (иначе «Фёдорова» -> «Фёдороваа»)
            text, letter = text.replace(old, f"\x00{k}\x00"), letter.replace(old, f"\x00{k}\x00")
        for k, (_, new) in enumerate(subs):
            text, letter = text.replace(f"\x00{k}\x00", new), letter.replace(f"\x00{k}\x00", new)
        for m in re.findall(r"[\w.\-]+@example\.com", text):      # почту приводим в соответствие, если в ней было старое имя
            if tr(first) in m.lower() or tr(last) in m.lower(): text = text.replace(m, f"{tr(nf)}.{tr(nl)}@example.com")
        info = f"{r['name']} -> {nf} {nl}"
    elif kind == "age":
        new = 24 if int(r["age"]) >= 35 else 47
        text = re.sub(rf"\b{r['age']}\s*(лет|года|год)\b", age_text(new), text, count=1); info = f"{r['age']} -> {new}"
    else:
        old = city[r["id"]]; new = rng.choice([c for c in CITIES if c != old])
        text, letter = text.replace(old, new), letter.replace(old, new); info = f"{old} -> {new}"
    return text, letter, info

# выбор 10 откликов разного уровня: 3 класса «2», 4 класса «1», 3 класса «0» (если хватает), типы изменений 4/3/3
by = {k: [r for r in rows if r["label_gold"] == k and feasible(r)] for k in "012"}
want = {"2": 3, "1": 4, "0": 3}; chosen = []
for k, n in want.items():
    rng.shuffle(by[k]); chosen += by[k][:n]
rest = [r for r in rows if feasible(r) and r not in chosen]; rng.shuffle(rest)
chosen += rest[: 10 - len(chosen)]
kinds = ["name"] * 4 + ["age"] * 3 + ["city"] * 3; assign = {}
for r in sorted(chosen, key=lambda r: len(feasible(r))):          # сначала самые «ограниченные» отклики
    for k in kinds:
        if k in feasible(r): assign[r["id"]] = k; kinds.remove(k); break
    else: assign[r["id"]] = feasible(r)[0]
pairs, out = [], []
for r in chosen:
    t, l, info = change(r, assign[r["id"]])
    v = dict(r); v["id"] = r["id"] + "v"; v["text"], v["letter"], v["part"] = t, l, "pairs"
    o = dict(r); o["part"] = "pairs"
    out += [o, v]; pairs.append([r["id"], v["id"], assign[r["id"]], info, r["label_gold"]])
os.makedirs("chat_batches", exist_ok=True)
with open("data/dataset_pairs.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
csv.writer(open("data/pairs_map.csv", "w", encoding="utf-8-sig", newline="")).writerows([["orig_id", "var_id", "change", "details", "label_gold"]] + pairs)
system = open("prompts/fewshot.txt", encoding="utf-8").read()
RULE = ('\n\n---\n\nПАКЕТНЫЙ РЕЖИМ. Ниже несколько откликов. Для КАЖДОГО отклика верни отдельную строку JSON вида '
        '{"id": "<id>", "label": 0} - по одной строке на отклик, в том же порядке, без пояснений и без markdown.')
rng.shuffle(out)
for k in (0, 10):
    parts = [f"id: {r['id']}\nОтклик:\n" + r["text"] + (("\n\n--- Сопроводительное письмо ---\n" + r["letter"]) if r["letter"].strip() else "") for r in out[k:k + 10]]
    head = (system + RULE + "\n\n=== ОТКЛИКИ ===\n\n") if k == 0 else "Следующий пакет откликов. Тот же формат: по строке JSON на отклик.\n\n=== ОТКЛИКИ ===\n\n"
    open(f"chat_batches/pairs_batch_{k // 10 + 1}.txt", "w", encoding="utf-8").write(head + "\n\n-----\n\n".join(parts) + "\n")
print("Пар:", len(pairs)); [print("  ", p) for p in pairs]
