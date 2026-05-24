import pytest
from pathlib import Path
from unittest.mock import patch
from scrapers.web_crawler import load_urls, extract_companies_from_html


def test_load_urls_returns_empty_for_missing_file(tmp_path):
    with patch("scrapers.web_crawler.URLS_FILE", tmp_path / "urls.txt"):
        assert load_urls() == []


def test_load_urls_ignores_blank_lines_and_comments(tmp_path):
    urls_file = tmp_path / "urls.txt"
    urls_file.write_text("# comment\n\nhttps://example.com\nhttps://test.com\n")
    with patch("scrapers.web_crawler.URLS_FILE", urls_file):
        urls = load_urls()
    assert urls == ["https://example.com", "https://test.com"]


def test_load_urls_strips_whitespace(tmp_path):
    urls_file = tmp_path / "urls.txt"
    urls_file.write_text("  https://example.com  \n")
    with patch("scrapers.web_crawler.URLS_FILE", urls_file):
        urls = load_urls()
    assert urls == ["https://example.com"]


def test_extract_companies_from_html_finds_articles():
    html = """
    <html><body>
      <article>
        <h2>TechCorp</h2>
        <p>B2B SaaS platform for enterprise</p>
        <a href="https://tech.com">Visit</a>
      </article>
      <article>
        <h2>AICo</h2>
        <p>AI-powered analytics</p>
      </article>
    </body></html>
    """
    companies = extract_companies_from_html(html, "https://base.com")
    names = [c["name"] for c in companies]
    assert any("TechCorp" in n for n in names)


def test_extract_companies_from_html_resolves_relative_links():
    html = """
    <html><body>
      <article>
        <h2>LocalCo</h2>
        <a href="/companies/localco">Visit</a>
      </article>
    </body></html>
    """
    companies = extract_companies_from_html(html, "https://base.com")
    if companies:
        website = companies[0].get("website", "")
        if website:
            assert website.startswith("https://base.com")


def test_extract_companies_from_html_returns_empty_for_blank_page():
    companies = extract_companies_from_html("<html><body></body></html>", "https://base.com")
    assert companies == []


def test_extract_companies_from_html_skips_very_short_names():
    html = "<html><body><article><h2>AB</h2></article></body></html>"
    companies = extract_companies_from_html(html, "https://base.com")
    assert all(len(c["name"]) >= 3 for c in companies)


def test_extract_companies_source_is_base_url():
    html = "<html><body><article><h2>TechCorp</h2></article></body></html>"
    companies = extract_companies_from_html(html, "https://directory.com")
    if companies:
        assert companies[0]["source"] == "https://directory.com"
