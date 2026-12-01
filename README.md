# Золотой Канон Художественного Перевода (Classic Russian Translation)

[![Release](https://img.shields.io/badge/Release-v2.3.0-blue.svg)](https://github.com/lnp/classic-russian-translation/releases/tag/v2.3.0)
[![QMI](https://img.shields.io/badge/QMI-v2.1%20(Scale--Invariant)-brightgreen.svg)](docs/qmi_spec.md)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Python%203.8%2B%20stdlib)-lightgrey.svg)](requirements.txt)
[![Audit](https://img.shields.io/badge/Audit-Auto--MQM%20Critic%20(5%20Rubrics)-orange.svg)](docs/critic_protocol.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Модульный открытый стандарт, масштабно-инвариантный математический валидатор (**Quality Mastery Index — QMI v2.1**) и протокол изолированного Auto-MQM рецензирования для ИИ-агентов, созданный для преодоления «машинной стерильности» коммерческих LLM при переводе мировой классической прозы на русский язык.

![Архитектура конвейера](architecture_diagram.svg)

---

## Как перевести новую книгу (скопируйте этот промпт агенту)

Чтобы не разбираться вручную, какой файл и в какой каталог положить, просто откройте ИИ-агента (Antigravity, Cursor, Claude Code и др.) в папке с вашей книгой и отправьте ему эту команду:

```text
Подключи систему художественного перевода из https://github.com/lnp/classic-russian-translation:
1. Скачай в корень моего проекта AGENTS.md, qmi_eval.py, папку docs/ и шаблон agents/autonomous-literary-critic.md.
2. Зарегистрируй изолированного субагента-критика по agents/autonomous-literary-critic.md (через define_subagent, либо используй Persona Shift по docs/critic_protocol.md, если среда одноагентная).
3. Подготовь сквозной глоссарий glossary.md по шаблону docs/glossary_template.md, распарси исходник моей книги [<укажи_файл_книги>] в индексированный массив абзацев и переводи строго по одному юниту (глава <= 80 абзацев или кванты по 50–70 абзацев) по правилам AGENTS.md: Tabula Rasa, Source Pinning 1-к-1, qmi_eval.py >= 9.6 и свежий критик на каждый юнит.
```

> [!NOTE]
> * В **Google Antigravity**, **Cursor** и многих других агентных IDE файл `AGENTS.md` в корне проекта считывается **автоматически** (переименовывать его в `GEMINI.md` не нужно).
> * Каталог `docs/` не загружается в системный промпт целиком — агент открывает его файлы сам только на соответствующих этапах (аудит критика, расчёт QMI, сноски и финал книги).

---

## Зачем этот проект нужен

1. **Против RLHF-санитаризации и канцелярита:** возвращает русской прозе живой глагол Норы Галь (с защитой от гиперкомпенсации там, где автор намеренно сух), бесстрашную авторскую оптику без эвфемизмов, синтаксис *Тема → Рема* и чистоту хронотопа (без псевдорусского лубка и фени 1990-х).
2. **Против галлюцинаций и рассогласования длинных книг:** жёсткая поабзацная индексация **Source Pinning (1-к-1)**, принцип **Tabula Rasa** (запрет подглядывать в старые переводы), квантование глав на блоки по **50–70 абзацев** и единый сквозной **Глоссарий книги** ([`docs/glossary_template.md`](docs/glossary_template.md)).
3. **Против самообмана ИИ (*Progressive Disclosure* + Auto-MQM):** компактное ядро [`AGENTS.md`](AGENTS.md) (~16 КБ, ~81 строка) не обрезается в системном промпте, а каждый юнит проверяет **свежий** изолированный критик по формуле `CRITICAL / MAJOR / MINOR` с обезличенным Раундом 2 и проверкой стыков ($\pm 1$ абзац).

---

## Быстрый старт за 5 секунд

Валидатор `qmi_eval.py` написан **исключительно на стандартной библиотеке Python 3.8+** (*Zero External Dependencies*, без `pip install`, `torch`, `spacy` или `pymorphy2`).

```bash
git clone https://github.com/lnp/classic-russian-translation.git
cd classic-russian-translation

# 1. Проверка на демонстрационном корпусе (Ральф Эллисон, Пролог, 5 абзацев)
python qmi_eval.py --file sample_pairs.json --lang en

# 2. Запуск модульных автотестов (6 тестов unittest на stdlib)
python -m unittest discover -s tests -v
```

Реальный вывод на `sample_pairs.json` (**QMI v2.1**):

```text
| Раздел / Глава | Полнота (S_vol) | Словарь (S_lex) | Глагол (S_verb) | Чистота (S_pur) | ИТОГ QMI | Статус соответствия |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Ralph Ellison - Invisible Man (Prologue Sample)** | 10.0/10 | 9.9/10 | 10.0/10 | 10.0/10 | **10.0 / 10** | 🌟 Канонический уровень (Эталон) |
```

*(Замер: 1 415 слов оригинала → 1 146 слов перевода, сжатие `0.810`, чистая глагольность `15.9%`, 0 жёстких канцеляризмов.)*

---

## Архитектура: модули и шлюзы качества

Каждый юнит перевода (компактная глава $\le 80$ абзацев или квант в `50–70` абзацев) последовательно проходит два шлюза:

1. **Ядро правил и глоссарий — [`AGENTS.md`](AGENTS.md) + [`docs/glossary_template.md`](docs/glossary_template.md):**
   * Законы Галь, Чуковского и Лозинского, *Tabula Rasa*, *Source Pinning 1-к-1*, *Verify or Abstain* и единый реестр имён/лейтмотивов между главами.
2. **Уровень 1 (Математика, равные веса 4×0.25) — [`qmi_eval.py`](qmi_eval.py) и [`docs/qmi_spec.md`](docs/qmi_spec.md):**
   * $S_{\text{vol}}$ (`0.25`) — коридоры сжатия (`EN: 0.81–0.92`, `DE: 0.92–1.05`, `FR: 0.73–0.86`);
   * $S_{\text{lex}}$ (`0.25`) — плотность уникальных **стеммов** по закону Ципфа — Хипса с плавной калибровкой под короткие диалоги;
   * $S_{\text{verb}}$ (`0.25`) — чистая доля глаголов, инфинитивов и деепричастий (`>= 15.5%` после отсева именных омонимов);
   * $S_{\text{purity}}$ (`0.25`) — масштабно-инвариантный контроль чистоты (лимиты пассивов и калек на 1 000 слов + жёсткий/мягкий канцелярит).
   * Проходной порог шлюза: **`Q_total >= 9.6`**.
3. **Уровень 2 (Auto-MQM Критик) — [`docs/critic_protocol.md`](docs/critic_protocol.md) и [`agents/autonomous-literary-critic.md`](agents/autonomous-literary-critic.md):**
   * Строго **1 юнит = 1 свежий изолированный критик** (`send_message` допустим только для Раунда 2 *того же* юнита).
   * 5 рубрик: $J_{\text{voice}}$, $J_{\text{meta}}$, $J_{\text{prosody}}$, $J_{\text{chronotope}}$ + **$J_{\text{apparatus}}$** (аудит сносок `{{FN_...}}` и глоссария).
   * Детерминированная формула оценки (`CRITICAL -0.50`, `MAJOR -0.20`, `MINOR -0.05`), право переводчика отклонять вкусовые `MINOR` против гиперкомпенсации и обезличенный Раунд 2 с проверкой соседних стыков ($\pm 1$ абзац).
4. **Финальный аппарат — [`docs/apparatus_and_postscripts.md`](docs/apparatus_and_postscripts.md):**
   * Культурологический сканер и денежно-правовой комментарий по правилу **Verify or Abstain** (без выдуманных статей и фейковых цитат), условно-применимые 6 приложений и финальные послесловия.

---

## Использование CLI (`qmi_eval.py`)

```bash
python qmi_eval.py --file book_translated_data.json --lang en
python qmi_eval.py --orig original_de.txt --trans translation_ru.txt --lang de --title "Глава 1"
python qmi_eval.py --file sample_pairs.json --lang en --json
```

---

## Как подключить Канон к вашему ИИ-агенту

* **Google Antigravity / Gemini CLI:** скопируйте [`AGENTS.md`](AGENTS.md) и [`docs/`](docs/) в корень вашего проекта. Antigravity нативно читает `AGENTS.md` **без переименования в `GEMINI.md`** (дополнительные правила можно также класть в `.agents/rules/*.md`). Определение критика — [`agents/autonomous-literary-critic.md`](agents/autonomous-literary-critic.md) (регистрируется агентом через `define_subagent`).
* **Cursor IDE:** скопируйте [`AGENTS.md`](AGENTS.md) и `docs/` в корень и добавьте в `.cursorrules`:
  ```markdown
  При переводе художественной прозы строго следуй правилам ./AGENTS.md и подключаемым модулям в ./docs/.
  ```
* **Claude Code (Anthropic):** добавьте в `CLAUDE.md` ссылку на `AGENTS.md` и обязательный запуск `python qmi_eval.py`.
* **ChatGPT / веб-интерфейсы (лимит Custom Instructions):** для поля Custom Instructions (1 500 символов) используйте компактный пресет ниже (607 символов), а для большой книги загрузите `AGENTS.md` и `docs/` в файлы проекта:
  ```text
  Ты — мастер русской школы художественного перевода (Нора Галь, Чуковский, Лозинский). Работай строго с оригинала 1-к-1 (Tabula Rasa, без купюр и отсебятины) с опорой на глоссарий имён и лейтмотивов. Запрещены: канцелярит (является, имел место, данный, в отношении), расщепленные сказуемые, лишние пассивы, пословные кальки (порядок слов — Тема->Рема), RLHF-сглаживание боли/брани/физиологии, деревенский лубок и поздний блатной сленг. Сохраняй голос автора (включая сухую или сатирическую речь), деньги в оригинальной валюте, а пояснения и историко-правовой контекст выноси в сноски без спойлеров и выдумки.
  ```

---

## Структура репозитория и лицензия

```text
.
├── AGENTS.md                           # Компактное ядро Канона (~16 КБ, не обрезается в контексте)
├── README.md                           # Документация проекта и быстрый старт
├── architecture_diagram.svg            # Векторная схема конвейера
├── qmi_eval.py                         # Валидатор QMI v2.1 (Python 3.8+, Zero External Deps)
├── sample_pairs.json                   # Эталонный образец (Ральф Эллисон, Пролог, 5 абзацев)
├── requirements.txt                    # Нулевые внешние зависимости
├── docs/
│   ├── qmi_spec.md                     # Формулы QMI v2.1 и языковые профили (EN/DE/FR)
│   ├── critic_protocol.md              # Протокол критика (1 юнит = 1 критик, Auto-MQM, Р2 ±1)
│   ├── glossary_template.md            # Шаблон сквозного глоссария имён и лейтмотивов
│   └── apparatus_and_postscripts.md    # Сноски, Verify or Abstain, приложения и послесловие
├── agents/
│   └── autonomous-literary-critic.md   # Шаблон субагента-критика
├── tests/
│   └── test_qmi.py                     # Автотесты (6 тестов unittest)
└── LICENSE                             # Лицензия MIT
```

Распространяется под лицензией [MIT](LICENSE).
