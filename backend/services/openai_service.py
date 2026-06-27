import base64
import json
import re

import httpx
from openai import OpenAI

from backend.config import settings
from backend.models.schemas import ArenaResult, CompetitorAnalysis, DossierAnalysis, ImageAnalysis

# Единая строгая шкала для всех числовых оценок (visual_style_score, arena score).
# Лечит болезнь «8 всему подряд»: база — 5-6, высокие баллы — редкость.
SCORE_RUBRIC = (
    "ШКАЛА ОЦЕНКИ (используй ВЕСЬ диапазон 0-10, НЕ ставь 7-8 по умолчанию). Якоря:\n"
    "0-2 — любительский уровень, грубые ошибки композиции и типографики;\n"
    "3-4 — слабо, выглядит устаревшим или неаккуратным, заметные проблемы;\n"
    "5-6 — средний рабочий уровень без выраженной идентичности (ЭТО БАЗА ПО УМОЛЧАНИЮ);\n"
    "7 — хорошо, крепкий профессиональный уровень с мелкими недочётами;\n"
    "8 — сильно, заметно выше среднего по рынку;\n"
    "9 — отлично, уровень топовых студий, почти без замечаний;\n"
    "10 — эталон, ставится КРАЙНЕ редко.\n"
    "Баллы 8-10 — это РЕДКОСТЬ, только за реально выдающееся качество. "
    "Сомневаешься между двумя баллами — бери НИЖНИЙ. "
    "Будь критичным и придирчивым, как строгий арт-директор."
)

TEXT_SYSTEM_PROMPT = (
    "Ты маркетинговый аналитик студии видеопродакшена и 3D-дизайна. "
    "Разбери конкурента: сильные/слабые стороны, уникальные офферы, "
    "рекомендации по контенту и позиционированию. "
    "Учитывай специфику ниши: моушн, 3D, качество визуала, скорость, цена. "
    "Ответь ТОЛЬКО валидным JSON со следующими полями: "
    "strengths (массив строк), weaknesses (массив строк), "
    "unique_offers (массив строк), recommendations (массив строк), summary (строка). "
    "Без markdown и пояснений."
)

IMAGE_SYSTEM_PROMPT = (
    "Оцени визуал конкурента (баннер/сайт/обложка) глазами СТРОГОГО арт-директора студии: "
    "опиши композицию, дай маркетинговые инсайты, поставь visual_style_score 0-10 "
    "за дизайн/композицию/типографику, объясни оценку, дай рекомендации. "
    + SCORE_RUBRIC + " "
    "Ответь ТОЛЬКО валидным JSON со следующими полями: "
    "description (строка), marketing_insights (массив строк), "
    "visual_style_score (число 0-10), visual_style_analysis (строка), "
    "recommendations (массив строк). Без markdown и пояснений."
)

# Singleton-клиент: один OpenAI/httpx на процесс, чтобы пачка картинок
# не открывала прокси-соединение заново на каждый файл.
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        kwargs: dict = {"api_key": settings.openai_api_key}
        if settings.openai_api_base:
            kwargs["base_url"] = settings.openai_api_base
        if settings.proxy_url:
            kwargs["http_client"] = httpx.Client(proxy=settings.proxy_url)
        _client = OpenAI(**kwargs)
    return _client


def _strip_markdown_json(raw: str) -> str:
    text = raw.strip()
    match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text


def _parse_json_response(raw: str) -> dict:
    cleaned = _strip_markdown_json(raw)
    return json.loads(cleaned)


def _summarize_text_analysis(data: dict) -> str:
    summary = data.get("summary", "")
    if summary:
        return summary[:200]
    strengths = data.get("strengths", [])
    return (strengths[0] if strengths else "Анализ текста")[:200]


def _summarize_image_analysis(data: dict) -> str:
    score = data.get("visual_style_score", "?")
    desc = data.get("description", "")
    return f"Score {score}/10: {desc[:150]}"


DOSSIER_SYSTEM_PROMPT = (
    "Перед тобой ДОСЬЕ на ОДНОГО конкурента студии видеопродакшена и 3D-дизайна, "
    "собранное из нескольких источников: заметки/текст, контент сайта, файлы (прайс/бриф/"
    "презентация), разбор нескольких изображений и макетов. ВСЁ ЭТО — ОДНА КОМПАНИЯ. "
    "Сделай ЕДИНЫЙ сводный стратегический разбор компании как целого: свяжи все источники "
    "воедино, а не комментируй их по отдельности. Учитывай специфику ниши: моушн, 3D, "
    "качество визуала, скорость, цена, позиционирование. "
    "Поставь overall_score (0-10) — ОБЩАЯ оценка компании как игрока рынка по ВСЕМ источникам "
    "(не только дизайн сайта, а портфолио, услуги, опыт, позиционирование, команда). "
    + SCORE_RUBRIC + " "
    "Ответь ТОЛЬКО валидным JSON со следующими полями: "
    "overall_score (число 0-10), strengths (массив строк), weaknesses (массив строк), "
    "unique_offers (массив строк), recommendations (массив строк), summary (строка). "
    "Без markdown и пояснений."
)


