# -*- coding: utf-8 -*-
"""
Quality Mastery Index (QMI v2.1, stdlib-only)
Canonical Mathematical Evaluation Tool for Literary AI Agents (EN/DE/FR -> RU)
Based on the Golden Canon of Russian Literary Translation (Gal, Chukovsky, Lozinsky).
Zero External Dependencies (Python 3.8+ standard library only).
"""

import argparse
import json
import math
import re
import sys

# Language Corridors for Word Count Ratios (Ru_Words / Src_Words)
# base_u calibrated for stemmed Type-Token Ratio (stem_ru / stem_src)
LANG_CORRIDORS = {
    "EN": {"min_opt": 0.81, "max_opt": 0.92, "warn_low": 0.75, "warn_high": 0.98, "base_u": 1.18},
    "DE": {"min_opt": 0.92, "max_opt": 1.05, "warn_low": 0.85, "warn_high": 1.12, "base_u": 1.05},
    "FR": {"min_opt": 0.73, "max_opt": 0.86, "warn_low": 0.68, "warn_high": 0.92, "base_u": 1.15},
}

# Hard bureaucratic markers (-2.0 penalty each)
HARD_BUREAUCRATIC_PATTERNS = [
    r'\bявля(?:ет|ют|л|ла|ло|ли)ся\b',
    r'\bиме(?:ет|ют|л|ла|ло|ли)\s+место\b',
    r'\bсо\s+стороны\b',
    r'\bв\s+отношении\b',
    r'\bв\s+плане\b',
    r'\bфакт\s+того\b',
    r'\bосуществля(?:ет|ют|л|ла|ло|ли)(?:ся)?\b',
    r'\bпроизводи(?:т|л|ла|ло|ли)(?:ся)?\s+(?:осмотр|выстрел|замер|расчет|поиск|арест)\b',
    r'\bв\s+целях\b',
]

# Soft stylistic warnings (-0.5 penalty each; allowed in stylized character speech, audited at Level 2)
SOFT_BUREAUCRATIC_PATTERNS = [
    r'\bданн(?:ый|ая|ое|ые|ого|ой|ому|ым|ом)\b',
    r'\bнек(?:ий|ая|ое|ие|ого|ой|ому|им|ом)\b',
]

# Syntactic calques & split-predicate nominalizations (penalized above length-scaled allowance)
CALQUE_PATTERNS = [
    r'\bс\s+(?:удивлением|любопытством|интересом|облегчением|осторожностью|тревогой|ужасом)\b',
    r'\bприня(?:л|ла|ло|ли|ть)\s+решени[ея]\b',
    r'\bоказа(?:л|ла|ло|ли|ть)\s+(?:влияни[ея]|воздействи[ея]|помощь|сопротивлени[ея])\b',
    r'\bсдела(?:л|ла|ло|ли|ть)\s+шаг\b',
    r'\bнаходи(?:лся|лась|лось|лись|ться)\s+в\s+состоянии\b',
    r'\bпредставля(?:ет|ют|л|ла|ло|ли)\s+собой\b',
    r'\b(?:ощути|ощуща|испыта|испытыва)(?:л|ла|ло|ли|ет|ют|ть)\s+чувств[оа]\b',
]

