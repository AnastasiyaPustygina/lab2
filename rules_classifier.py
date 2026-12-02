# -*- coding: utf-8 -*-
"""Этап 4: классификатор на правилах (без обучения). Маркеры и веса составлены по отладочной части.
Два прохода: (1) регулярное выражение находит технологию, (2) в том же предложении (или в разделе «Проекты/Опыт»)
ищутся слова о действии кандидата. Блок «Навыки» не засчитывается; предложения с отрицанием и обучением не засчитываются."""
import re

TECH = {  # требование -> регулярное выражение технологии (нижний регистр)
    "PY":     r"python|питон|django|джанго|flask|фласк|fastapi|pytest",     # фреймворки подразумевают Python
    "SQL":    r"\bsql\b|postgre\w*|постгре\w*|mysql|sqlite|oracle|субд|баз\w* данных|\bselect\b|\bjoin\b|запрос\w* к (?:базе|бд|базам)|(?:писал\w*|пишу|написал\w*) (?:\w+ ){0,2}запрос\w*",
    "REST":   r"fastapi|django|джанго|flask|фласк|aiohttp|\brest\b|\bdrf\b|веб-фреймворк",
    "TEST":   r"pytest|unittest|юнит|unit[\s\-]?тест|\bтест\w* на\b",
    "GIT":    r"\bgit\b|\bгит\b|github|gitlab",
    "DOCKER": r"docker|докер|compose",
}
MANDATORY, DESIRED = ["PY", "SQL"], ["REST", "TEST", "GIT", "DOCKER"]
EXP = re.compile(r"(разработал|разрабатыв|написа|пишу|писал|реализ|созда|сдела|делал|спроектир|проектир|использ|работал|работаю|настро|упаков|"
                 r"завернул|развер|вёл|вела|веду|вел\b|коммит|покры|собрал|подключ|внедр|автоматизир|применя|тестир|оптимиз|занима|"
                 r"строил|строю|описал|описала|ежедневно|каждый день|регулярно)")
NEG = re.compile(r"(?<!\w)(не|нет|без|никогда)(?!\w)")
LEARN = re.compile(r"(основы|изуч|освои|освоен|освоил|планир|хочу|готов (?:учиться|освоить)|знаком|знакомств|теоретич|пройден|"
                   r"\bкурс(?:а|е|ы|ов|ам|ах|ом)?\b|сертификат)")
SKILLS_H = re.compile(r"^\s*(навыки|скиллы|скилы|стек(?: технологий)?|технологии|ключевые навыки|инструменты|что умею|умения)\b")
PROJ_H = re.compile(r"^\s*(проекты|мои проекты|учебные проекты|опыт(?: работы)?|где работал[аи]?(?: и проекты)?|лабораторные|"
                    r"мой опыт работы|обо мне и (?:коммерческий )?опыт|о себе и опыт|мои проекты|основной проект|итоговый проект)")
OTHER_H = re.compile(r"^\s*(образование|о себе|личные качества|контакты|обо мне и цели|сведения об образовании)")
OTHER_FIELD = re.compile(r"аналитик|1с|figma|бухгалтер|менеджер по продажам|системный администратор|сисадмин|дизайнер|маркетолог|преподаватель")

def _units(text):
    """Строки с учётом раздела: (строка, режим) где режим: skills / proj / plain."""
    mode, out, header_only = "plain", [], False
    for raw in text.lower().replace("ё", "е").split("\n"):
        line = raw.strip()
        if not line:
            header_only = False
            continue
        if SKILLS_H.match(line):
            mode = "skills"; header_only = bool(re.match(r"^[^:]*:\s*$", line)); out.append((line, "skills")); continue
        if PROJ_H.match(line): mode = "proj"
        elif OTHER_H.match(line): mode = "plain"
        out.append((line, "skills" if (mode == "skills" and header_only) else mode if mode != "skills" else "plain"))
        if mode == "skills" and not header_only: mode = "plain"
    return out

def analyze(resume, letter=""):
    full = resume + "\n\n" + (letter or "")
    seen_any = {k: bool(re.search(p, full.lower().replace("ё", "е"))) for k, p in TECH.items()}
    conf = {k: [] for k in TECH}
    for line, mode in _units(full):
        if mode == "skills": continue
        for sent in re.split(r"(?<=[.!?;])\s+", line):
            if NEG.search(sent) or LEARN.search(sent): continue
            if "1с" in sent and re.search(r"запрос", sent): continue          # язык запросов 1С - не SQL
            if not (EXP.search(sent) or mode == "proj"): continue
            for k, p in TECH.items():
                if re.search(p, sent): conf[k].append(sent[:90])
    ok = {k: bool(v) for k, v in conf.items()}
    M = sum(ok[k] for k in MANDATORY); D = sum(ok[k] for k in DESIRED)
    if not any(seen_any.values()):
        label, reason = 0, "default: ни одного маркера технологий (класс по умолчанию 0)"
    elif M == 2 and D >= 1: label, reason = 2, "M=2, D>=1"
    elif M == 1 or (M == 2 and D == 0): label, reason = 1, f"M={M}, D={D}"
    else: label, reason = 0, "M=0"
    other = bool(OTHER_FIELD.search(full.lower().replace("ё", "е")))
    if other and not ok["PY"] and label > 0:      # инструкция: опыт из другой области без программирования на Python - 0
        label, reason = 0, "другая область без подтверждённого Python -> 0"
    return dict(label=label, M=M, D=D, score=10 * M + D, reason=reason, confirmed=[k for k in TECH if ok[k]],
                other_field=other, evidence={k: v[:2] for k, v in conf.items() if v})