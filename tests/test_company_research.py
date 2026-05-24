import pytest
from unittest.mock import AsyncMock, patch


async def test_find_company_linkedin_returns_url_on_success():
    from enrichment.company_research import find_company_linkedin

    page = AsyncMock()
    page.goto = AsyncMock()
    link_el = AsyncMock()
    link_el.get_attribute = AsyncMock(return_value="https://linkedin.com/company/acme")
    page.query_selector = AsyncMock(return_value=link_el)

    with patch("enrichment.company_research.random_delay", new=AsyncMock()):
        result = await find_company_linkedin("Acme Corp", page)

    assert result == "https://linkedin.com/company/acme"


async def test_find_company_linkedin_returns_none_when_no_result():
    from enrichment.company_research import find_company_linkedin

    page = AsyncMock()
    page.goto = AsyncMock()
    page.query_selector = AsyncMock(return_value=None)

    with patch("enrichment.company_research.random_delay", new=AsyncMock()):
        result = await find_company_linkedin("NoSuchCompany XYZ", page)

    assert result is None


async def test_find_company_website_returns_url_on_success():
    from enrichment.company_research import find_company_website

    page = AsyncMock()
    page.goto = AsyncMock()
    link_el = AsyncMock()
    link_el.get_attribute = AsyncMock(return_value="https://acme.com")
    page.query_selector_all = AsyncMock(return_value=[link_el])

    with patch("enrichment.company_research.random_delay", new=AsyncMock()):
        result = await find_company_website("Acme Corp", page)

    assert result == "https://acme.com"


async def test_find_company_website_returns_none_for_non_http_link():
    from enrichment.company_research import find_company_website

    page = AsyncMock()
    page.goto = AsyncMock()
    link_el = AsyncMock()
    link_el.get_attribute = AsyncMock(return_value="/relative/path")
    page.query_selector_all = AsyncMock(return_value=[link_el])

    with patch("enrichment.company_research.random_delay", new=AsyncMock()):
        result = await find_company_website("Acme Corp", page)

    assert result is None


async def test_find_company_website_skips_duckduckgo_results():
    from enrichment.company_research import find_company_website

    page = AsyncMock()
    page.goto = AsyncMock()
    ddg_el = AsyncMock()
    ddg_el.get_attribute = AsyncMock(return_value="https://duckduckgo.com/l/?kk=something")
    real_el = AsyncMock()
    real_el.get_attribute = AsyncMock(return_value="https://acme.com")
    page.query_selector_all = AsyncMock(return_value=[ddg_el, real_el])

    with patch("enrichment.company_research.random_delay", new=AsyncMock()):
        result = await find_company_website("Acme Corp", page)

    assert result == "https://acme.com"


async def test_researcher_returns_dict_with_name():
    from enrichment.company_research import CompanyResearcher

    with patch("enrichment.company_research.async_playwright") as mock_pw:
        mock_playwright = AsyncMock()
        mock_pw.return_value.__aenter__ = AsyncMock(return_value=mock_playwright)
        mock_pw.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_browser = AsyncMock()
        mock_playwright.chromium.launch = AsyncMock(return_value=mock_browser)
        mock_context = AsyncMock()
        mock_browser.new_context = AsyncMock(return_value=mock_context)
        mock_page = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_page.goto = AsyncMock()
        mock_page.query_selector = AsyncMock(return_value=None)

        with patch("enrichment.company_research.Stealth") as mock_stealth_cls:
            mock_stealth = AsyncMock()
            mock_stealth_cls.return_value = mock_stealth
            mock_stealth.apply_stealth_async = AsyncMock()
            with patch("enrichment.company_research.random_delay", new=AsyncMock()):
                researcher = CompanyResearcher()
                result = await researcher.research("Acme Corp")

    assert result["name"] == "Acme Corp"
    assert "linkedin_url" in result
    assert "website" in result
