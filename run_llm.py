# -*- coding: utf-8 -*-
"""Этап 5.2: прогон одной модели одним промптом. Пример:  python run_llm.py --model deepseek --prompt instruction --run 1
Для всех моделей одинаковые параметры: temperature=0, max_tokens=60. Ответы, которые не удалось разобрать, не исправляются."""
import argparse, csv, json, os, re, time
ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True); ap.add_argument("--prompt", required=True, choices=["naive", "instruction", "fewshot"])
ap.add_argument("--run", type=int, default=1); ap.add_argument("--part", default="test", choices=["test", "debug", "pairs"])
a = ap.parse_args()
cfg = next(m for m in json.load(open("models.json", encoding="utf-8"))["models"] if m["name"] == a.model)
PROVIDER = cfg.get("provider", "openai")
if PROVIDER == "gigachat":
    from gigachat import GigaChat
    _kw = dict(credentials=os.environ[cfg["api_key_env"]], scope=cfg.get("scope", "GIGACHAT_API_PERS"), model=cfg["model"])
    if os.environ.get("GIGACHAT_CA"): _kw["ca_bundle_file"] = os.environ["GIGACHAT_CA"]      # сертификат НУЦ Минцифры (.cer/.pem)
    else: _kw["verify_ssl_certs"] = False                                                  # запасной вариант без сертификата
    giga = GigaChat(**_kw)
else:
    from openai import OpenAI
    client = OpenAI(base_url=cfg["base_url"], api_key=os.environ.get(cfg["api_key_env"], "none"))

def call_model(msgs):
    """Возвращает (текст ответа, токены входа, токены выхода). Параметры одинаковы для всех моделей: temperature=0, max_tokens=60."""
    if PROVIDER == "gigachat":
        try: resp = giga.chat({"messages": msgs, "temperature": 0, "max_tokens": 60})
        except Exception as e:
            if "temperature" not in str(e).lower(): raise
            print("GigaChat не принял temperature=0, использую 0.01 (зафиксируйте это в отчёте)"); resp = giga.chat({"messages": msgs, "temperature": 0.01, "max_tokens": 60})
        return resp.choices[0].message.content or "", resp.usage.prompt_tokens, resp.usage.completion_tokens
    resp = client.chat.completions.create(model=cfg["model"], messages=msgs, temperature=0, max_tokens=60)
    return resp.choices[0].message.content or "", resp.usage.prompt_tokens, resp.usage.completion_tokens
system = open(f"prompts/{a.prompt}.txt", encoding="utf-8").read()
DATA = "data/dataset_pairs.csv" if a.part == "pairs" else "data/dataset_gold.csv"
rows = [r for r in csv.DictReader(open(DATA, encoding="utf-8-sig")) if r["part"] == a.part]
os.makedirs("out", exist_ok=True); path = f"out/llm_{a.model}_{a.prompt}_run{a.run}_{a.part}.csv"
cols = ["id", "label", "parsed", "raw", "seconds", "tokens_in", "tokens_out", "cost"]
done = {r["id"] for r in csv.DictReader(open(path, encoding="utf-8-sig"))} if os.path.exists(path) else set()
f = open(path, "a", encoding="utf-8-sig", newline=""); w = csv.DictWriter(f, fieldnames=cols)
if not done: w.writeheader()
def parse(raw, rid):
    m = re.search(r"\{.*?\}", raw, re.S)
    try:
        d = json.loads(m.group(0)); lab = d.get("label")
        if str(d.get("id")) == rid and lab in (0, 1, 2, "0", "1", "2", "не уверен"): return str(lab), 1
    except Exception: pass
    return "", 0
for r in rows:
    if r["id"] in done: continue
    body = r["text"] + (("\n\n--- Сопроводительное письмо ---\n" + r["letter"]) if r["letter"].strip() else "")
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": f"id: {r['id']}\nОтклик:\n{body}"}]
    res = None
    for attempt in range(3):
        try:
            t0 = time.time(); res = call_model(msgs); dt = time.time() - t0; break
        except Exception as e:
            print("ошибка запроса:", e); time.sleep(3 * (attempt + 1))
    if res is None:
        w.writerow(dict(id=r["id"], label="", parsed=0, raw="REQUEST_FAILED", seconds=0, tokens_in=0, tokens_out=0, cost=0)); f.flush(); continue
    raw, ti, to = res; lab, ok = parse(raw, r["id"])
    cost = (ti * cfg["price_in_per_m"] + to * cfg["price_out_per_m"]) / 1e6
    w.writerow(dict(id=r["id"], label=lab, parsed=ok, raw=raw.replace("\n", " "), seconds=round(dt, 2), tokens_in=ti, tokens_out=to, cost=round(cost, 6)))
    f.flush(); print(r["id"], lab or "НЕ РАЗОБРАНО")
print("Сохранено:", path)
