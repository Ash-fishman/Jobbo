import asyncio
import logging
import random
from typing import Dict, List, Optional

from fake_useragent import UserAgent
from playwright.async_api import async_playwright, Page
from playwright_stealth import Stealth

from config import config

logger = logging.getLogger(__name__)
ua = UserAgent()

LINKEDIN_BASE = "https://www.linkedin.com"

_VIEWPORT_PRESETS = [
    {"width": 1280, "height": 800},
    {"width": 1366, "height": 768},
    {"width": 1440, "height": 900},
    {"width": 1920, "height": 1080},
]

_CAPTCHA_SIGNALS = [
    "checkpoint", "captcha", "verify", "security check",
    "unusual activity", "please verify", "challenge",
]

_FEED_JOB_KEYWORDS = [
    "hiring", "we're hiring", "job opening", "join our team",
    "looking for", "open position", "career opportunity",
]


async def _random_delay(
    min_s: Optional[float] = None, max_s: Optional[float] = None
):
    lo = min_s if min_s is not None else config.linkedin_min_delay
    hi = max_s if max_s is not None else config.linkedin_max_delay
    await asyncio.sleep(random.uniform(lo, hi))


async def _simulate_human_scroll(page: Page):
    for _ in range(random.randint(3, 7)):
        await page.evaluate(f"window.scrollBy(0, {random.randint(200, 600)})")
        await asyncio.sleep(random.uniform(0.5, 2.0))


async def check_captcha(page: Page) -> bool:
    url = page.url
    content = await page.content()
    text = (url + content).lower()
    return any(signal in text for signal in _CAPTCHA_SIGNALS)


def is_job_in_feed(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in _FEED_JOB_KEYWORDS)


class LinkedInScraper:
    def __init__(self, bot):
        self.bot = bot

    async def _setup_page(self, playwright) -> tuple:
        viewport = random.choice(_VIEWPORT_PRESETS)
        browser = await playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            user_agent=ua.random, viewport=viewport
        )
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        return browser, page

    async def login(self, page: Page) -> bool:
        try:
            await page.goto(f"{LINKEDIN_BASE}/login", wait_until="networkidle")
            await _random_delay(2, 4)
            await page.fill("#username", config.linkedin_email)
            await _random_delay(0.5, 1.5)
            await page.fill("#password", config.linkedin_password)
            await _random_delay(0.5, 1.5)
            await page.click('[type="submit"]')
            await _random_delay(3, 6)

            if await check_captcha(page):
                await self.bot.send_alert(
                    "LinkedIn CAPTCHA detected during login. Manual intervention required."
                )
                return False

            return "feed" in page.url or "mynetwork" in page.url
        except Exception as e:
            logger.error(f"LinkedIn login error: {e}")
            return False

    async def scrape_jobs(self, page: Page, limit: int = 20) -> List[Dict]:
        jobs: List[Dict] = []
        search_term = "%20".join(config.keywords[:3]) if config.keywords else "software+engineer"
        try:
            url = f"{LINKEDIN_BASE}/jobs/search/?keywords={search_term}"
            await page.goto(url, wait_until="domcontentloaded")
            await _random_delay(3, 6)
            await _simulate_human_scroll(page)

            if await check_captcha(page):
                await self.bot.send_alert("LinkedIn CAPTCHA detected on job search page.")
                return jobs

            cards = await page.query_selector_all(
                ".job-search-card, .jobs-search__results-list li"
            )
            for card in cards[:limit]:
                try:
                    title_el = await card.query_selector(
                        ".job-search-card__title, .job-card-list__title"
                    )
                    company_el = await card.query_selector(
                        ".job-search-card__company-name, .job-card-container__company-name"
                    )
                    link_el = await card.query_selector("a")
                    title = await title_el.inner_text() if title_el else ""
                    company = await company_el.inner_text() if company_el else ""
                    href = await link_el.get_attribute("href") if link_el else None
                    if title.strip() and company.strip():
                        jobs.append({
                            "title": title.strip(),
                            "company": company.strip(),
                            "source": "linkedin:jobs",
                            "url": href,
                            "raw_text": f"{title} at {company}",
                        })
                    await _random_delay(0.5, 1.5)
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"scrape_jobs error: {e}")
        return jobs

    async def scrape_feed(self, page: Page, limit: int = 50) -> List[Dict]:
        jobs: List[Dict] = []
        try:
            await page.goto(f"{LINKEDIN_BASE}/feed/", wait_until="domcontentloaded")
            await _random_delay(3, 6)

            if await check_captcha(page):
                await self.bot.send_alert("LinkedIn CAPTCHA detected on feed page.")
                return jobs

            for _ in range(3):
                await _simulate_human_scroll(page)
                await _random_delay(2, 4)

            posts = await page.query_selector_all(
                ".feed-shared-update-v2, .occludable-update"
            )
            for post in posts[:limit]:
                try:
                    text_el = await post.query_selector(
                        ".feed-shared-text, .update-components-text"
                    )
                    if not text_el:
                        continue
                    text = await text_el.inner_text()
                    if is_job_in_feed(text):
                        jobs.append({
                            "title": text.split("\n")[0][:200],
                            "company": "Unknown (from feed)",
                            "source": "linkedin:feed",
                            "url": None,
                            "raw_text": text[:1000],
                        })
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"scrape_feed error: {e}")
        return jobs

    async def run(self) -> List[Dict]:
        async with async_playwright() as p:
            browser, page = await self._setup_page(p)
            try:
                if not await self.login(page):
                    logger.error("LinkedIn login failed — aborting scrape")
                    return []
                jobs = await self.scrape_jobs(page)
                await _random_delay(5, 10)
                feed_jobs = await self.scrape_feed(page)
                return jobs + feed_jobs
            finally:
                await browser.close()
