import asyncio
import logging
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from config import config
from db.database import Database
from delivery.telegram_bot import TelegramBot
from enrichment.company_research import CompanyResearcher
from enrichment.connections_finder import ConnectionsFinder
from enrichment.startup_scorer import score_startups
from scrapers.csv_parser import parse_csv, start_folder_watcher
from scrapers.linkedin_scraper import LinkedInScraper
from scrapers.telegram_scraper import TelegramScraper
from scrapers.web_crawler import WebCrawler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)s  %(levelname)s  %(message)s",
)
logger = logging.getLogger(__name__)


class JobAgent:
    def __init__(self):
        self.db = Database()
        self.bot = TelegramBot()
        self.telegram_scraper = TelegramScraper(self.db)
        self.web_crawler = WebCrawler()
        self.linkedin_scraper = LinkedInScraper(self.bot)
        self.researcher = CompanyResearcher()
        self.connections_finder = ConnectionsFinder(self.bot)
        self.scheduler = AsyncIOScheduler()

    async def init(self):
        await self.db.init()
        await self.bot.send_alert("Job Agent started successfully.")

    async def run_linkedin_scrape(self):
        logger.info("Running LinkedIn scrape")
        jobs = await self.linkedin_scraper.run()
        for job in jobs:
            await self.db.add_job(
                title=job["title"],
                company=job["company"],
                source=job["source"],
                url=job.get("url"),
                description=job.get("raw_text", "")[:500],
                raw_text=job.get("raw_text", ""),
            )

    async def run_web_crawl(self):
        logger.info("Running web crawl")
        companies = await self.web_crawler.crawl_all()
        scored = score_startups(companies)
        for s in scored:
            await self.db.add_startup(
                name=s["name"],
                description=s.get("description", ""),
                funding_stage=s.get("funding_stage", ""),
                funding_amount=s.get("funding_amount", ""),
                website=s.get("website", ""),
                linkedin_url="",
                source=s.get("source", "web"),
                score=s["score"],
                matched_keywords=s["matched_keywords"],
            )

    async def handle_new_csv(self, path: Path):
        logger.info(f"Processing CSV: {path}")
        companies = parse_csv(path)
        scored = score_startups(companies)
        for s in scored:
            await self.db.add_startup(
                name=s["name"],
                description=s.get("description", ""),
                funding_stage=s.get("funding_stage", ""),
                funding_amount=s.get("funding_amount", ""),
                website=s.get("website", ""),
                linkedin_url="",
                source=str(path),
                score=s["score"],
                matched_keywords=s["matched_keywords"],
            )

    async def process_new_jobs(self):
        """Enrich and deliver unsent jobs."""
        jobs = await self.db.get_unsent_jobs()
        logger.info(f"Processing {len(jobs)} unsent jobs")
        for job in jobs:
            company = await self.db.get_company(job["company"])
            if not company:
                researched = await self.researcher.research(job["company"])
                if researched.get("linkedin_url") or researched.get("website"):
                    await self.db.add_company(
                        name=job["company"],
                        website=researched.get("website", ""),
                        linkedin_url=researched.get("linkedin_url", ""),
                        description="",
                    )
                company = researched

            connections = await self.db.get_connections(job["company"])
            if not connections and company and company.get("linkedin_url"):
                raw_conns = await self.connections_finder.find_connections(
                    company["linkedin_url"]
                )
                for conn in raw_conns:
                    await self.db.add_connection(
                        company_name=job["company"],
                        connection_name=conn["connection_name"],
                        degree=conn["degree"],
                        profile_url=conn["profile_url"],
                    )
                connections = raw_conns
                await asyncio.sleep(2)

            sent = await self.bot.send_job(job, company, connections)
            if sent:
                await self.db.mark_job_sent(job["id"])

    async def send_daily_digest(self):
        """Send top startups to Telegram and mark them sent."""
        startups = await self.db.get_unsent_startups(min_score=2.0)
        logger.info(f"Daily digest: {len(startups)} startups")
        sent_startups = startups[:10]
        await self.bot.send_daily_digest(startups)
        for s in sent_startups:
            await self.db.mark_startup_sent(s["id"])

    def _setup_scheduler(self):
        interval = max(config.scrape_interval_minutes, 5)
        linkedin_interval = max(config.scrape_interval_minutes, config.linkedin_min_interval_minutes)

        self.scheduler.add_job(
            self.run_linkedin_scrape,
            IntervalTrigger(minutes=linkedin_interval),
            id="linkedin_scrape",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self.run_web_crawl,
            IntervalTrigger(minutes=interval),
            id="web_crawl",
            max_instances=1,
            coalesce=True,
        )
        self.scheduler.add_job(
            self.process_new_jobs,
            IntervalTrigger(minutes=5),
            id="process_jobs",
            max_instances=1,
            coalesce=True,
        )
        digest_hour, digest_minute = config.daily_digest_time.split(":")
        self.scheduler.add_job(
            self.send_daily_digest,
            CronTrigger(hour=int(digest_hour), minute=int(digest_minute)),
            id="daily_digest",
            max_instances=1,
            coalesce=True,
        )

    async def run(self):
        await self.init()
        loop = asyncio.get_running_loop()

        observer = start_folder_watcher(self.handle_new_csv, loop)
        self._setup_scheduler()
        self.scheduler.start()

        logger.info("Scheduler started. Beginning Telegram listener.")
        try:
            await self.telegram_scraper.start()
            await self.telegram_scraper.scrape_history()
            await self.telegram_scraper.listen()
        finally:
            observer.stop()
            observer.join()
            self.scheduler.shutdown()


if __name__ == "__main__":
    agent = JobAgent()
    asyncio.run(agent.run())
