import pytest
from pathlib import Path
from db.database import Database


@pytest.fixture
async def db(tmp_path):
    path = tmp_path / "test.db"
    database = Database(path)
    await database.init()
    return database


async def test_add_job_returns_true_for_new(db):
    result = await db.add_job("Engineer", "Acme", "telegram:test", None, "desc", "raw")
    assert result is True


async def test_add_job_returns_false_for_duplicate(db):
    await db.add_job("Engineer", "Acme", "telegram:test", None, "desc", "raw")
    result = await db.add_job("Engineer", "Acme", "telegram:test", None, "desc", "raw")
    assert result is False


async def test_job_exists_after_insert(db):
    await db.add_job("Engineer", "Acme", "telegram:test", None, "desc", "raw")
    assert await db.job_exists("Engineer", "Acme", "telegram:test") is True


async def test_job_not_exists_before_insert(db):
    assert await db.job_exists("Engineer", "Acme", "telegram:test") is False


async def test_get_unsent_jobs_returns_new(db):
    await db.add_job("Engineer", "Acme", "telegram:test", None, "desc", "raw")
    jobs = await db.get_unsent_jobs()
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Engineer"


async def test_mark_job_sent_removes_from_unsent(db):
    await db.add_job("Engineer", "Acme", "telegram:test", None, "desc", "raw")
    jobs = await db.get_unsent_jobs()
    await db.mark_job_sent(jobs[0]["id"])
    assert await db.get_unsent_jobs() == []


async def test_add_startup_returns_true_for_new(db):
    result = await db.add_startup(
        "StartupX", "desc", "Series A", "$5M",
        "https://x.com", "", "csv", 3.0, "SaaS,B2B"
    )
    assert result is True


async def test_add_startup_returns_false_for_duplicate(db):
    await db.add_startup("StartupX", "desc", "Series A", "$5M", "", "", "csv", 3.0, "")
    result = await db.add_startup("StartupX", "desc", "Series A", "$5M", "", "", "csv", 3.0, "")
    assert result is False


async def test_get_unsent_startups_filters_by_score(db):
    await db.add_startup("LowScore", "desc", "", "", "", "", "csv", 0.5, "")
    await db.add_startup("HighScore", "desc", "Series A", "$5M", "", "", "csv", 3.0, "SaaS")
    results = await db.get_unsent_startups(min_score=2.0)
    assert len(results) == 1
    assert results[0]["name"] == "HighScore"


async def test_mark_startup_sent(db):
    await db.add_startup("StartupX", "desc", "", "", "", "", "csv", 3.0, "")
    startups = await db.get_unsent_startups()
    await db.mark_startup_sent(startups[0]["id"])
    assert await db.get_unsent_startups() == []


async def test_add_and_get_company(db):
    await db.add_company("Acme", "https://acme.com", "https://li.com/acme", "desc")
    company = await db.get_company("Acme")
    assert company is not None
    assert company["website"] == "https://acme.com"


async def test_get_company_returns_none_when_missing(db):
    assert await db.get_company("NonExistent") is None


async def test_add_and_get_connections(db):
    await db.add_connection("Acme", "Alice", 1, "https://li.com/alice")
    await db.add_connection("Acme", "Bob", 2, "https://li.com/bob")
    conns = await db.get_connections("Acme")
    assert len(conns) == 2
    assert conns[0]["degree"] == 1


async def test_add_connection_duplicate_ignored(db):
    await db.add_connection("Acme", "Alice", 1, "https://li.com/alice")
    await db.add_connection("Acme", "Alice", 1, "https://li.com/alice")
    conns = await db.get_connections("Acme")
    assert len(conns) == 1