PASSIVE_EXCLUSIONS = {
    'уверен', 'уверена', 'уверено', 'уверены',
    'согласен', 'согласна', 'согласны',
    'должен', 'должна', 'должно', 'должны',
    'наивен', 'наивна', 'наивны',
    'пьян', 'пьяна', 'пьяно', 'пьяны',
    'беременна', 'беременны',
    'готов', 'готова', 'готово', 'готовы',
    'нужен', 'нужна', 'нужно', 'нужны',
    'болен', 'больна', 'больно', 'больны',
    'виновен', 'виновна', 'виновны', 'невинен', 'невинна', 'невинны',
    'известен', 'известна', 'известно', 'известны', 'неизвестен', 'неизвестна',
    'свободен', 'свободна', 'свободно', 'свободны',
    'спокоен', 'спокойна', 'спокойно', 'спокойны',
    'достоин', 'достойна', 'достойно', 'достойны',
    'равен', 'равна', 'равно', 'равны',
    'виден', 'видна', 'видно', 'видны',
    'слышен', 'слышна', 'слышно', 'слышны',
    'полон', 'полна', 'полно', 'полны',
    'беден', 'бедна', 'бедно', 'бедны',
    'бледен', 'бледна', 'бледно', 'бледны',
    'верен', 'верна', 'верно', 'верны',
    'страшен', 'страшна', 'страшно', 'страшны',
    'опасен', 'опасна', 'опасно', 'опасны',
    'прекрасен', 'прекрасна', 'прекрасно', 'прекрасны',
    'ужасен', 'ужасна', 'ужасно', 'ужасны',
    'сыт', 'сыта', 'сыты', 'сердит', 'сердита', 'сердиты', 'знаменит', 'знаменита',
    'результат', 'момент', 'секрет', 'портрет', 'билет', 'ответ', 'совет', 'привет',
    'свет', 'цвет', 'предмет', 'брат', 'солдат', 'халат', 'бандит', 'гранит', 'магнит',
    'кредит', 'визит', 'аппетит', 'план', 'карман', 'стакан', 'диван', 'капитан',
    'великан', 'океан', 'роман', 'тиран', 'туман', 'обман',
}

