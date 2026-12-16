
from task3.pipeline import (
    normalize_record,
    is_valid_email,
    is_valid_date,
    validate_record,
    merge_records,
)


# =====================================
# 1. NORMALIZATION TESTS
# =====================================

def test_normalize_name_and_email():
    row = {
        "full_name": "  JOHN SMITH  ",
        "email": " John.Smith@Acme.com ",
        "company": " Acme Inc ",
        "updated_at": " 2026-11-01 "
    }

    result = normalize_record(row)

    assert result["full_name"] == "John Smith"
    assert result["email"] == "john.smith@acme.com"
    assert result["company"] == "Acme Inc"
    assert result["updated_at"] == "2026-11-01"


def test_normalize_empty_fields():
    row = {
        "full_name": None,
        "email": None,
        "company": None,
        "updated_at": None
    }

    result = normalize_record(row)

    assert result["full_name"] == ""
    assert result["email"] == ""


# =====================================
# 2. EMAIL VALIDATION TESTS
# =====================================

def test_valid_email():
    assert is_valid_email("john.smith@acme.com") is True


def test_invalid_email():
    assert is_valid_email("sara@@globex.io") is False
    assert is_valid_email("tom.hardy@gmail") is False


# =====================================
# 3. DATE VALIDATION TESTS
# =====================================

def test_valid_date():
    assert is_valid_date("2026-11-01") is True


def test_invalid_date():
    assert is_valid_date("not-a-date") is False
    assert is_valid_date("2026-02-30") is False


# =====================================
# 4. RECORD VALIDATION TESTS
# =====================================

def test_missing_email_rejection():
    record = {
        "email": "",
        "updated_at": "2026-11-01"
    }

    assert validate_record(record) == "missing_email"


def test_invalid_email_rejection():
    record = {
        "email": "sara@@globex.io",
        "updated_at": "2026-11-01"
    }

    assert validate_record(record) == "invalid_email"


def test_invalid_date_rejection():
    record = {
        "email": "nina@hooli.com",
        "updated_at": "not-a-date"
    }

    assert validate_record(record) == "invalid_date"


def test_valid_record():
    record = {
        "email": "john@acme.com",
        "updated_at": "2026-11-01"
    }

    assert validate_record(record) is None


# =====================================
# 5. DUPLICATE MERGING TESTS
# =====================================

def test_newer_record_wins():
    older = {
        "full_name": "John Smith",
        "email": "john@acme.com",
        "company": "Old Company",
        "updated_at": "2026-11-01"
    }

    newer = {
        "full_name": "John Smith",
        "email": "john@acme.com",
        "company": "New Company",
        "updated_at": "2026-11-20"
    }

    result = merge_records(older, newer)

    assert result["company"] == "New Company"
    assert result["updated_at"] == "2026-11-20"


def test_empty_newer_fields_use_older_values():
    older = {
        "full_name": "John Smith",
        "email": "john@acme.com",
        "company": "Acme Inc",
        "updated_at": "2026-11-01"
    }

    newer = {
        "full_name": "John Smith",
        "email": "john@acme.com",
        "company": "",
        "updated_at": "2026-11-20"
    }

    result = merge_records(older, newer)

    assert result["company"] == "Acme Inc"
    assert result["updated_at"] == "2026-11-20"


def test_older_record_can_arrive_after_newer_record():
    newer = {
        "full_name": "John Smith",
        "email": "john@acme.com",
        "company": "Acme Inc",
        "updated_at": "2026-11-20"
    }

    older = {
        "full_name": "John Smith",
        "email": "john@acme.com",
        "company": "Old Company",
        "updated_at": "2026-11-01"
    }

    result = merge_records(newer, older)

    assert result["company"] == "Acme Inc"
    assert result["updated_at"] == "2026-11-20"
