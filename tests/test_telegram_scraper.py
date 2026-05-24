import pytest
from scrapers.telegram_scraper import is_job_post, extract_title, extract_company, extract_job_info


def test_is_job_post_true_for_hiring():
    assert is_job_post("We're hiring a Software Engineer!") is True


def test_is_job_post_true_for_looking_for():
    assert is_job_post("Looking for a senior developer at our startup") is True


def test_is_job_post_true_for_join_our_team():
    assert is_job_post("Come join our team! We have an open role for a PM.") is True


def test_is_job_post_false_for_unrelated_text():
    assert is_job_post("Check out this great article about AI trends in 2026") is False


def test_is_job_post_false_for_empty_string():
    assert is_job_post("") is False


def test_extract_title_hiring_colon_pattern():
    title = extract_title("Hiring: Senior Backend Engineer at Acme Corp")
    assert "Senior Backend Engineer" in title


def test_extract_title_looking_for_pattern():
    title = extract_title("We are looking for a Python Developer to join our team")
    assert "Python Developer" in title


def test_extract_title_falls_back_to_first_line():
    title = extract_title("CTO at TechCorp\nWe build cool stuff")
    assert len(title) > 0
    assert len(title) <= 200


def test_extract_company_at_pattern():
    company = extract_company("Senior Engineer at Acme Corp, remote")
    assert "Acme" in company


def test_extract_company_at_sign_pattern():
    company = extract_company("Hiring Python dev @TechStartup")
    assert "TechStartup" in company


def test_extract_company_returns_unknown_when_no_match():
    company = extract_company("We are looking for a developer!")
    assert company == "Unknown"


def test_extract_job_info_returns_all_fields():
    text = "We're hiring a Python Developer at TechCorp. Remote. DM us!"
    info = extract_job_info(text)
    assert "title" in info
    assert "company" in info
    assert "description" in info
    assert "raw_text" in info
    assert info["raw_text"] == text


def test_extract_job_info_description_capped_at_500_chars():
    text = "Hiring: Engineer at Co. " + "x" * 600
    info = extract_job_info(text)
    assert len(info["description"]) <= 500