def synthesize_dossier(name: str, sources: list[str]) -> dict:
    """Свести разные источники по одному конкуренту в единый разбор."""
    try:
        combined = f"Конкурент: {name}\n\n" + "\n\n---\n\n".join(sources)
        client = _get_client()
        response = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": DOSSIER_SYSTEM_PROMPT},
                {"role": "user", "content": combined},
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = _parse_json_response(raw)
        result = DossierAnalysis.model_validate(parsed)
        return {
            "success": True,
            "data": result.model_dump(),
            "summary": _summarize_text_analysis(result.model_dump()),
        }
    except json.JSONDecodeError as exc:
        return {"success": False, "error": f"Invalid JSON from model: {exc}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


ARENA_SYSTEM_PROMPT = (
    "Ты независимый и СТРОГИЙ арт-директор и маркетолог в сфере видеопродакшена, 3D и моушн-дизайна. "
    "Тебе дают данные о ДВУХ конкурентах (А и Б): тексты, контент сайтов и/или разбор визуала. "
    "Беспристрастно сравни их бок о бок. Оцени качество визуала, моушна/3D, подачи, офферов, цены. "
    + SCORE_RUBRIC + " "
    "ВАЖНО: оценки score у А и Б НЕ должны совпадать без веской причины — найди разницу и "
    "отрази её в баллах. winner у большинства критериев должен быть 'a' или 'b', а не 'tie'. "
    "Ответь ТОЛЬКО валидным JSON строго такого формата (без markdown): "
    '{"company_a": {"score": число 0-10, "pros": [строки], "cons": [строки]}, '
    '"company_b": {"score": число 0-10, "pros": [строки], "cons": [строки]}, '
    '"criteria": [{"name": "критерий", "a": "оценка А по критерию", "b": "оценка Б по критерию", '
    '"winner": "a" | "b" | "tie"}], '
    '"verdict": "краткий вывод: кто сильнее и почему"}. '
    "Критерии бери по делу: визуал, моушн/3D, оффер/позиционирование, цена, подача. "
    "winner — строго одно из: a, b, tie."
)


def analyze_arena(name_a: str, sources_a: list[str], name_b: str, sources_b: list[str]) -> dict:
    """Сравнить двух конкурентов бок о бок и выдать вердикт."""
    try:
        block_a = f"=== КОНКУРЕНТ А: {name_a} ===\n" + "\n".join(sources_a or ["(нет данных)"])
        block_b = f"=== КОНКУРЕНТ Б: {name_b} ===\n" + "\n".join(sources_b or ["(нет данных)"])
        client = _get_client()
        response = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": ARENA_SYSTEM_PROMPT},
                {"role": "user", "content": f"{block_a}\n\n{block_b}"},
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = _parse_json_response(raw)
        result = ArenaResult.model_validate(parsed)
        return {"success": True, "data": result.model_dump()}
    except json.JSONDecodeError as exc:
        return {"success": False, "error": f"Invalid JSON from model: {exc}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def analyze_text(text: str) -> dict:
    try:
        client = _get_client()
        response = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": TEXT_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = _parse_json_response(raw)
        result = CompetitorAnalysis.model_validate(parsed)
        return {
            "success": True,
            "data": result.model_dump(),
            "summary": _summarize_text_analysis(result.model_dump()),
        }
    except json.JSONDecodeError as exc:
        return {"success": False, "error": f"Invalid JSON from model: {exc}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def analyze_image(image_bytes: bytes, mime_type: str) -> dict:
    try:
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        data_url = f"data:{mime_type};base64,{b64}"

        client = _get_client()
        response = client.chat.completions.create(
            model=settings.openai_vision_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": IMAGE_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Проанализируй это изображение конкурента."},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = _parse_json_response(raw)
        result = ImageAnalysis.model_validate(parsed)
        return {
            "success": True,
            "data": result.model_dump(),
            "summary": _summarize_image_analysis(result.model_dump()),
        }
    except json.JSONDecodeError as exc:
        return {"success": False, "error": f"Invalid JSON from model: {exc}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
