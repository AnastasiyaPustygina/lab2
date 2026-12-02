# -*- coding: utf-8 -*-
"""Проверка подключения к GigaChat одним запросом. Ключ берётся из переменной окружения GIGACHAT_AUTH_KEY."""
import os
from gigachat import GigaChat
kw = dict(credentials=os.environ["GIGACHAT_AUTH_KEY"], scope="GIGACHAT_API_PERS", model="GigaChat-2-Pro")
if os.environ.get("GIGACHAT_CA"): kw["ca_bundle_file"] = os.environ["GIGACHAT_CA"]
else: kw["verify_ssl_certs"] = False; print("Сертификат не задан: проверка SSL отключена (только для учебной работы).")
with GigaChat(**kw) as giga:
    r = giga.chat({"messages": [{"role": "user", "content": 'Ответь одной строкой JSON: {"id": "T1", "label": 1}'}], "temperature": 0, "max_tokens": 60})
    print("Ответ:", r.choices[0].message.content)
    print("Токены: вход", r.usage.prompt_tokens, "выход", r.usage.completion_tokens)
