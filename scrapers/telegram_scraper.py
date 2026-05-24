import logging
import re
from typing import Dict

from telethon import TelegramClient, events
from telethon.tl.types import Message

from config import config
from db.database import Database

logger = logging.getLogger(__name__)

_JOB_KEYWORDS = [
    "hiring", "we're hiring", "we are hiring",
    "looking for", "seeking a", "open role",
    "vacancy", "job opening", "join our team",
    "position available", "opportunity",
]

_TITLE_PATTERNS = [
    re.compile(r"(?:hiring|looking for|seeking)[:\s]+([^\n]{3,100})", re.I),
    re.compile(r"(?:we(?:'re| are) looking for) (?:a |an )?([^\n]{3,80})", re.I),
]

_COMPANY_PATTERNS = [
    re.compile(r"\bat\s+([A-Z][A-Za-z0-9\s&]{1,40})(?:\s*[,.\n]|$)"),
    re.compile(r"@([A-Za-z][A-Za-z0-9]{2,30})"),
    re.compile(r"(?:company|startup|firm)[:\s]+([^\n]{2,60})", re.I),
]


def is_job_post(text: str) -> bool:
    if not text:
        return False
    lower = text.lower()
    return any(kw in lower for kw in _JOB_KEYWORDS)


def extract_title(text: str) -> str:
    for pattern in _TITLE_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1).strip()[:200]
    return text.split("\n")[0].strip()[:200]


def extract_company(text: str) -> str:
    for pattern in _COMPANY_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1).strip()[:200]
    return "Unknown"


def extract_job_info(text: str) -> Dict:
    return {
        "title": extract_title(text),
        "company": extract_company(text),
        "description": text[:500],
        "raw_text": text,
    }


class TelegramScraper:
    def __init__(self, db: Database):
        self.db = db
        self.client = TelegramClient(
            "job_agent_session",
            config.telegram_api_id,
            config.telegram_api_hash,
        )
        self.groups = config.telegram_groups

    async def start(self):
        await self.client.start()
        logger.info("Telegram client started")

    async def scrape_history(self, limit: int = 100):
        """Scrape recent message history from all monitored groups."""
        for group in self.groups:
            try:
                async for msg in self.client.iter_messages(group, limit=limit):
                    text = msg.text or ""
                    if not is_job_post(text):
                        continue
                    info = extract_job_info(text)
                    await self.db.add_job(
                        title=info["title"],
                        company=info["company"],
                        source=f"telegram:{group}",
                        url=None,
                        description=info["description"],
                        raw_text=info["raw_text"],
                    )
            except Exception as e:
                logger.error(f"Error scraping history for {group}: {e}")

    async def listen(self):
        """Block and listen for new messages in monitored groups."""
        @self.client.on(events.NewMessage(chats=self.groups))
        async def handler(event: events.NewMessage.Event):
            msg: Message = event.message
            text = msg.text or ""
            if not is_job_post(text):
                return
            info = extract_job_info(text)
            chat = await event.get_chat()
            source = f"telegram:{getattr(chat, 'username', 'unknown')}"
            added = await self.db.add_job(
                title=info["title"],
                company=info["company"],
                source=source,
                url=None,
                description=info["description"],
                raw_text=info["raw_text"],
            )
            if added:
                logger.info(f"New job from {source}: {info['title']}")

        await self.client.run_until_disconnected()
