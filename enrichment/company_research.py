import asyncio
import logging
import random
from typing import Dict, Optional
from urllib.parse import quote_plus

from fake_useragent import UserAgent
from playwright.async_api import async_playwright, Page
from playwright_stealth import Stealth

logger = logging.getLogger(__name__)
ua = UserAgent()

LINKEDIN_BASE = "https://www.linkedin.com"


async def random_delay(min_s: float = 1.0, max_s: float = 3.0):
    await asyncio.sleep(random.uniform(min_s, max_s))


async def find_company_linkedin(company_name: str, page: Page) -> Optional[str]:
    query = company_name.replace(" ", "%20")
    url = f"{LINKEDIN_BASE}/search/results/companies/?keywords={query}"
    try:
        await page.goto(url, wait_until="domcontentloaded")
        await random_delay()
        el = await page.query_selector(
            ".entity-result__title-text a, .search-result__title a"
        )
        if el:
            return await el.get_attribute("href")
    except Exception as e:
        logger.error(f"find_company_linkedin error for {company_name}: {e}")
    return None


async def find_company_website(company_name: str, page: Page) -> Optional[str]:
    query = f"{company_name} official site"
    encoded = quote_plus(query)
    url = f"https://html.duckduckgo.com/html/?q={encoded}"
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=15_000)
        await random_delay(1.0, 2.0)
        links = await page.query_selector_all(".result__url")
        for el in links:
            href = await el.get_attribute("href")
            if href and href.startswith("http") and "duckduckgo.com" not in href:
                return href
    except Exception as e:
        logger.error(f"find_company_website error for {company_name}: {e}")
    return None


class CompanyResearcher:
    async def research(self, company_name: str) -> Dict:
        result: Dict = {"name": company_name, "linkedin_url": None, "website": None}
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=ua.random)
            page = await context.new_page()
            await Stealth().apply_stealth_async(page)
            try:
                result["linkedin_url"] = await find_company_linkedin(company_name, page)
                await random_delay(1, 3)
                result["website"] = await find_company_website(company_name, page)
            finally:
                await browser.close()
        return result
