import pytest

from metadata.web_parser import (
    validate_source_url,
    parse_html,
)

from metadata.extractor import extract_metadata


def test_approved_source():
    url = "https://www.txcourts.gov/statistics/"

    assert validate_source_url(url) == url


@pytest.mark.parametrize("url", [
    "http://www.txcourts.gov/",
    "https://localhost/",
    "https://127.0.0.1/",
    "https://169.254.169.254/",
    "https://www.txcourts.gov.evil.com/",
    "https://www.txcourts.gov:8080/",
])
def test_reject_unapproved_source(url):
    with pytest.raises(ValueError):
        validate_source_url(url)


def test_html_parser():
    html = """
    <html>
        <head>
            <title>OCA Statistics</title>
            <script>hidden_script</script>
        </head>
        <body>
            <h1>FY 2025 Court Performance</h1>
        </body>
    </html>
    """

    result = parse_html(html)

    assert result["title"] == "OCA Statistics"
    assert "FY 2025" in result["text"]
    assert "hidden_script" not in result["text"]


def test_fiscal_year_candidate():
    result = extract_metadata(
        "https://www.txcourts.gov/statistics/",
        {
            "title": "Court Performance FY 2025",
            "text": "Fiscal Year 2025",
        },
    )

    assert result["fiscal_year_candidates"] == [2025]
    assert result["fiscal_year"] is None
    assert result["verification_status"] == "pending_review"
    assert len(result["evidence"]) == 2


def test_multiple_fiscal_years():
    result = extract_metadata(
        "https://www.txcourts.gov/statistics/",
        {
            "title": "Age of Cases",
            "text": "FY 2024 and FY 2025",
        },
    )

    assert result["fiscal_year_candidates"] == [2024, 2025]
    assert result["fiscal_year"] is None


def test_missing_metadata():
    result = extract_metadata(
        "https://www.txcourts.gov/statistics/",
        {
            "title": "Statistics",
            "text": "Court data",
        },
    )

    assert result["fiscal_year_candidates"] == []
    assert result["benchmark"] is None
    assert result["business_rules"] == []
