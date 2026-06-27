from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.models.schemas import ParseDemoRequest, TextAnalysisRequest
from backend.services import file_service, history_service, openai_service, parser_service

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="Competitor Monitor", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/analyze_text")
async def analyze_text(body: TextAnalysisRequest):
    result = openai_service.analyze_text(body.text)
    if result.get("success"):
        history_service.add_entry("text", body.text[:200], result.get("summary", ""))
        return {"success": True, "data": result["data"]}
    return JSONResponse(status_code=500, content={"success": False, "error": result.get("error", "Unknown error")})


@app.post("/analyze_image")
async def analyze_image(files: list[UploadFile] = File(...)):
    try:
        results = []
        for upload in files:
            filename = upload.filename or "image"
            content = await upload.read()
            if not content:
                results.append({"filename": filename, "success": False, "error": "Empty file"})
                continue
            mime = upload.content_type or "image/jpeg"
            r = openai_service.analyze_image(content, mime)
            results.append({
                "filename": filename,
                "success": r.get("success", False),
                "data": r.get("data"),
                "summary": r.get("summary"),
                "error": r.get("error"),
            })
        ok = [r for r in results if r.get("success")]
        if ok:
            names = ", ".join(r["filename"] for r in results)
            history_service.add_entry("image", names[:200], f"{len(ok)}/{len(results)} изображений — " + (ok[0].get("summary") or ""))
        return {"success": True, "results": results}
    except Exception as exc:
        return JSONResponse(status_code=500, content={"success": False, "error": str(exc)})


@app.post("/parse_demo")
async def parse_demo(body: ParseDemoRequest):
    parse_result = parser_service.parse_demo_url(body.url)
    if not parse_result.get("success"):
        return JSONResponse(status_code=400, content={"success": False, "error": parse_result.get("error", "Parse failed"), "parsed": {"title": parse_result.get("title"), "h1": parse_result.get("h1"), "first_paragraph": parse_result.get("first_paragraph")}})
    text = parse_result["text"]
    analysis = openai_service.analyze_text(text)
    if analysis.get("success"):
        history_service.add_entry("url", body.url[:200], analysis.get("summary", ""))
        return {"success": True, "parsed": {"title": parse_result.get("title"), "h1": parse_result.get("h1"), "first_paragraph": parse_result.get("first_paragraph"), "text": text}, "data": analysis["data"]}
    return JSONResponse(status_code=500, content={"success": False, "error": analysis.get("error", "Analysis failed")})


@app.post("/analyze_dossier")
async def analyze_dossier(
    name: str = Form(...),
    text: str = Form(""),
    url: str = Form(""),
    files: list[UploadFile] | None = File(None),
    docs: list[UploadFile] | None = File(None),
):
    try:
        sources: list[str] = []
        image_results = []
        doc_results = []
        parsed = None

        # 1. Текстовые заметки
        if text.strip():
            sources.append(f"Заметки о конкуренте:\n{text.strip()}")

        # 2. Контент сайта
        if url.strip():
            pr = parser_service.parse_demo_url(url.strip())
            if pr.get("success"):
                parsed = {
                    "title": pr.get("title"),
                    "h1": pr.get("h1"),
                    "first_paragraph": pr.get("first_paragraph"),
                }
                sources.append(f"Контент сайта {url.strip()}:\n{pr['text']}")
            else:
                sources.append(f"Сайт {url.strip()}: не удалось распарсить ({pr.get('error')})")

        # 3. Файлы (PDF/DOCX/TXT) — извлекаем текст
        for doc in (docs or []):
            filename = doc.filename or "file"
            content = await doc.read()
            if not content:
                continue
            extracted = file_service.extract_text(filename, content)
            doc_results.append({"filename": filename, "chars": len(extracted)})
            sources.append(f"Документ «{filename}»:\n{extracted}")

        # 4. Изображения — каждое разбираем отдельно, потом отдаём в синтез
        for upload in (files or []):
            filename = upload.filename or "image"
            content = await upload.read()
            if not content:
                continue
            mime = upload.content_type or "image/jpeg"
            r = openai_service.analyze_image(content, mime)
            image_results.append({
                "filename": filename,
                "success": r.get("success", False),
                "data": r.get("data"),
                "error": r.get("error"),
            })
            if r.get("success"):
                d = r["data"]
                insights = "; ".join(d.get("marketing_insights", []))
                sources.append(
                    f"Изображение «{filename}» — стиль {d.get('visual_style_score')}/10. "
                    f"{d.get('description', '')} Анализ стиля: {d.get('visual_style_analysis', '')} "
                    f"Инсайты: {insights}"
                )

        if not sources:
            return JSONResponse(
                status_code=400,
                content={"success": False, "error": "Добавь хотя бы один источник: текст, URL, файл или фото"},
            )

        synth = openai_service.synthesize_dossier(name, sources)
        if not synth.get("success"):
            return JSONResponse(
                status_code=500,
                content={"success": False, "error": synth.get("error", "Synthesis failed")},
            )

        scores = [
            ir["data"]["visual_style_score"]
            for ir in image_results
            if ir.get("success") and ir.get("data")
        ]
        overall_visual_score = round(sum(scores) / len(scores), 1) if scores else None

        history_service.add_entry(
            "dossier",
            f"{name} ({len(image_results)} фото, {len(doc_results)} файлов, url={'да' if url.strip() else 'нет'})"[:200],
            synth.get("summary", ""),
        )

        return {
            "success": True,
            "name": name,
            "dossier": synth["data"],
            "overall_visual_score": overall_visual_score,
            "parsed": parsed,
            "images": image_results,
            "docs": doc_results,
        }
    except Exception as exc:
        return JSONResponse(status_code=500, content={"success": False, "error": str(exc)})


