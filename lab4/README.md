# Курсы валют — лабораторная работа № 4, вариант 2

Telegram-бот на aiogram показывает актуальные и исторические курсы Банка России, переводит суммы между валютами по официальному курсу, сохраняет валюту по умолчанию и отправляет CSV-архив за выбранный период.

## Что внутри

- `src/currency_bot/` — код бота, клиент XML API Банка России и SQLite-хранилище настроек;
- `scripts/download_archive.py` — загрузка годового архива USD, EUR и CNY;
- `data/archive/` — сохранённый пример архива курсов;
- `.env.example` — шаблон переменных окружения;
- `GITHUB_PUSH_PLAN.md` — последовательность коммитов и отправки проекта в GitHub;
- `ОТЧЕТ.md` — описание лабораторной и подготовка к защите.

## Требования

- Python 3.10 или новее;
- токен Telegram-бота от [@BotFather](https://t.me/BotFather);
- подключение к интернету для Telegram API и сервиса Банка России.

## Установка и запуск в Windows PowerShell

Откройте PowerShell в папке проекта `lab4_r` и выполните:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Откройте `.env`, вставьте токен от BotFather вместо `put_your_bot_token_here`, сохраните файл и запустите:

```powershell
$env:PYTHONPATH = "src"
python -m currency_bot.main
```

Для остановки нажмите `Ctrl+C`. Файл базы `data/currency_bot.sqlite3` создаётся при первом запуске. `.env` не добавляется в Git.

## Команды

| Команда | Пример | Результат |
|---|---|---|
| `/start` | `/start` | Приветствие и сохранённая валюта |
| `/rates` | `/rates USD EUR CNY` | Актуальные курсы выбранных валют |
| `/rate` | `/rate USD 10.12.2026` | Курс одной валюты на дату |
| `/convert` | `/convert 100 USD EUR` | Перевод по официальным курсам |
| `/setdefault` | `/setdefault EUR` | Сохранение валюты пользователя |
| `/archive` | `/archive USD 01.01.2026 11.12.2026` | CSV с историческими курсами в чате |
| `/help` | `/help` | Справка по командам |

Даты вводятся в формате `дд.мм.гггг`. Для конвертации российский рубль указывается как `RUB`. Курсы Банка России справочные; комиссии и курсы коммерческих банков бот не учитывает.

## Скачать архив курсов

В корне проекта выполните:

```powershell
$env:PYTHONPATH = "src"
python scripts/download_archive.py
```

По умолчанию скрипт сохраняет курсы USD, EUR и CNY с начала текущего года до сегодняшней даты в `data/archive/`. Можно передать период в формате ISO:

```powershell
python scripts/download_archive.py --from 2026-01-01 --to 2026-12-11
```

Источник данных — официальный XML-сервис Банка России. Архив содержит даты установления курсов; в выходные и праздничные дни отдельных записей нет.

## Структура

```text
lab4_r/
├── data/archive/                 # CSV-архив
├── scripts/download_archive.py   # загрузчик архива
├── src/currency_bot/
│   ├── cbr.py                     # запросы и разбор XML
│   ├── config.py                  # конфигурация
│   ├── handlers.py                # команды Telegram
│   ├── main.py                    # запуск polling
│   └── storage.py                 # пользовательские настройки SQLite
├── .env.example
├── requirements.txt
├── ОТЧЕТ.md
└── GITHUB_PUSH_PLAN.md
```

