import asyncio
import logging
from pathlib import Path
from typing import Callable, Awaitable, Dict, List, Optional

import pandas as pd
from watchdog.events import FileCreatedEvent, FileSystemEventHandler
from watchdog.observers import Observer

logger = logging.getLogger(__name__)

INPUT_DIR = Path("input")

_COLUMN_MAP = {
    "name": [
        "Organization Name", "Company Name", "Name", "company", "name", "startup",
    ],
    "description": [
        "Short Description", "Description", "About", "pitch", "description", "about",
    ],
    "funding_stage": [
        "Last Funding Type", "Funding Stage", "Stage", "stage", "funding_stage",
    ],
    "funding_amount": [
        "Total Funding Amount", "Funding Amount", "Raised", "raised",
        "funding_amount", "total_raised",
    ],
    "website": [
        "Website", "Homepage URL", "URL", "website", "url", "homepage",
    ],
}


def detect_format(df: pd.DataFrame) -> str:
    cols = [c.lower() for c in df.columns]
    if any("organization" in c for c in cols):
        return "crunchbase"
    if any(c in cols for c in ("pitch", "company")):
        return "angellist"
    return "generic"


def find_column(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    for candidate in candidates:
        for col in df.columns:
            if col.lower() == candidate.lower():
                return col
    return None


def _normalize_row(row: pd.Series, df: pd.DataFrame) -> Dict:
    result = {}
    for field, candidates in _COLUMN_MAP.items():
        col = find_column(df, candidates)
        val = row.get(col) if col else None
        result[field] = str(val).strip() if val is not None and pd.notna(val) else ""
    return result


def parse_csv(filepath: Path) -> List[Dict]:
    try:
        df = pd.read_csv(filepath, encoding="utf-8", on_bad_lines="skip")
    except Exception:
        try:
            df = pd.read_csv(filepath, encoding="latin-1", on_bad_lines="skip")
        except Exception as e:
            logger.error(f"Cannot parse {filepath}: {e}")
            return []

    results = []
    for _, row in df.iterrows():
        normalized = _normalize_row(row, df)
        if normalized.get("name"):
            results.append(normalized)

    logger.info(f"Parsed {len(results)} companies from {filepath}")
    return results


class _CSVHandler(FileSystemEventHandler):
    def __init__(
        self,
        callback: Callable[[Path], Awaitable[None]],
        loop: asyncio.AbstractEventLoop,
    ):
        self.callback = callback
        self.loop = loop

    def on_created(self, event: FileCreatedEvent):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() == ".csv":
            logger.info(f"New CSV detected: {path}")
            asyncio.run_coroutine_threadsafe(self.callback(path), self.loop)


def start_folder_watcher(
    callback: Callable[[Path], Awaitable[None]],
    loop: asyncio.AbstractEventLoop,
) -> Observer:
    INPUT_DIR.mkdir(exist_ok=True)
    handler = _CSVHandler(callback, loop)
    observer = Observer()
    observer.schedule(handler, str(INPUT_DIR), recursive=False)
    observer.start()
    logger.info(f"Watching {INPUT_DIR} for new CSV files")
    return observer
