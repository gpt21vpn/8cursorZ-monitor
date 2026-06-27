# API — Мониторинг конкурентов

Базовый URL: `http://localhost:8000`

Все ответы — JSON. При ошибках поле `success` равно `false`, в `error` — описание.

---

## GET /health

Проверка работоспособности сервера.

**Ответ 200:**

```json
{
  "status": "ok"
}
```

---

## POST /analyze_text

Анализ текста конкурента через OpenAI.

**Тело запроса** (`application/json`):

```json
{
  "text": "Студия MotionPro — промо-ролики и 3D-визуализация за 5 дней. От 150 000 ₽."
}
```

**Ответ 200:**

```json
{
  "success": true,
  "data": {
    "strengths": ["..."],
    "weaknesses": ["..."],
    "unique_offers": ["..."],
    "recommendations": ["..."],
    "summary": "..."
  }
}
```

**Пример curl:**

```bash
curl -X POST http://localhost:8000/analyze_text \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Студия MotionPro — промо-ролики и 3D за 5 дней\"}"
```

---

## POST /analyze_image

Анализ изображения конкурента (vision-модель).

**Тело запроса** (`multipart/form-data`):

| Поле | Тип | Описание |
|------|-----|----------|
| `file` | file | Изображение (JPEG, PNG, WebP и др.) |

**Ответ 200:**

```json
{
  "success": true,
  "data": {
    "description": "...",
    "marketing_insights": ["..."],
    "visual_style_score": 7.5,
    "visual_style_analysis": "...",
    "recommendations": ["..."]
  }
}
```

**Пример curl:**

```bash
curl -X POST http://localhost:8000/analyze_image \
  -F "file=@banner.png"
```

---

## POST /parse_demo

Парсинг URL (title + h1 + первый абзац) и последующий текстовый анализ.

**Тело запроса** (`application/json`):

```json
{
  "url": "https://example.com"
}
```

**Ответ 200:**

```json
{
  "success": true,
  "parsed": {
    "title": "Example Domain",
    "h1": "Example Domain",
    "first_paragraph": "...",
    "text": "Example Domain\n\nExample Domain\n\n..."
  },
  "data": {
    "strengths": ["..."],
    "weaknesses": ["..."],
    "unique_offers": ["..."],
    "recommendations": ["..."],
    "summary": "..."
  }
}
```

**Пример curl:**

```bash
curl -X POST http://localhost:8000/parse_demo \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://example.com\"}"
```

---

## GET /history

Получить историю последних запросов (до `MAX_HISTORY` записей).

**Ответ 200:**

```json
{
  "success": true,
  "history": [
    {
      "id": "uuid",
      "timestamp": "2026-06-27T12:00:00+00:00",
      "type": "text",
      "request_summary": "...",
      "response_summary": "..."
    }
  ]
}
```

---

## DELETE /history

Очистить историю.

**Ответ 200:**

```json
{
  "success": true,
  "message": "History cleared"
}
```

---

## Коды ошибок

| Код | Ситуация |
|-----|----------|
| 400 | Пустой файл, не удалось распарсить URL |
| 500 | Ошибка OpenAI, httpx или парсинга JSON |

Формат ошибки:

```json
{
  "success": false,
  "error": "Описание ошибки"
}
```

---

## Схемы данных

### CompetitorAnalysis

| Поле | Тип |
|------|-----|
| `strengths` | `string[]` |
| `weaknesses` | `string[]` |
| `unique_offers` | `string[]` |
| `recommendations` | `string[]` |
| `summary` | `string` |

### ImageAnalysis

| Поле | Тип |
|------|-----|
| `description` | `string` |
| `marketing_insights` | `string[]` |
| `visual_style_score` | `float` (0–10) |
| `visual_style_analysis` | `string` |
| `recommendations` | `string[]` |

---

## Переменные окружения

| Переменная | Обязательная | По умолчанию |
|------------|--------------|--------------|
| `OPENAI_API_KEY` | да | — |
| `OPENAI_API_BASE` | нет | — |
| `PROXY_URL` | нет | — |
| `OPENAI_MODEL` | нет | `gpt-4o-mini` |
| `OPENAI_VISION_MODEL` | нет | `gpt-4o-mini` |
| `HISTORY_FILE` | нет | `history.json` |
| `MAX_HISTORY` | нет | `10` |

Лишние переменные в `.env` игнорируются (`extra="ignore"`).
