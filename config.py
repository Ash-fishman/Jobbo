import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import yaml
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    telegram_api_id: int = 0
    telegram_api_hash: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    linkedin_email: str = ""
    linkedin_password: str = ""
    telegram_groups: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    crawl_urls: List[str] = field(default_factory=list)
    scrape_interval_minutes: int = 30
    daily_digest_time: str = "08:00"
    linkedin_min_delay: float = 2.0
    linkedin_max_delay: float = 8.0
    linkedin_min_interval_minutes: int = 15


def load_config(settings_path: Path = Path("settings.yaml")) -> Config:
    cfg = Config(
        telegram_api_id=int(os.getenv("TELEGRAM_API_ID", "0") or "0"),
        telegram_api_hash=os.getenv("TELEGRAM_API_HASH", ""),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
        linkedin_email=os.getenv("LINKEDIN_EMAIL", ""),
        linkedin_password=os.getenv("LINKEDIN_PASSWORD", ""),
    )

    groups_raw = os.getenv("TELEGRAM_GROUPS", "")
    cfg.telegram_groups = [g.strip() for g in groups_raw.split(",") if g.strip()]

    if settings_path.exists():
        with open(settings_path) as f:
            data = yaml.safe_load(f) or {}
        cfg.keywords = data.get("keywords", [])
        cfg.crawl_urls = data.get("crawl_urls", [])
        cfg.scrape_interval_minutes = data.get("scrape_interval_minutes", 30)
        cfg.daily_digest_time = data.get("daily_digest_time", "08:00")

    return cfg


config = load_config()