# Stop-list of non-verb Russian tokens that share surface suffixes with verbs
NON_VERB_WORDS = {
    'нет', 'да', 'или', 'ли', 'лишь', 'хотя', 'почти', 'тут', 'там', 'где', 'куда', 'откуда',
    'меня', 'тебя', 'себя', 'его', 'её', 'их', 'мне', 'тебе', 'себе', 'мной', 'тобой', 'собой',
    'моя', 'твоя', 'своя', 'чья', 'вся', 'моим', 'твоим', 'своим', 'нашим', 'вашим', 'этим', 'тем',
    'всем', 'кем', 'чем', 'одним', 'другим', 'таким', 'каким', 'всяким', 'многим',
    'стол', 'пол', 'стул', 'зал', 'бал', 'вал', 'канал', 'сигнал', 'скандал', 'финал', 'журнал',
    'металл', 'генерал', 'адмирал', 'квартал', 'материал', 'идеал', 'кристалл', 'подвал', 'провал',
    'обвал', 'привал', 'перевал', 'бокал', 'вокзал', 'овал', 'штурвал', 'кинжал', 'маршал', 'капитал',
    'арсенал', 'персонал', 'потенциал', 'предел', 'отдел', 'удел', 'прицел', 'мел', 'цел', 'смел', 'бел',
    'угол', 'чехол', 'узел', 'осел', 'козел', 'посол', 'глагол', 'ореол', 'протокол', 'произвол',
    'разгул', 'караул', 'титул', 'модуль', 'аул', 'пыл', 'тыл', 'крокодил', 'дебил',
    'дело', 'тело', 'стекло', 'зеркало', 'мыло', 'рыло', 'шило', 'крыло', 'число', 'кресло',
    'масло', 'весло', 'русло', 'ремесло', 'горло', 'дупло', 'тепло', 'светло', 'начало', 'одеяло',
    'правило', 'светило', 'чудило', 'сила', 'пила', 'игла', 'мгла', 'стрела', 'скала', 'зола',
    'смола', 'пчела', 'хвала', 'юла', 'скула', 'шкала', 'могила', 'кобыла', 'перила', 'чернила',
    'дела', 'тела', 'земля', 'земли', 'семья', 'семьи', 'мысль', 'мысли', 'пыль', 'пыли',
    'соль', 'соли', 'роль', 'роли', 'боль', 'боли', 'доля', 'доли', 'воля', 'воли', 'даль', 'дали',
    'цель', 'цели', 'щель', 'щели', 'ель', 'ели', 'мель', 'мели', 'пуля', 'пули', 'нуль', 'нули',
    'мать', 'кровать', 'память', 'печать', 'рать', 'стать', 'знать', 'зять', 'тесть', 'путь',
    'ртуть', 'прыть', 'муть', 'жуть', 'сыть', 'нить', 'плеть', 'сеть', 'клеть', 'мечеть', 'треть',
    'четверть', 'скатерть', 'шерсть', 'нефть', 'плоть', 'кость', 'гость', 'трость', 'горсть', 'кисть',
    'грусть', 'месть', 'лесть', 'честь', 'весть', 'совесть', 'повесть', 'зависть', 'ненависть',
    'смерть', 'власть', 'часть', 'страсть', 'пасть', 'масть', 'снасть', 'напасть', 'сласть',
    'пять', 'шесть', 'девять', 'десять', 'двадцать', 'тридцать',
    'ночь', 'дочь', 'речь', 'печь', 'прочь', 'точь', 'желчь', 'мощь', 'вещь', 'дичь', 'течь',
    'свет', 'цвет', 'ответ', 'привет', 'совет', 'запрет', 'билет', 'портрет', 'секрет', 'кабинет',
    'предмет', 'букет', 'пакет', 'скелет', 'сюжет', 'бюджет', 'дуэт', 'силуэт', 'банкет', 'паркет',
    'жакет', 'жилет', 'браслет', 'рулет', 'омлет', 'монет', 'газет', 'конфет', 'котлет', 'ракет', 'планет',
    'поэт', 'комитет', 'авторитет', 'университет', 'факультет', 'приоритет', 'суверенитет', 'иммунитет',
    'брат', 'солдат', 'халат', 'аппарат', 'результат', 'автомат', 'адвокат', 'депутат', 'кандидат',
    'формат', 'плакат', 'закат', 'прокат', 'аромат', 'томат', 'салат', 'домкрат', 'мандат', 'квадрат',
    'агрегат', 'дипломат', 'демократ', 'бюрократ', 'аристократ', 'реферат', 'экспонат', 'комбинат',
    'институт', 'маршрут', 'статут', 'минут', 'батут', 'лоскут', 'омут', 'хомут', 'прут', 'кнут',
    'бандит', 'гранит', 'магнит', 'кредит', 'визит', 'аппетит', 'дефицит', 'транзит', 'паразит',
    'композит', 'метеорит', 'алфавит', 'фаворит', 'лимит', 'динамит', 'орбит', 'москит', 'щит', 'кит',
    'уют', 'приют', 'салют', 'кают', 'валют', 'парашют', 'ребят', 'телят', 'котят', 'щенят', 'поросят',
    'цыплят', 'гусят', 'утят', 'ягнят', 'мышат', 'медвежат', 'волчат', 'зверят',
    'прав', 'жив', 'здоров', 'ленив', 'красив', 'счастлив', 'учтив', 'терпелив', 'правдив', 'лжив',
    'болтлив', 'молчалив', 'гнев', 'хлев', 'лев', 'посев', 'припев', 'напев', 'обрыв', 'порыв', 'прорыв',
    'отрыв', 'взрыв', 'прилив', 'отлив', 'залив', 'пролив', 'мотив', 'актив', 'пассив', 'архив',
    'коллектив', 'позитив', 'негатив', 'сплав', 'устав', 'состав', 'сустав', 'рукав', 'нрав', 'удав', 'против',
    'время', 'имя', 'пламя', 'племя', 'знамя', 'семя', 'бремя', 'стремя', 'вымя', 'темя',
    'временем', 'именем', 'знаменем', 'пламенем', 'морем', 'полем', 'горем', 'краем', 'чаем', 'раем',
    'случаем', 'обычаем', 'боем', 'строем', 'роем', 'слоем', 'ключом', 'сердцем', 'солнцем', 'лицом',
    'камнем', 'огнем', 'днем', 'конем', 'путем', 'дождем', 'вождем', 'рублем', 'королем', 'гостем',
    'зверем', 'здоровьем', 'счастьем', 'ружьем', 'бельем', 'питьем', 'житьем', 'бытьем',
    'стаю', 'шею', 'аллею', 'идею', 'галерею', 'фею', 'колею', 'змею', 'краю', 'чаю', 'раю', 'маю',
    'случаю', 'обычаю', 'трамваю', 'лицо', 'окно', 'тишь', 'плешь', 'брешь', 'мышь',
    'заря', 'моря', 'поля', 'горя', 'царя', 'коня', 'огня', 'дня', 'парня', 'боя', 'слоя', 'строя', 'героя',
    'покоя', 'мая', 'чая', 'края', 'рая', 'змея', 'судья', 'друзья', 'братья', 'листья', 'крылья', 'перья',
    'стулья', 'ружья', 'зверья', 'белья', 'жилья', 'свинья', 'статья', 'скамья', 'ладья', 'полынья',
    'воробья', 'соловья', 'муравья', 'ручья', 'уровня', 'ливня', 'гребня', 'корня', 'камня', 'ремня',
    'воскресенья', 'мгновенья', 'волненья', 'терпенья', 'теченья', 'решенья', 'творенья', 'значенья',
    'столом', 'окном', 'домом', 'голосом', 'светом', 'моментом', 'результатом', 'воображения', 'зрения',
    'зверя', 'рубля', 'короля', 'учителя', 'писателя', 'читателя', 'жителя', 'зрителя', 'родителя',
    'служителя', 'строителя', 'хранителя', 'корабля', 'фонаря', 'секретаря', 'словаря',
    'января', 'февраля', 'сентября', 'октября', 'ноября', 'декабря', 'алтаря', 'пузыря', 'богатыря',
    'монастыря', 'снегиря', 'сухаря', 'главаря', 'дикаря', 'бунтаря', 'звонаря', 'пекаря', 'лекаря',
    'токаря', 'слесаря', 'знахаря', 'пахаря', 'лодыря', 'пустыря', 'штыря', 'угля', 'кремля', 'стебля',
    'журавля', 'гусля', 'госпиталя', 'тополя', 'фестиваля', 'рояля', 'руля', 'нуля', 'хмеля', 'шмеля',
    'киселя', 'костыля', 'июля', 'куля', 'кастрюля',
}