async def _build_arena_side(
    text: str, url: str, images: list[UploadFile] | None
) -> tuple[list[str], list[dict]]:
    sources: list[str] = []
    img_results: list[dict] = []
    if text.strip():
        sources.append(f"Текст/оффер: {text.strip()}")
    if url.strip():
        pr = parser_service.parse_demo_url(url.strip())
        if pr.get("success"):
            sources.append(f"Сайт {url.strip()}: {pr['text']}")
        else:
            sources.append(f"Сайт {url.strip()}: не распарсился")
    for image in (images or [])[:5]:
        content = await image.read()
        if not content:
            continue
        mime = image.content_type or "image/jpeg"
        r = openai_service.analyze_image(content, mime)
        if r.get("success"):
            d = r["data"]
            img_results.append({"filename": image.filename or "image", "data": d})
            sources.append(
                f"Фото «{image.filename or 'image'}» (визуал {d.get('visual_style_score')}/10): "
                f"{d.get('description', '')} {d.get('visual_style_analysis', '')}"
            )
    return sources, img_results


@app.post("/analyze_arena")
async def analyze_arena(
    name_a: str = Form("Конкурент А"),
    text_a: str = Form(""),
    url_a: str = Form(""),
    images_a: list[UploadFile] | None = File(None),
    name_b: str = Form("Конкурент Б"),
    text_b: str = Form(""),
    url_b: str = Form(""),
    images_b: list[UploadFile] | None = File(None),
):
    try:
        sources_a, imgs_a = await _build_arena_side(text_a, url_a, images_a)
        sources_b, imgs_b = await _build_arena_side(text_b, url_b, images_b)

        if not sources_a or not sources_b:
            return JSONResponse(
                status_code=400,
                content={"success": False, "error": "Заполни данные для ОБОИХ конкурентов (текст, URL или фото)"},
            )

        arena = openai_service.analyze_arena(name_a, sources_a, name_b, sources_b)
        if not arena.get("success"):
            return JSONResponse(
                status_code=500,
                content={"success": False, "error": arena.get("error", "Arena failed")},
            )

        history_service.add_entry(
            "arena",
            f"{name_a} vs {name_b}"[:200],
            arena["data"].get("verdict", "")[:200],
        )
        return {
            "success": True,
            "name_a": name_a,
            "name_b": name_b,
            "data": arena["data"],
            "images_a": imgs_a,
            "images_b": imgs_b,
        }
    except Exception as exc:
        return JSONResponse(status_code=500, content={"success": False, "error": str(exc)})


@app.get("/history")
async def get_history():
    return {"success": True, "history": history_service.get_history()}


@app.delete("/history")
async def delete_history():
    history_service.clear_history()
    return {"success": True, "message": "History cleared"}


if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")