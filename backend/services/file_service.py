"""Извлечение текста из приложенных файлов (PDF / DOCX) для досье."""
import io

MAX_CHARS = 8000  # ограничиваем объём текста с одного файла, чтобы не раздувать запрос


def _extract_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "[PDF: не установлен pypdf — выполни pip install pypdf]"
    try:
        reader = PdfReader(io.BytesIO(content))
        parts = []
        for page in reader.pages:
            txt = page.extract_text() or ""
            if txt.strip():
                parts.append(txt.strip())
        return "\n".join(parts)
    except Exception as exc:
        return f"[PDF: не удалось прочитать — {exc}]"


def _extract_docx(content: bytes) -> str:
    try:
        import docx
    except ImportError:
        return "[DOCX: не установлен python-docx — выполни pip install python-docx]"
    try:
        document = docx.Document(io.BytesIO(content))
        parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        # текст из таблиц тоже забираем
        for table in document.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
    except Exception as exc:
        return f"[DOCX: не удалось прочитать — {exc}]"


def extract_text(filename: str, content: bytes) -> str:
    """Вернуть текст из файла по расширению. Поддержка: pdf, docx, txt/md."""
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        text = _extract_pdf(content)
    elif name.endswith(".docx"):
        text = _extract_docx(content)
    elif name.endswith((".txt", ".md")):
        try:
            text = content.decode("utf-8", errors="ignore")
        except Exception as exc:
            text = f"[TXT: ошибка чтения — {exc}]"
    else:
        return f"[{filename}: формат не поддержан — нужен PDF, DOCX, TXT или MD]"

    text = text.strip()
    if not text:
        return f"[{filename}: текст не извлечён (возможно, скан или картинки)]"
    return text[:MAX_CHARS]