VERB_SUFFIX_RE = re.compile(
    r'^(?:'
    r'[а-яё]{2,}(?:[аяеиыоу](?:л|ла|ло|ли)(?:сь|ся)?)|'
    r'[а-яё]{2,}(?:[аяеиыоу]ть(?:ся)?)|'
    r'[а-яё]+(?:йти|сти|зти|чти)(?:сь|ся)?|'
    r'[а-яё]{2,}(?:ечь|очь|ячь|ичь)(?:ся)?|'
    r'[а-яё]{2,}(?:ает|яет|еет|ует|юет|оет|ают|яют|еют|уют|юют|оют)(?:ся)?|'
    r'[а-яё]{2,}(?:ешь|ишь|ете|ите|ёшь|ёте)(?:ся)?|'
    r'[а-яё]{2,}(?:тся|ться)|'
    r'[а-яё]{2,}(?:аем|яем|еем|уем|юем|оем)(?:ся)?|'
    r'[а-яё]{2,}(?:аю|яю|ею|ствую)|'
    r'[а-яё]{2,}(?:юсь|усь)|'
    r'[а-яё]{2,}(?:[аяеиыу]в(?:ши(?:сь|ся)?)?)|'
    r'[а-яё]{2,}(?:аясь|яясь|еясь|уясь|дя|зя|ся|вя|мя|ря|ча|жа|ша|ща)(?:сь)?|'
    r'[а-яё]{2,}(?:[бвгдзклмнпрстфхцчшщ](?:ит|ат|ят|ут|ет|ёт))|'
    r'[а-яё]*(?:буд|стан|пойм|возьм|начн|прид|уйд|выйд|войд|найд|скаж|покаж|мож|помож|пройд|сяд|ляж|умр|жив|зов|бер|нес|вед|вез|дад|ед|ид|беж)(?:ем|им)(?:ся)?|'
    r'(?:есть|мог|смог|помог|лег|лёг|погиб|исчез|высох|умер|замер|шел|шёл|пришел|пришёл|ушел|ушёл|вышел|вошел|вошёл|нашел|нашёл|прошел|прошёл|дошел|дошёл|обошел|обошёл|подошел|подошёл|перешел|перешёл|буду|будет|будут|будешь|будем|будете|стану|станет|станут|вижу|смотрю|говорю|бегу|иду|сижу|пишу|скажу|могу|хочу|стою|бою|пою|даю|дам|даст|дадут|ем|ест|едят|толкую|бунтую|рисую)'
    r')$'
)

