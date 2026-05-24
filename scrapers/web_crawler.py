import asyncio
import logging
import random
from pathlib import Path
from typing import List, Dict
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from playwright.async_api import async_playwright, Page
from playwright_stealth import Stealth

logger = logging.getLogger(__name__)

URLS_FILE = Path("urls.txt")
ua = UserAgent()

_VIEWPORT_PRESETS = [
    {"width": 1280, "height": 800},
    {"width": 1366, "height": 768},
    {"width": 1440, "height": 900},
    {"width": 1920, "height": 1080},
    {"width": 1536, "height": 864},
]

_CARD_SELECTORS = [
    "article", ".company", ".startup", ".portfolio-item",
    "[data-company]", ".card", ".item",
]


async def stealth_async(page: Page):
    """Apply stealth evasions to a Playwright page (async)."""
    await Stealth().apply_stealth_async(page)


async def _random_delay(min_s: float = 1.0, max_s: float = 4.0):
    await asyncio.sleep(random.uniform(min_s, max_s))


async def _simulate_scroll(page: Page):
    for _ in range(random.randint(2, 5)):
        await page.evaluate(f"window.scrollBy(0, {random.randint(200, 600)})")
        await asyncio.sleep(random.uniform(0.3, 1.0))


def load_urls() -> List[str]:
    if not URLS_FILE.exists():
        return []
    lines = URLS_FILE.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def extract_companies_from_html(html: str, base_url: str) -> List[Dict]:
    soup = BeautifulSoup(html, "lxml")
    elements = []
    for selector in _CARD_SELECTORS:
        found = soup.select(selector)
        if found:
            elements = found
            break
    if not elements:
        elements = soup.find_all(["h2", "h3"], limit=30)

    companies = []
    for el in elements[:50]:
        name = el.get_text(strip=True)[:200]
        if len(name) < 3:
            continue
        link = el.find("a")
        raw_href = link.get("href", "") if link else ""
        website = urljoin(base_url, raw_href) if raw_href else ""
        desc_el = el.find(["p", "span"])
        description = desc_el.get_text(strip=True)[:500] if desc_el else ""
        companies.append({
            "name": name,
            "description": description,
            "website": website,
            "source": base_url,
        })
    return companies


class WebCrawler:
    async def _open_page(self, playwright) -> tuple:
        viewport = random.choice(_VIEWPORT_PRESETS)
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=ua.random, viewport=viewport
        )
        page = await context.new_page()
        await stealth_async(page)
        return browser, page

    async def crawl_url(self, url: str) -> List[Dict]:
        async with async_playwright() as p:
            browser, page = await self._open_page(p)
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
                await _random_delay(1, 3)
                await _simulate_scroll(page)
                html = await page.content()
                companies = extract_companies_from_html(html, url)
                logger.info(f"Crawled {url}: {len(companies)} companies found")
                return companies
            except Exception as e:
                logger.error(f"crawl_url error for {url}: {e}")
                return []
            finally:
                await browser.close()

    async def crawl_all(self) -> List[Dict]:
        urls = load_urls()
        all_companies: List[Dict] = []
        for url in urls:
            companies = await self.crawl_url(url)
            all_companies.extend(companies)
            await _random_delay(3, 8)
        return all_companies
