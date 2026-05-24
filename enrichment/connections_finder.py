import asyncio
import logging
import random
import time
from typing import Dict, List

from fake_useragent import UserAgent
from playwright.async_api import async_playwright, Page
from playwright_stealth import Stealth

from config import config
from scrapers.linkedin_scraper import check_captcha

logger = logging.getLogger(__name__)
ua = UserAgent()

LINKEDIN_BASE = "https://www.linkedin.com"

_last_run: float = 0.0

_SKIP = {"about", "posts", "jobs", "people", "insights"}


async def _random_delay():
    await asyncio.sleep(random.uniform(config.linkedin_min_delay, config.linkedin_max_delay))


class ConnectionsFinder:
    def __init__(self, bot):
        self.bot = bot

    async def find_connections(self, company_linkedin_url: str) -> List[Dict]:
        global _last_run
        now = time.monotonic()
        wait = config.linkedin_min_delay - (now - _last_run)
        if wait > 0:
            await asyncio.sleep(wait)
        _last_run = time.monotonic()

        connections: List[Dict] = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=ua.random)
            page = await context.new_page()
            await Stealth().apply_stealth_async(page)
            try:
                await page.goto(f"{LINKEDIN_BASE}/login", wait_until="networkidle")
                await _random_delay()
                await page.fill("#username", config.linkedin_email)
                await _random_delay()
                await page.fill("#password", config.linkedin_password)
                await page.click('[type="submit"]')
                await _random_delay()

                if await check_captcha(page):
                    await self.bot.send_alert(
                        "LinkedIn CAPTCHA detected in connections_finder. Manual intervention required."
                    )
                    return []

                parts = company_linkedin_url.rstrip("/").split("/")
                company_slug = next(
                    (p for p in reversed(parts) if p and p not in _SKIP), ""
                )
                search_url = (
                    f"{LINKEDIN_BASE}/search/results/people/"
                    f"?facetCurrentCompany=%5B%22{company_slug}%22%5D"
                    f"&network=%5B%22F%22%2C%22S%22%5D"
                )
                await page.goto(search_url, wait_until="domcontentloaded")
                await _random_delay()

                name_els = await page.query_selector_all(".entity-result__title-text a")
                badge_els = await page.query_selector_all(".entity-result__badge-text")

                for i, name_el in enumerate(name_els[:20]):
                    name = (await name_el.inner_text()).strip()
                    href = await name_el.get_attribute("href")
                    degree = 1
                    if i < len(badge_els):
                        badge_text = await badge_els[i].inner_text()
                        if "2nd" in badge_text:
                            degree = 2
                    connections.append({
                        "connection_name": name,
                        "degree": degree,
                        "profile_url": href or "",
                    })
            except Exception as e:
                logger.error(f"find_connections error: {e}")
            finally:
                await browser.close()
        return connections