NON_VERB_REGEX = re.compile(
    r'(?:'
    r'ость$|ости$|есть$|ести$|'
    r'(?:ск|цк|чн|шн|щн|жн|еньк|оньк|ическ|альн|ельн|ительн|ованн|енн|анн)им$|'
    r'(?:ием|ьем|нием|тием|ния|тия|ея|ая|яя)$|'
    r'^[а-яё]+(?:ия|ье|ня)$'
    r')'
)


def stem_src(word, lang="EN"):
    """Lightweight dependency-free suffix stemmer for EN/DE/FR."""
    if len(word) <= 3:
        return word
    if lang == "EN":
        suffixes = ('ational', 'tional', 'enci', 'anci', 'izer', 'ising', 'izing', 'ation', 'ator',
                    'alism', 'iveness', 'fulness', 'ousness', 'aliti', 'iviti', 'biliti', 'ingly',
                    'edly', 'ness', 'ment', 'able', 'ible', 'ing', 'ies', 'ied', 'ed', 'ly', 'es', 's')
    elif lang == "DE":
        suffixes = ('ungen', 'heiten', 'keiten', 'schaft', 'lichen', 'ische', 'isch', 'heit', 'keit',
                    'ung', 'ern', 'ten', 'tet', 'en', 'er', 'es', 'em', 'te', 'e', 's')
    else:  # FR
        suffixes = ('issements', 'issement', 'ations', 'ation', 'ements', 'ement', 'euses', 'euse',
                    'aient', 'ions', 'iez', 'ons', 'ez', 'ant', 'ent', 'és', 'ée', 'es', 'e', 's')
    for suf in suffixes:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[:-len(suf)]
    return word


def stem_ru(word):
    """Lightweight dependency-free suffix stemmer for Russian."""
    if len(word) <= 3:
        return word
    suffixes = (
        'ировавши', 'ывавши', 'ивши', 'авши', 'явши', 'вшись', 'вши',
        'ировать', 'ывать', 'овать', 'евать',
        'аться', 'яться', 'иться', 'еться', 'ться',
        'ившись', 'авшись', 'явшись', 'увшись',
        'ющими', 'ящими', 'ущими', 'ащими', 'енными', 'анными', 'ированными',
        'иями', 'ями', 'ами', 'ость', 'ости', 'остью', 'ство', 'ства', 'ству', 'ством', 'стве',
        'ение', 'ения', 'ению', 'ением', 'ении', 'ание', 'ания', 'анию', 'анием', 'ании',
        'ского', 'скому', 'ским', 'ском', 'ской', 'скую', 'ские', 'ских', 'скими',
        'ного', 'ному', 'ным', 'ном', 'ной', 'ную', 'ные', 'ных', 'ными',
        'ого', 'его', 'ому', 'ему', 'ими', 'ыми', 'ых', 'их', 'ой', 'ей', 'ую', 'юю',
        'ая', 'яя', 'ое', 'ее', 'ые', 'ие',
        'ешь', 'ишь', 'ете', 'ите', 'ает', 'яет', 'еет', 'ует', 'юет', 'ают', 'яют', 'еют', 'уют', 'юют',
        'ала', 'яла', 'ела', 'ила', 'ыла', 'ула', 'али', 'яли', 'ели', 'или', 'ыли', 'ули',
        'ало', 'яло', 'ело', 'ило', 'ыло', 'уло',
        'ать', 'ять', 'еть', 'ить', 'ыть', 'уть', 'оть',
        'ов', 'ев', 'ей', 'ам', 'ям', 'ом', 'ем', 'им', 'ым', 'ах', 'ях',
        'ся', 'сь', 'а', 'я', 'о', 'е', 'и', 'ы', 'у', 'ю', 'ь', 'й',
    )
    for suf in suffixes:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[:-len(suf)]
    return word


def is_verb_token(w):
    if w in NON_VERB_WORDS:
        return False
    if NON_VERB_REGEX.search(w):
        return False
    return bool(VERB_SUFFIX_RE.match(w))


