"""Парсинг страниц конкурентов.

Основной путь — Selenium (реальный Chrome, видит JS-контент, тащит весь текст).
Если Selenium/Chrome недоступен — автоматический откат на httpx + BeautifulSoup.
Важно: Selenium ходит в сеть НАПРЯМУЮ (NL-прокси только для OpenAI), поэтому
локальные адреса вроде http://127.0.0.1:8000 тоже доступны для самотеста.
"""
import time

import httpx
from bs4 import BeautifulSoup

from backend.config import settings

CHROME_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
MAX_TEXT = 6000  # ограничение объёма текста со страницы


def _parse_with_selenium(url: str) -> tuple[str, str, str]:
    """Открыть страницу в headless Chrome и вернуть (title, h1, весь текст)."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from webdriver_manager.chrome import ChromeDriverManager

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"--user-agent={CHROME_USER_AGENT}")
    # антибот: скрываем признаки автоматизации
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = None
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.set_page_load_timeout(30)
        # прячем navigator.webdriver до загрузки страницы
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"},
        )
        driver.get(url)
        time.sleep(2.5)  # даём JS прогрузиться

        title = driver.title or ""
        h1 = ""
        h1s = driver.find_elements(By.TAG_NAME, "h1")
        if h1s:
            h1 = (h1s[0].text or "").strip()
        body = ""
        bodies = driver.find_elements(By.TAG_NAME, "body")
        if bodies:
            body = (bodies[0].text or "").strip()
        return title, h1, body
    finally:
        if driver:
            driver.quit()


def _parse_with_httpx(url: str) -> tuple[str, str, str]:
    """Запасной парсер: httpx + BeautifulSoup (без JS)."""
    client_kwargs = {"follow_redirects": True, "timeout": 30.0}
    if settings.proxy_url:
        # для внешних сайтов через прокси, для localhost — напрямую
        if "127.0.0.1" not in url and "localhost" not in url:
            client_kwargs["proxy"] = settings.proxy_url
    with httpx.Client(**client_kwargs) as client:
        response = client.get(url, headers={"User-Agent": CHROME_USER_AGENT})
        response.raise_for_status()
        html = response.text

    soup = BeautifulSoup(html, "lxml")
    title = soup.find("title").get_text(strip=True) if soup.find("title") else ""
    h1 = soup.find("h1").get_text(strip=True) if soup.find("h1") else ""
    # весь видимый текст
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    body = soup.get_text("\n", strip=True)
    return title, h1, body


def parse_demo_url(url: str) -> dict:
    """Достать со страницы title, h1 и весь текст. Selenium → откат на httpx."""
    method = "selenium"
    try:
        title, h1, body = _parse_with_selenium(url)
    except Exception as sel_exc:
        try:
            title, h1, body = _parse_with_httpx(url)
            method = "httpx-fallback"
        except Exception as exc:
            return {
                "success": False,
                "error": f"Selenium и httpx не сработали: {sel_exc} | {exc}",
                "text": None,
                "title": "",
                "h1": "",
                "first_paragraph": "",
            }

    title = (title or "").strip()
    h1 = (h1 or "").strip()
    body = (body or "").strip()

    if not (title or h1 or body):
        return {
            "success": False,
            "error": "На странице не найдено контента",
            "text": None,
            "title": title,
            "h1": h1,
            "first_paragraph": "",
        }

    # первый осмысленный абзац — для отображения в карточке
    first_p = ""
    for line in body.split("\n"):
        line = line.strip()
        if len(line) >= 40:
            first_p = line
            break
    if not first_p and body:
        first_p = body[:200]

    combined_parts = []
    if title:
        combined_parts.append(f"TITLE: {title}")
    if h1:
        combined_parts.append(f"H1: {h1}")
    if body:
        combined_parts.append(body[:MAX_TEXT])
    text = "\n\n".join(combined_parts)

    return {
        "success": True,
        "text": text,
        "title": title,
        "h1": h1,
        "first_paragraph": first_p,
        "method": method,
    }
