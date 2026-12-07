import pytest

from analytics.profiling import profile_dataset


def test_numeric_statistics():

    rows = [
        {"amount": 10},
        {"amount": 20},
        {"amount": 30},
        {"amount": 40}
    ]

    report = profile_dataset(rows)

    stats = report["column_profiles"][
        "amount"
    ]["numeric_statistics"]

    assert stats["mean"] == 25
    assert stats["median"] == 25
    assert stats["min"] == 10
    assert stats["max"] == 40


def test_missingness():

    rows = [
        {"amount": 10},
        {"amount": None},
        {"amount": 30},
        {"amount": ""}
    ]

    report = profile_dataset(rows)

    assert report["missing_cells"] == 2
    assert report["completeness_pct"] == 50


def test_categorical_statistics():

    rows = [
        {"department": "A"},
        {"department": "A"},
        {"department": "B"}
    ]

    report = profile_dataset(rows)

    stats = report["column_profiles"][
        "department"
    ]["categorical_statistics"]

    assert stats["unique_count"] == 2

    assert stats["top_values"][0] == {
        "value": "A",
        "count": 2
    }


def test_duplicate_rows():

    rows = [
        {"department": "A", "amount": 10},
        {"department": "A", "amount": 10},
        {"department": "B", "amount": 20}
    ]

    report = profile_dataset(rows)

    assert report["duplicate_rows"] == 1


def test_constant_column():

    rows = [
        {"state": "Texas", "amount": 10},
        {"state": "Texas", "amount": 20}
    ]

    report = profile_dataset(rows)

    assert "state" in report["constant_columns"]


def test_outlier_detection():

    rows = [
        {"amount": value}
        for value in [10, 11, 12, 13, 14, 100]
    ]

    report = profile_dataset(rows)

    stats = report["column_profiles"][
        "amount"
    ]["numeric_statistics"]

    assert stats["outlier_count"] == 1


def test_identifier_exclusion():

    rows = [
        {"court_id": 100},
        {"court_id": 200}
    ]

    report = profile_dataset(rows)

    profile = report["column_profiles"]["court_id"]

    assert profile["identifier_hint"] is True
    assert "numeric_statistics" not in profile


def test_all_missing():

    rows = [
        {"amount": None},
        {"amount": "NULL"}
    ]

    report = profile_dataset(rows)

    assert report["completeness_pct"] == 0

    assert report["column_profiles"][
        "amount"
    ]["unique_count"] == 0


def test_zero_iqr():

    rows = [
        {"amount": value}
        for value in [10, 10, 10, 10, 100]
    ]

    report = profile_dataset(rows)

    stats = report["column_profiles"][
        "amount"
    ]["numeric_statistics"]

    assert stats["iqr"] == 0
    assert stats["outlier_count"] is None


def test_empty_dataset():

    with pytest.raises(ValueError):
        profile_dataset([])
