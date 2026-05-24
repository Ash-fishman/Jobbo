import aiosqlite
import logging
from pathlib import Path
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

DB_PATH = Path("job_agent.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT,
    source TEXT NOT NULL,
    url TEXT,
    description TEXT,
    raw_text TEXT,
    sent INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(title, company, source)
);

CREATE TABLE IF NOT EXISTS startups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    funding_stage TEXT,
    funding_amount TEXT,
    website TEXT,
    linkedin_url TEXT,
    source TEXT,
    score REAL DEFAULT 0,
    matched_keywords TEXT,
    sent INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    website TEXT,
    linkedin_url TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS connections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name TEXT NOT NULL,
    connection_name TEXT NOT NULL,
    degree INTEGER NOT NULL,
    profile_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(company_name, connection_name)
);
"""


class Database:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path

    async def init(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.executescript(_SCHEMA)
            await db.commit()

    async def add_job(
        self,
        title: str,
        company: str,
        source: str,
        url: Optional[str],
        description: str,
        raw_text: str,
    ) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """INSERT OR IGNORE INTO jobs
                       (title, company, source, url, description, raw_text)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (title, company, source, url, description, raw_text),
                )
                await db.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"add_job error: {e}")
            return False

    async def job_exists(self, title: str, company: str, source: str) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT 1 FROM jobs WHERE title=? AND company=? AND source=?",
                (title, company, source),
            )
            return await cursor.fetchone() is not None

    async def get_unsent_jobs(self) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM jobs WHERE sent=0 ORDER BY created_at DESC"
            )
            return [dict(row) for row in await cursor.fetchall()]

    async def mark_job_sent(self, job_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE jobs SET sent=1 WHERE id=?", (job_id,))
            await db.commit()

    async def add_startup(
        self,
        name: str,
        description: str,
        funding_stage: str,
        funding_amount: str,
        website: str,
        linkedin_url: str,
        source: str,
        score: float,
        matched_keywords: str,
    ) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """INSERT OR IGNORE INTO startups
                       (name, description, funding_stage, funding_amount, website,
                        linkedin_url, source, score, matched_keywords)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        name, description, funding_stage, funding_amount,
                        website, linkedin_url, source, score, matched_keywords,
                    ),
                )
                await db.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"add_startup error: {e}")
            return False

    async def get_unsent_startups(self, min_score: float = 0.0) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM startups WHERE sent=0 AND score>=? ORDER BY score DESC",
                (min_score,),
            )
            return [dict(row) for row in await cursor.fetchall()]

    async def mark_startup_sent(self, startup_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE startups SET sent=1 WHERE id=?", (startup_id,))
            await db.commit()

    async def add_company(
        self, name: str, website: str, linkedin_url: str, description: str
    ) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """INSERT OR IGNORE INTO companies (name, website, linkedin_url, description)
                       VALUES (?, ?, ?, ?)""",
                    (name, website, linkedin_url, description),
                )
                await db.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"add_company error: {e}")
            return False

    async def get_company(self, name: str) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM companies WHERE name=?", (name,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def add_connection(
        self, company_name: str, connection_name: str, degree: int, profile_url: str
    ) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """INSERT OR IGNORE INTO connections
                       (company_name, connection_name, degree, profile_url)
                       VALUES (?, ?, ?, ?)""",
                    (company_name, connection_name, degree, profile_url),
                )
                await db.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"add_connection error: {e}")
            return False

    async def get_connections(self, company_name: str) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM connections WHERE company_name=? ORDER BY degree",
                (company_name,),
            )
            return [dict(row) for row in await cursor.fetchall()]
