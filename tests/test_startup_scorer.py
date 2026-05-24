import pytest
from unittest.mock import patch
from enrichment.startup_scorer import score_startup, score_startups, STAGE_SCORES


def patched_keywords(keywords):
    return patch("enrichment.startup_scorer.config", keywords=keywords)


def test_score_startup_returns_zero_for_no_matches():
    with patched_keywords(["B2B", "SaaS"]):
        startup = {"name": "HardwareCo", "description": "industrial sensors", "funding_stage": ""}
        score, matched = score_startup(startup)
    assert score == 0.0
    assert matched == []


def test_score_startup_counts_each_keyword_once():
    with patched_keywords(["B2B", "SaaS", "fintech"]):
        startup = {"name": "B2B SaaS Co", "description": "B2B SaaS platform", "funding_stage": ""}
        score, matched = score_startup(startup)
    assert score == 2.0
    assert set(matched) == {"B2B", "SaaS"}


def test_score_startup_series_a_adds_bonus():
    with patched_keywords([]):
        startup = {"name": "Co", "description": "", "funding_stage": "Series A"}
        score, matched = score_startup(startup)
    assert score == STAGE_SCORES["series a"]


def test_score_startup_seed_adds_bonus():
    with patched_keywords([]):
        startup = {"name": "Co", "description": "", "funding_stage": "Seed"}
        score, matched = score_startup(startup)
    assert score == STAGE_SCORES["seed"]


def test_score_startup_unknown_stage_adds_no_bonus():
    with patched_keywords([]):
        startup = {"name": "Co", "description": "", "funding_stage": "Unknown"}
        score, matched = score_startup(startup)
    assert score == 0.0


def test_score_startup_keyword_case_insensitive():
    with patched_keywords(["Fintech"]):
        startup = {"name": "Co", "description": "fintech startup", "funding_stage": ""}
        score, matched = score_startup(startup)
    assert score == 1.0
    assert "Fintech" in matched


def test_score_startups_sorted_descending():
    with patched_keywords(["B2B", "SaaS"]):
        startups = [
            {"name": "Low", "description": "", "funding_stage": ""},
            {"name": "High", "description": "B2B SaaS platform", "funding_stage": "Series A"},
            {"name": "Mid", "description": "B2B tool", "funding_stage": ""},
        ]
        result = score_startups(startups)
    assert result[0]["name"] == "High"
    assert result[-1]["name"] == "Low"


def test_score_startups_adds_matched_keywords_field():
    with patched_keywords(["SaaS"]):
        startups = [{"name": "SaasCo", "description": "SaaS platform", "funding_stage": ""}]
        result = score_startups(startups)
    assert "matched_keywords" in result[0]
    assert "SaaS" in result[0]["matched_keywords"]


def test_score_startups_adds_score_field():
    with patched_keywords([]):
        startups = [{"name": "Co", "description": "", "funding_stage": ""}]
        result = score_startups(startups)
    assert "score" in result[0]
