import pytest
from unittest.mock import AsyncMock, patch
from scrapers.linkedin_scraper import check_captcha, is_job_in_feed


async def make_page(url: str = "https://www.linkedin.com/feed/", content: str = "") -> AsyncMock:
    page = AsyncMock()
    page.url = url
    page.content = AsyncMock(return_value=content)
    return page


async def test_check_captcha_true_for_checkpoint_url():
    page = await make_page(url="https://www.linkedin.com/checkpoint/challenge/")
    assert await check_captcha(page) is True


async def test_check_captcha_true_for_captcha_in_content():
    page = await make_page(content="<html>Please solve the captcha to continue</html>")
    assert await check_captcha(page) is True


async def test_check_captcha_false_for_normal_feed():
    page = await make_page(
        url="https://www.linkedin.com/feed/",
        content="<html>Welcome to your feed</html>",
    )
    assert await check_captcha(page) is False


def test_is_job_in_feed_true_for_hiring_post():
    assert is_job_in_feed("We're hiring a Senior Engineer! DM to apply.") is True


def test_is_job_in_feed_true_for_job_opening():
    assert is_job_in_feed("Exciting job opening at our startup. Apply now!") is True


def test_is_job_in_feed_false_for_regular_post():
    assert is_job_in_feed("Just attended an amazing AI conference today.") is False


async def test_login_returns_false_on_captcha():
    from scrapers.linkedin_scraper import LinkedInScraper

    mock_bot = AsyncMock()
    mock_bot.send_alert = AsyncMock()

    scraper = LinkedInScraper(bot=mock_bot)

    page = AsyncMock()
    page.goto = AsyncMock()
    page.fill = AsyncMock()
    page.click = AsyncMock()
    page.url = "https://www.linkedin.com/checkpoint/challenge/"
    page.content = AsyncMock(return_value="")

    with patch("scrapers.linkedin_scraper.config") as mock_cfg:
        mock_cfg.linkedin_email = "test@test.com"
        mock_cfg.linkedin_password = "pass"
        mock_cfg.linkedin_min_delay = 0.01
        mock_cfg.linkedin_max_delay = 0.02
        result = await scraper.login(page)

    assert result is False
    mock_bot.send_alert.assert_called_once()
