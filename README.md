# Мониторинг конкурентов

Мультимодальное веб-приложение для студии видеопродакшена, 3D-визуализации и моушн-дизайна. Анализирует текст, изображения и сайты конкурентов с помощью OpenAI и выдаёт структурированные маркетинговые инсайты.

## Возможности

- **Анализ текста** — разбор офферов, позиционирования и контента конкурента
- **Анализ изображений** — оценка визуала (баннеры, скриншоты сайтов) с баллом 0–10
- **Парсинг URL** — автоматическое извлечение title, h1 и первого абзаца с сайта
- **История** — сохранение последних 10 запросов в `history.json`

## Требования

- Python 3.12+ (рекомендуется 3.14)
- OpenAI API key

## Установка

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS

pip install -r requirements.txt
```

Скопируйте `env.example.txt` в `.env` и заполните переменные:

```bash
copy env.example.txt .env
```

Обязательная переменная: `OPENAI_API_KEY`. Опционально: `OPENAI_API_BASE`, `PROXY_URL`.

## Запуск

```bash
python run.py
```

Приложение будет доступно по адресу: [http://localhost:8000](http://localhost:8000)

API-документация (Swagger): [http://localhost:8000/docs](http://localhost:8000/docs)

## Структура проекта

```
backend/
  main.py              — FastAPI-приложение и эндпоинты
  config.py            — настройки из .env (pydantic-settings)
  models/schemas.py    — Pydantic-схемы
  services/
    openai_service.py  — интеграция с OpenAI
    parser_service.py  — парсинг URL (httpx + BeautifulSoup)
    history_service.py — история запросов
frontend/
  index.html, styles.css, app.js — одностраничный интерфейс
run.py                 — точка входа (uvicorn)
```

## Лицензия

Учебный проект.
