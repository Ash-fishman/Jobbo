import os
from pathlib import Path
import pytest


def test_load_config_reads_telegram_groups_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEGRAM_API_ID", "12345")
    monkeypatch.setenv("TELEGRAM_API_HASH", "abc")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "tok")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    monkeypatch.setenv("LINKEDIN_EMAIL", "me@test.com")
    monkeypatch.setenv("LINKEDIN_PASSWORD", "pass")
    monkeypatch.setenv("TELEGRAM_GROUPS", "group1,group2")

    settings = tmp_path / "settings.yaml"
    settings.write_text(
        "keywords: [B2B]\ncrawl_urls: []\nscrape_interval_minutes: 20\ndaily_digest_time: '09:00'\n"
    )

    from config import load_config
    cfg = load_config(settings_path=settings)

    assert cfg.telegram_api_id == 12345
    assert cfg.telegram_groups == ["group1", "group2"]
    assert cfg.keywords == ["B2B"]
    assert cfg.scrape_interval_minutes == 20
    assert cfg.daily_digest_time == "09:00"


def test_load_config_defaults_when_settings_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEGRAM_API_ID", "0")
    monkeypatch.setenv("TELEGRAM_API_HASH", "")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "")
    monkeypatch.setenv("LINKEDIN_EMAIL", "")
    monkeypatch.setenv("LINKEDIN_PASSWORD", "")
    monkeypatch.setenv("TELEGRAM_GROUPS", "")

    from config import load_config
    cfg = load_config(settings_path=tmp_path / "nonexistent.yaml")

    assert cfg.keywords == []
    assert cfg.scrape_interval_minutes == 30
    assert cfg.daily_digest_time == "08:00"
    assert cfg.telegram_groups == []


def test_load_config_strips_whitespace_from_groups(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEGRAM_GROUPS", " group1 , group2 , ")
    for key in ("TELEGRAM_API_ID", "TELEGRAM_API_HASH", "TELEGRAM_BOT_TOKEN",
                "TELEGRAM_CHAT_ID", "LINKEDIN_EMAIL", "LINKEDIN_PASSWORD"):
        monkeypatch.setenv(key, "")

    from config import load_config
    cfg = load_config(settings_path=tmp_path / "nonexistent.yaml")

    assert cfg.telegram_groups == ["group1", "group2"]
