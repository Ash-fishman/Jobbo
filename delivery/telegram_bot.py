import logging
from typing import Dict, List, Optional

from telegram import Bot
from telegram.constants import ParseMode
from telegram.helpers import escape_markdown

from config import config

logger = logging.getLogger(__name__)


def format_job_message(
    job: Dict,
    company: Optional[Dict] = None,
    connections: Optional[List[Dict]] = None,
) -> str:
    company = company or {}
    connections = connections or []

    def _esc(t):
        return escape_markdown(str(t) if t else "", version=2)

    lines = [
        f"*Job: {_esc(job['title'])}*",
        f"Company: {_esc(job['company'])}",
        f"Source: {_esc(job['source'])}",
    ]
    if company.get("website"):
        lines.append(f"Website: {_esc(company['website'])}")
    if company.get("linkedin_url"):
        lines.append(f"LinkedIn: {_esc(company['linkedin_url'])}")
    if job.get("url"):
        lines.append(f"Job URL: {_esc(job['url'])}")
    if connections:
        lines.append("Connections:")
        for conn in connections[:5]:
            name = _esc(conn.get("connection_name", ""))
            degree = conn.get("degree", "?")
            url = _esc(conn.get("profile_url", ""))
            suffix = f" — {url}" if url else ""
            lines.append(f"  - {name} ({degree}°){suffix}")
    return "\n".join(lines)


def format_startup_message(
    startup: Dict,
    connections: Optional[List[Dict]] = None,
) -> str:
    connections = connections or []

    def _esc(t):
        return escape_markdown(str(t) if t else "", version=2)

    lines = [
        f"*Startup: {_esc(startup['name'])}*",
        _esc((startup.get("description") or "")[:200]),
        f"Stage: {_esc(startup.get('funding_stage') or 'Unknown')} | Amount: {_esc(startup.get('funding_amount') or 'Unknown')}",
        f"Relevance score: {startup.get('score', 0):.1f}",
    ]
    if startup.get("website"):
        lines.append(f"Website: {_esc(startup['website'])}")
    if startup.get("linkedin_url"):
        lines.append(f"LinkedIn: {_esc(startup['linkedin_url'])}")
    if startup.get("matched_keywords"):
        lines.append(f"Matched keywords: {_esc(startup['matched_keywords'])}")
    if connections:
        lines.append("Connections:")
        for conn in connections[:5]:
            lines.append(f"  - {_esc(conn.get('connection_name', ''))} ({conn.get('degree', '?')}°)")
    return "\n".join(lines)


class TelegramBot:
    def __init__(self):
        token = config.telegram_bot_token or "placeholder"
        try:
            self.bot = Bot(token=token)
        except Exception:
            self.bot = None
        self.chat_id = config.telegram_chat_id

    async def send_job(
        self,
        job: Dict,
        company: Optional[Dict] = None,
        connections: Optional[List[Dict]] = None,
    ) -> bool:
        text = format_job_message(job, company, connections)
        try:
            await self.bot.send_message(
                chat_id=self.chat_id, text=text, parse_mode=ParseMode.MARKDOWN_V2
            )
            return True
        except Exception as e:
            logger.error(f"send_job error: {e}")
            return False

    async def send_startup(
        self, startup: Dict, connections: Optional[List[Dict]] = None
    ):
        text = format_startup_message(startup, connections)
        try:
            await self.bot.send_message(
                chat_id=self.chat_id, text=text, parse_mode=ParseMode.MARKDOWN_V2
            )
        except Exception as e:
            logger.error(f"send_startup error: {e}")

    async def send_daily_digest(self, startups: List[Dict]):
        if not startups:
            return
        header = f"*Daily Startup Digest — {len(startups)} companies*"
        try:
            await self.bot.send_message(
                chat_id=self.chat_id, text=header, parse_mode=ParseMode.MARKDOWN_V2
            )
            for startup in startups[:10]:
                await self.send_startup(startup)
        except Exception as e:
            logger.error(f"send_daily_digest error: {e}")

    async def send_alert(self, message: str):
        try:
            await self.bot.send_message(
                chat_id=self.chat_id, text=f"⚠️ ALERT: {message}"
            )
        except Exception as e:
            logger.error(f"send_alert error: {e}")