def evaluate_texts(src_text, ru_text, lang="EN", title="Fragment"):
    lang = lang.upper()
    cfg = LANG_CORRIDORS.get(lang, LANG_CORRIDORS["EN"])

    clean_ru = re.sub(r'\{\{FN_\d+\}\}', '', ru_text)

    src_words = re.findall(r"\b[a-zA-Z\u00C0-\u024F'-]+\b", src_text.lower())
    ru_words = re.findall(r"\b[а-яёА-ЯЁ-]+\b", clean_ru.lower())

    n_src = len(src_words)
    n_ru = len(ru_words)
    if n_src == 0 or n_ru == 0:
        return {"title": title, "error": "Empty text source or translation"}

    actual_rw = n_ru / n_src

    # 1. Lozinsky Volume Invariance (S_vol)
    if cfg["min_opt"] <= actual_rw <= cfg["max_opt"]:
        s_vol = 10.0
    elif actual_rw < cfg["min_opt"]:
        span = cfg["min_opt"] - cfg["warn_low"]
        dist = cfg["min_opt"] - actual_rw
        s_vol = max(3.0, 10.0 - 2.0 * (dist / span))
    else:
        span = cfg["warn_high"] - cfg["max_opt"]
        dist = actual_rw - cfg["max_opt"]
        s_vol = max(3.0, 10.0 - 2.0 * (dist / span))
    s_vol = round(min(10.0, max(0.0, s_vol)), 1)

    # 2. Zipf-Heaps Lexical Polyphony (S_lex) using stemmed vocabulary & smooth short-dialogue calibration
    src_stems = len({stem_src(w, lang) for w in src_words})
    ru_stems = len({stem_ru(w) for w in ru_words})
    u_ratio = ru_stems / src_stems if src_stems else 0.0

    length_correction = 0.04 * math.log(max(0.25, n_src / 1000.0))
    target_u = cfg["base_u"] + length_correction

    if u_ratio >= target_u:
        s_lex = 10.0
    else:
        gap = target_u - u_ratio
        s_lex = max(4.0, 10.0 - 20.0 * (gap ** 2))
    s_lex = round(min(10.0, s_lex), 1)

    # 3. Nora Gal Verbal Dynamo (S_verb) - pure calibrated verb density
    verbs = [w for w in ru_words if is_verb_token(w)]
    verb_pct = (len(verbs) / n_ru) * 100

    if verb_pct >= 15.5:
        s_verb = 10.0
    elif verb_pct >= 13.5:
        s_verb = 9.0 + (verb_pct - 13.5) * 0.5
    elif verb_pct >= 11.5:
        s_verb = 7.5 + (verb_pct - 11.5) * 0.75
    else:
        s_verb = max(3.0, 7.5 - (11.5 - verb_pct) * 0.9)
    s_verb = round(min(10.0, s_verb), 1)

    # 4. Scale-Invariant Stylistic Purity (S_purity)
    lower_ru = clean_ru.lower()
    hard_bur = sum(len(re.findall(p, lower_ru)) for p in HARD_BUREAUCRATIC_PATTERNS)
    soft_bur = sum(len(re.findall(p, lower_ru)) for p in SOFT_BUREAUCRATIC_PATTERNS)
    calque_count = sum(len(re.findall(p, lower_ru)) for p in CALQUE_PATTERNS)

    passives = re.findall(
        r'\b(был|была|было|были|будет|будут|стал|стала|стало|стали)\s+'
        r'([а-яё]{3,}(?:ан|ян|ен|ён|ован|ыт|ит|ят)(?:а|о|ы)?)\b',
        lower_ru
    )
    real_passives = [p for p in passives if p[1] not in PASSIVE_EXCLUSIONS]
    n_passives = len(real_passives)

    # Scale passive & calque allowances to text length (per 1,000 Russian words)
    allowed_passives = max(2, round((n_ru / 1000.0) * 1.5))
    allowed_calques = max(1, round((n_ru / 1000.0) * 1.0))

    s_purity = (
        10.0
        - (hard_bur * 2.0)
        - (soft_bur * 0.5)
        - (max(0, n_passives - allowed_passives) * 0.25)
        - (max(0, calque_count - allowed_calques) * 0.25)
    )
    s_purity = round(min(10.0, max(0.0, s_purity)), 1)

    # 5. Balanced Composite Score Q_total (equal 0.25 weight for each of the 4 pillars)
    q_total = 0.25 * s_vol + 0.25 * s_lex + 0.25 * s_verb + 0.25 * s_purity
    q_total = round(q_total, 1)

    # 6. Academic Status Tier
    if q_total >= 9.6:
        status = "Канонический уровень (Эталон)"
        status_icon = "🌟"
    elif q_total >= 9.0:
        status = "Корректный уровень (Высокий стандарт)"
        status_icon = "✅"
    elif q_total >= 8.0:
        status = "Требует калибровки (Зона недожима)"
        status_icon = "⚠️"
    else:
        status = "Несоответствие канону (Брак)"
        status_icon = "❌"

    return {
        "title": title,
        "lang": lang,
        "src_words": n_src,
        "ru_words": n_ru,
        "actual_rw": round(actual_rw, 3),
        "src_uniq": src_stems,
        "ru_uniq": ru_stems,
        "u_ratio": round(u_ratio, 2),
        "target_u": round(target_u, 2),
        "verb_pct": round(verb_pct, 1),
        "bureaucratic_count": hard_bur + soft_bur,
        "hard_bureaucratic_count": hard_bur,
        "soft_bureaucratic_count": soft_bur,
        "passive_count": n_passives,
        "allowed_passives": allowed_passives,
        "calque_count": calque_count,
        "allowed_calques": allowed_calques,
        "score_vol": s_vol,
        "score_lex": s_lex,
        "score_verb": s_verb,
        "score_purity": s_purity,
        "total_score": q_total,
        "status": f"{status_icon} {status}",
    }


