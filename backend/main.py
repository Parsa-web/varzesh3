import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("varzesh3")

app = FastAPI(title="Varzesh3 News API", version="1.1.0", docs_url="/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cache: dict = {}
CACHE_TTL = 90

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
})

BASE = "https://www.varzesh3.com"
MAX_ARTICLES = 15
MAX_WORKERS = 5
REQUEST_TIMEOUT = 15


def _normalise_url(url: str) -> str | None:
    if not url:
        return None
    url = url.strip()
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("/"):
        return BASE + url
    if not url.startswith("http"):
        return None
    return url


def _fetch_soup(url: str, timeout: int = REQUEST_TIMEOUT) -> BeautifulSoup | None:
    try:
        r = SESSION.get(url, timeout=timeout)
        r.raise_for_status()
        return BeautifulSoup(r.text, "html.parser")
    except requests.RequestException as e:
        log.warning("fetch failed %s — %s", url, e)
        return None


def _extract_og_image(soup: BeautifulSoup) -> str | None:
    tag = soup.find("meta", property="og:image") or soup.find(
        "meta", attrs={"name": "og:image"}
    )
    if tag and tag.get("content"):
        return _normalise_url(tag["content"])
    return None


def _extract_first_image(soup: BeautifulSoup) -> str | None:
    for container_sel in ("article", "main", ".news-body", ".content", ".body", "#content"):
        container = soup.select_one(container_sel)
        if not container:
            container = soup
        for img in container.find_all("img"):
            src = img.get("src") or img.get("data-src") or ""
            if not src:
                continue
            path = src.lower()
            if any(x in path for x in ("logo", "icon", "avatar", "banner", "thumb", "favicon", "comment")):
                continue
            w = img.get("width")
            if w and w.isdigit() and int(w) < 120:
                continue
            normalised = _normalise_url(src)
            if normalised:
                return normalised
    return None


def _extract_article(url: str) -> dict:
    soup = _fetch_soup(url)
    if soup is None:
        return {"title": None, "url": url, "image": None}

    title = None
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        title = og_title["content"].strip()
    if not title:
        t = soup.find("title")
        if t:
            title = t.get_text(strip=True)

    image = _extract_og_image(soup) or _extract_first_image(soup)
    return {"title": title, "url": url, "image": image}


@app.get("/")
def root():
    return {
        "app": "Varzesh3 News API",
        "version": "1.1.0",
        "endpoints": {
            "/news": "Latest 15 news articles with title, image, URL",
            "/health": "Health check",
            "/docs": "API documentation (Swagger UI)",
        },
    }


@app.get("/news")
def get_news():
    now = time.time()
    cached = cache.get("news")
    if cached and (now - cached["ts"]) < CACHE_TTL:
        log.info("cache HIT — returning %d articles", len(cached["data"]))
        return JSONResponse(content=cached["data"])

    log.info("cache MISS — scraping %s", BASE)
    soup = _fetch_soup(f"{BASE}/")
    if soup is None:
        log.error("failed to fetch homepage")
        return JSONResponse(
            content={"error": "Failed to fetch homepage"}, status_code=502
        )

    news_urls: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/news/" not in href:
            continue
        full = _normalise_url(href)
        if full is None or full in seen:
            continue
        seen.add(full)
        news_urls.append(full)

    if not news_urls:
        log.error("no news links found on homepage")
        return JSONResponse(
            content={"error": "No news links found — site structure may have changed"},
            status_code=502,
        )

    news_urls = news_urls[:MAX_ARTICLES]
    log.info("found %d article links, scraping in parallel", len(news_urls))

    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        fut = {pool.submit(_extract_article, url): url for url in news_urls}
        for f in as_completed(fut):
            try:
                data = f.result()
                if data.get("title"):
                    results.append(data)
            except Exception as e:
                log.warning("article extraction failed: %s", e)
                continue

    url_order = {u: i for i, u in enumerate(news_urls)}
    results.sort(key=lambda r: url_order.get(r["url"], 999))

    cache["news"] = {"ts": time.time(), "data": results}
    log.info("returning %d articles", len(results))
    return JSONResponse(content=results)


@app.get("/health")
def health():
    cache_age = None
    cached = cache.get("news")
    if cached:
        cache_age = int(time.time() - cached["ts"])
    return {
        "status": "ok",
        "cached_articles": len(cached["data"]) if cached else 0,
        "cache_age_seconds": cache_age,
    }
