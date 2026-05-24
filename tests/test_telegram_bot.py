from unittest.mock import AsyncMock, patch
import pytest
from delivery.telegram_bot import format_job_message, format_startup_message, TelegramBot


def test_format_job_message_contains_title_and_source():
    job = {"title": "Python Engineer", "company": "Acme", "source": "telegram:test", "url": None}
    result = format_job_message(job)
    assert "Python Engineer" in result
    assert "Acme" in result
    assert "telegram:test" in result


def test_format_job_message_includes_url_when_present():
    job = {"title": "Engineer", "company": "Co", "source": "linkedin:jobs", "url": "https://li.com/job/1"}
    result = format_job_message(job)
    assert "li.com/job/1" in result or "li\\.com/job/1" in result


def test_format_job_message_includes_company_links():
    job = {"title": "Engineer", "company": "Co", "source": "linkedin:jobs", "url": None}
    company = {"website": "https://co.com", "linkedin_url": "https://li.com/company/co"}
    result = format_job_message(job, company=company)
    assert "co.com" in result or "co\\.com" in result
    assert "li.com/company/co" in result or "li\\.com/company/co" in result


def test_format_job_message_lists_connections():
    job = {"title": "Engineer", "company": "Co", "source": "telegram:g", "url": None}
    connections = [
        {"connection_name": "Alice Smith", "degree": 1, "profile_url": "https://li.com/alice"},
        {"connection_name": "Bob Jones", "degree": 2, "profile_url": ""},
    ]
    result = format_job_message(job, connections=connections)
    assert "Alice Smith" in result
    assert "1°" in result
    assert "Bob Jones" in result


def test_format_startup_message_contains_key_fields():
    startup = {
        "name": "StartupX", "description": "B2B SaaS platform", "funding_stage": "Series A",
        "funding_amount": "$5M", "website": "https://x.com", "linkedin_url": "",
        "score": 4.0, "matched_keywords": "B2B,SaaS",
    }
    result = format_startup_message(startup)
    assert "StartupX" in result
    assert "Series A" in result
    assert "$5M" in result
    assert "B2B,SaaS" in result


def test_format_startup_message_includes_connections():
    startup = {
        "name": "StartupX", "description": "", "funding_stage": "", "funding_amount": "",
        "website": "", "linkedin_url": "", "score": 2.0, "matched_keywords": "",
    }
    connections = [{"connection_name": "Carol", "degree": 1, "profile_url": ""}]
    result = format_startup_message(startup, connections=connections)
    assert "Carol" in result


@pytest.mark.asyncio
async def test_send_alert_calls_send_message():
    with patch("delivery.telegram_bot.config") as mock_cfg:
        mock_cfg.telegram_bot_token = "test_token"
        mock_cfg.telegram_chat_id = "123"
        bot = TelegramBot()
        bot.bot = AsyncMock()
        bot.bot.send_message = AsyncMock()
        await bot.send_alert("CAPTCHA detected")
        bot.bot.send_message.assert_called_once()
        call_kwargs = bot.bot.send_message.call_args.kwargs
        assert "CAPTCHA detected" in call_kwargs.get("text", "")


@pytest.mark.asyncio
async def test_send_job_calls_send_message():
    with patch("delivery.telegram_bot.config") as mock_cfg:
        mock_cfg.telegram_bot_token = "test_token"
        mock_cfg.telegram_chat_id = "123"
        bot = TelegramBot()
        bot.bot = AsyncMock()
        bot.bot.send_message = AsyncMock()
        job = {"title": "Eng", "company": "Co", "source": "telegram:g", "url": None}
        await bot.send_job(job)
        bot.bot.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_send_daily_digest_does_nothing_for_empty_list():
    with patch("delivery.telegram_bot.config") as mock_cfg:
        mock_cfg.telegram_bot_token = "test_token"
        mock_cfg.telegram_chat_id = "123"
        bot = TelegramBot()
        bot.bot = AsyncMock()
        bot.bot.send_message = AsyncMock()
        await bot.send_daily_digest([])
        bot.bot.send_message.assert_not_called()
