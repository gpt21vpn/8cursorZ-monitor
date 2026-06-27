import httpx
from bs4 import BeautifulSoup

from backend.config import settings


def _http_client() -> httpx.Client:
    if settings.proxy_url:
        return httpx.Client(proxy=settings.proxy_url, follow_redirects=True, timeout=30.0)
    return httpx.Client(follow_redirects=True, timeout=30.0)


def parse_demo_url(url: str) -> dict:
    """Fetch URL and extract title, h1, and first paragraph."""
    try:
        with _http_client() as client:
            response = client.get(url)
            response.raise_for_status()
            html = response.text
    except httpx.HTTPError as exc:
        return {"success": False, "error": f"HTTP error: {exc}", "text": None}
    except Exception as exc:
        return {"success": False, "error": str(exc), "text": None}

    try:
        soup = BeautifulSoup(html, "lxml")

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        h1_tag = soup.find("h1")
        h1 = h1_tag.get_text(strip=True) if h1_tag else ""

        first_p = ""
        for p in soup.find_all("p"):
            text = p.get_text(strip=True)
            if text:
                first_p = text
                break

        parts = [part for part in (title, h1, first_p) if part]
        combined = "\n\n".join(parts)

        if not combined:
            return {
                "success": False,
                "error": "No content found on page",
                "text": None,
                "title": title,
                "h1": h1,
                "first_paragraph": first_p,
            }

        return {
            "success": True,
            "text": combined,
            "title": title,
            "h1": h1,
            "first_paragraph": first_p,
        }
    except Exception as exc:
        return {"success": False, "error": str(exc), "text": None}
