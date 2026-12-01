# Золотой Канон Художественного Перевода (Classic Russian Translation)

[![Release](https://img.shields.io/badge/Release-v2.2.0-blue.svg)](https://github.com/lnp/classic-russian-translation/releases/tag/v2.2.0)
[![QMI](https://img.shields.io/badge/QMI-v2.0%20(Calibrated)-brightgreen.svg)](docs/qmi_spec.md)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Python%203.8%2B%20stdlib)-lightgrey.svg)](requirements.txt)
[![Audit](https://img.shields.io/badge/Audit-Autonomous%20Critic%20(WMT%20Literary)-orange.svg)](docs/critic_protocol.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Модульный открытый стандарт, математический валидатор (**Quality Mastery Index — QMI v2.0**) и протокол автономного литературного рецензирования для ИИ-агентов, созданный для преодоления «машинной стерильности» коммерческих LLM при переводе мировой классической прозы на русский язык.

![Архитектура конвейера](architecture_diagram.svg)

---

## Зачем этот проект нужен

1. **Против RLHF-санитаризации и канцелярита:** возвращает русской прозе живой глагол Норы Галь, бесстрашную авторскую оптику без эвфемизмов, синтаксис *Тема → Рема* и сохранность исторического хронотопа (без псевдорусского лубка и фени 1990-х).
2. **Против галлюцинаций и пропусков текста:** жёсткая поабзацная индексация **Source Pinning (1-к-1)**, принцип чистого листа **Tabula Rasa** (запрет подглядывать в старые переводы) и квантование длинных глав на блоки по **50–70 абзацев** против *Attention Dilution*.
3. **Против самообмана ИИ (*Progressive Disclosure*):** корневой регламент [`AGENTS.md`](AGENTS.md) сжат до **~15 КБ (~80 строк)**, чтобы гарантированно не обрезаться в системном промпте, а детальные спецификации вынесены в модули [`docs/`](docs/qmi_spec.md).

---

## Быстрый старт за 5 секунд

Валидатор `qmi_eval.py` написан **исключительно на стандартной библиотеке Python 3.8+** (*Zero External Dependencies*, без `pip install`, `torch`, `spacy` или `pymorphy2`).

```bash
git clone https://github.com/lnp/classic-russian-translation.git
cd classic-russian-translation

# 1. Проверка на демонстрационном корпусе (Ральф Эллисон, Пролог, 5 абзацев)
python qmi_eval.py --file sample_pairs.json --lang en

# 2. Запуск модульных автотестов (unittest, stdlib)
python -m unittest discover -s tests -v
```

Реальный вывод на `sample_pairs.json` (**QMI v2.0**):

```text
| Раздел / Глава | Полнота (S_vol) | Словарь (S_lex) | Глагол (S_verb) | Чистота (S_pur) | ИТОГ QMI | Статус соответствия |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Ralph Ellison - Invisible Man (Prologue Sample)** | 10.0/10 | 9.9/10 | 10.0/10 | 10.0/10 | **10.0 / 10** | 🌟 Канонический уровень (Эталон) |
```

*(Замер: 1 415 слов оригинала → 1 146 слов перевода, коэффициент сжатия `0.810`, доля чистых глаголов `15.9%`, 0 жёстких канцеляризмов.)*

---

## Архитектура: модули и шлюзы качества

Каждый юнит перевода (компактная глава $\le 80$ абзацев или квант в `50–70` абзацев) последовательно проходит два независимых шлюза:

1. **Ядро правил — [`AGENTS.md`](AGENTS.md):** активные законы переводчика (Нора Галь с защитой от гиперкомпенсации, Корней Чуковский, Михаил Лозинский, *Tabula Rasa*, *Source Pinning 1-к-1*, *Verify or Abstain*).
2. **Уровень 1 (Математика) — [`qmi_eval.py`](qmi_eval.py) и [`docs/qmi_spec.md`](docs/qmi_spec.md):**
   * $S_{\text{vol}}$ (`0.25`) — коридоры сжатия под грамматику языка (`EN: 0.81–0.92`, `DE: 0.92–1.05`, `FR: 0.73–0.86`);
   * $S_{\text{lex}}$ (`0.30`) — плотность уникальных **стеммов** по закону Ципфа — Хипса (встроенный лёгкий стеммер на stdlib);
   * $S_{\text{verb}}$ (`0.25`) — чистая доля глаголов, инфинитивов и деепричастий (`>= 15.5%` после отсева именных омонимов);
   * $S_{\text{purity}}$ (`0.20`) — дифференцированные штрафы за жёсткий канцелярит (`-2.0`), мягкие маркеры (`-0.5`), страдательный залог и кальки.
   * Проходной порог: **`Q_total >= 9.6`**.
3. **Уровень 2 (Эстетика) — [`docs/critic_protocol.md`](docs/critic_protocol.md) и [`agents/autonomous-literary-critic.md`](agents/autonomous-literary-critic.md):**
   * Изолированный критик в чистой сессии (*LLM-as-a-Judge / WMT Literary*) проверяет 100% абзацев юнита по рубрикам $J_{\text{voice}}$, $J_{\text{meta}}$, $J_{\text{prosody}}$, $J_{\text{chronotope}}$.
   * Минимум 1 раунд (`APPROVED 10.0/10`), максимум 2 раунда (таргетированная калибровка дельты + дельта-проверка).
4. **Финальный аппарат — [`docs/apparatus_and_postscripts.md`](docs/apparatus_and_postscripts.md):**
   * Культурологический сканер и денежно-правовой комментарий по принципу **Verify or Abstain** (никаких выдуманных статей законов и фальшивых цитат), условно-применимые 6 приложений и финальные послесловия.

---

## Использование CLI (`qmi_eval.py`)

```bash
# JSON с массивом глав или объектом {"title": "...", "pairs": [{"en": "...", "ru": "..."}]}
python qmi_eval.py --file book_translated_data.json --lang en

# Два текстовых файла (поддерживаются EN, DE, FR)
python qmi_eval.py --orig original_de.txt --trans translation_ru.txt --lang de --title "Глава 1"

# Машиночитаемый вывод для CI/CD
python qmi_eval.py --file sample_pairs.json --lang en --json
```

---

## Как подключить Канон к вашему ИИ-агенту

* **Google Antigravity / Gemini CLI:** скопируйте [`AGENTS.md`](AGENTS.md) и каталог [`docs/`](docs/) в рабочее пространство (или переименуйте копию `AGENTS.md` в `GEMINI.md` / `.gemini/rules/AGENTS.md`). Определение критика — [`agents/autonomous-literary-critic.md`](agents/autonomous-literary-critic.md).
* **Cursor IDE:** скопируйте [`AGENTS.md`](AGENTS.md) и `docs/` в корень и добавьте в `.cursorrules`:
  ```markdown
  При переводе художественной прозы строго следуй правилам ./AGENTS.md и подключаемым модулям в ./docs/.
  ```
* **Claude Code (Anthropic):** добавьте в `CLAUDE.md` ссылку на `AGENTS.md` и обязательный запуск `python qmi_eval.py`.
* **ChatGPT / веб-интерфейсы (лимит Custom Instructions):** поскольку полный файл превышает лимит поля Custom Instructions (1 500 символов), используйте компактный пресет ниже (566 символов), а для длинной книги загрузите `AGENTS.md` и `docs/` в файлы проекта:
  ```text
  Ты — мастер русской школы художественного перевода (Нора Галь, Чуковский, Лозинский). Работай строго с оригинала 1-к-1 (Tabula Rasa, без купюр и отсебятины). Запрещены: канцелярит (является, имел место, данный, в отношении), расщепленные сказуемые, лишние пассивы, пословные кальки (порядок слов — Тема->Рема), RLHF-сглаживание боли/брани/физиологии, деревенский лубок и поздний блатной сленг. Сохраняй голос автора (включая сухую или сатирическую речь), деньги в оригинальной валюте, а пояснения и историко-правовой контекст выноси в сноски без спойлеров и выдумки.
  ```

---

## Структура репозитория и лицензия

```text
.
├── AGENTS.md                           # Компактное ядро Канона (~15 КБ, не обрезается в контексте)
├── README.md                           # Документация проекта и быстрый старт
├── architecture_diagram.svg            # Векторная схема конвейера
├── qmi_eval.py                         # Валидатор QMI v2.0 (Python 3.8+, Zero External Deps)
├── sample_pairs.json                   # Эталонный образец (Ральф Эллисон, Пролог, 5 абзацев)
├── requirements.txt                    # Нулевые внешние зависимости
├── docs/
│   ├── qmi_spec.md                     # Формулы QMI v2.0 и языковые профили (EN/DE/FR)
│   ├── critic_protocol.md              # Протокол автономного критика (WMT Literary, 1–2 раунда)
│   └── apparatus_and_postscripts.md    # Сноски, Verify or Abstain, приложения и послесловие
├── agents/
│   └── autonomous-literary-critic.md   # Шаблон субагента-критика
├── tests/
│   └── test_qmi.py                     # Автотесты (unittest)
└── LICENSE                             # Лицензия MIT
```

Распространяется под лицензией [MIT](LICENSE).
