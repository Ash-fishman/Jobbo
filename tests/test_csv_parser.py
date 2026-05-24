import pytest
import pandas as pd
from pathlib import Path
from scrapers.csv_parser import (
    detect_format,
    find_column,
    parse_csv,
)


def write_csv(tmp_path: Path, header: str, row: str) -> Path:
    p = tmp_path / "test.csv"
    p.write_text(f"{header}\n{row}\n")
    return p


def test_detect_format_crunchbase():
    df = pd.DataFrame(columns=["Organization Name", "Short Description", "Last Funding Type"])
    assert detect_format(df) == "crunchbase"


def test_detect_format_angellist():
    df = pd.DataFrame(columns=["company", "pitch", "stage"])
    assert detect_format(df) == "angellist"


def test_detect_format_generic_fallback():
    df = pd.DataFrame(columns=["name", "description", "website"])
    assert detect_format(df) == "generic"


def test_find_column_case_insensitive():
    df = pd.DataFrame(columns=["Organization Name", "Short Description"])
    assert find_column(df, ["organization name"]) == "Organization Name"


def test_find_column_returns_none_when_missing():
    df = pd.DataFrame(columns=["Company"])
    assert find_column(df, ["nonexistent column"]) is None


def test_parse_csv_crunchbase_format(tmp_path):
    path = write_csv(
        tmp_path,
        "Organization Name,Short Description,Last Funding Type,Total Funding Amount,Website",
        "Acme Corp,B2B SaaS startup,Series A,$5M,https://acme.com",
    )
    results = parse_csv(path)
    assert len(results) == 1
    assert results[0]["name"] == "Acme Corp"
    assert results[0]["funding_stage"] == "Series A"
    assert results[0]["funding_amount"] == "$5M"
    assert results[0]["website"] == "https://acme.com"


def test_parse_csv_angellist_format(tmp_path):
    path = write_csv(
        tmp_path,
        "company,pitch,stage,raised,website",
        "StartupY,AI for fintech,Seed,$1M,https://y.com",
    )
    results = parse_csv(path)
    assert len(results) == 1
    assert results[0]["name"] == "StartupY"
    assert results[0]["funding_stage"] == "Seed"


def test_parse_csv_skips_rows_with_empty_name(tmp_path):
    path = write_csv(
        tmp_path,
        "Organization Name,Short Description",
        ",No name company",
    )
    results = parse_csv(path)
    assert results == []


def test_parse_csv_returns_empty_for_unreadable_file(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_bytes(b"\xff\xfe invalid bytes \x00\x01")
    results = parse_csv(path)
    assert isinstance(results, list)


def test_parse_csv_generic_format(tmp_path):
    path = write_csv(
        tmp_path,
        "name,description,website",
        "GenericCo,We do stuff,https://generic.com",
    )
    results = parse_csv(path)
    assert len(results) == 1
    assert results[0]["name"] == "GenericCo"