def print_table(results):
    print("\n| Раздел / Глава | Полнота (S_vol) | Словарь (S_lex) | Глагол (S_verb) | Чистота (S_pur) | ИТОГ QMI | Статус соответствия |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: | :--- |")
    for r in results:
        if "error" in r:
            print(f"| **{r['title']}** | ERR | ERR | ERR | ERR | **N/A** | {r['error']} |")
        else:
            print(f"| **{r['title']}** | {r['score_vol']}/10 | {r['score_lex']}/10 | {r['score_verb']}/10 | {r['score_purity']}/10 | **{r['total_score']} / 10** | {r['status']} |")


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description="Quality Mastery Index (QMI v2.1) Translation Evaluator")
    parser.add_argument("--file", "-f", help="Path to translated JSON file (containing pairs array or list of chapters)")
    parser.add_argument("--orig", "-o", help="Path to original source text file")
    parser.add_argument("--trans", "-t", help="Path to translated Russian text file")
    parser.add_argument("--title", default="Fragment", help="Title of evaluated section")
    parser.add_argument("--lang", "-l", default="EN", type=str.upper, choices=["EN", "DE", "FR"], help="Source language (EN, DE, FR)")
    parser.add_argument("--json", action="store_true", help="Output raw JSON report")
    args = parser.parse_args()

    results = []

    if args.orig and args.trans:
        with open(args.orig, "r", encoding="utf-8") as f:
            src_full = f.read()
        with open(args.trans, "r", encoding="utf-8") as f:
            ru_full = f.read()
        results.append(evaluate_texts(src_full, ru_full, lang=args.lang, title=args.title))
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, list):
            for item in data:
                if "pairs" in item:
                    src_full = " ".join(p.get("en", p.get("orig", p.get("de", p.get("fr", "")))) for p in item["pairs"])
                    ru_full = " ".join(p.get("ru", "") for p in item["pairs"])
                    title = item.get("title", "Chapter")
                    results.append(evaluate_texts(src_full, ru_full, lang=args.lang, title=title))
        elif isinstance(data, dict) and "pairs" in data:
            src_full = " ".join(p.get("en", p.get("orig", p.get("de", p.get("fr", "")))) for p in data["pairs"])
            ru_full = " ".join(p.get("ru", "") for p in data["pairs"])
            title = data.get("title", "Text")
            results.append(evaluate_texts(src_full, ru_full, lang=args.lang, title=title))
    else:
        print("QMI Engine v2.1 (Calibrated, Zero Deps) - Usage:")
        print("  1. Evaluate JSON file:  python qmi_eval.py --file <data.json> [--lang EN/DE/FR]")
        print("  2. Evaluate text files: python qmi_eval.py --orig <orig.txt> --trans <ru.txt> [--lang EN/DE/FR] [--title Title]")
        sys.exit(0)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print_table(results)


if __name__ == "__main__":
    main()
