
import re
import csv
import argparse
from datetime import datetime
from pathlib import Path


# =====================================
# 1. NORMALIZATION
# =====================================

def normalize_record(row):
    """
    Clean whitespace, names and email addresses.
    """

    cleaned = {
        key: (value or "").strip()
        for key, value in row.items()
        if key is not None
    }

    cleaned["full_name"] = cleaned.get("full_name", "").title()
    cleaned["email"] = cleaned.get("email", "").lower()

    return cleaned


# =====================================
# 2. EMAIL VALIDATION
# =====================================

def is_valid_email(email):
    """
    Check whether an email has a valid basic structure.
    """

    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
        r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$"
    )

    return re.match(pattern, email) is not None


# =====================================
# 3. DATE VALIDATION
# =====================================

def is_valid_date(date_value):
    """
    Check whether the date follows YYYY-MM-DD format.
    """

    try:
        datetime.strptime(date_value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


# =====================================
# 4. RECORD VALIDATION
# =====================================

def validate_record(record):
    """
    Return None if valid, otherwise return the rejection reason.
    """

    email = record.get("email", "")
    updated_at = record.get("updated_at", "")

    if not email:
        return "missing_email"

    if not is_valid_email(email):
        return "invalid_email"

    if not is_valid_date(updated_at):
        return "invalid_date"

    return None


# =====================================
# 5. DUPLICATE MERGING
# =====================================

def merge_records(existing, new_record):
    """
    The most recent record wins.
    Empty fields are filled using values from the older record.
    """

    existing_date = datetime.strptime(
        existing["updated_at"], "%Y-%m-%d"
    )

    new_date = datetime.strptime(
        new_record["updated_at"], "%Y-%m-%d"
    )

    if new_date >= existing_date:
        newer = new_record
        older = existing
    else:
        newer = existing
        older = new_record

    fields = ["full_name", "email", "company", "updated_at"]

    merged = {}

    for field in fields:
        merged[field] = newer.get(field) or older.get(field) or ""

    return merged


# =====================================
# 6. CSV PROCESSING PIPELINE
# =====================================

def process_csv(input_path):
    """
    Read contacts, validate records, merge duplicates,
    and generate clean.csv and rejected.csv.
    """

    contacts = {}
    rejected = []

    input_path = Path(input_path)

    # Read the input CSV file.
    with input_path.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            try:
                # Handle rows that cannot be read as dictionaries.
                if not isinstance(row, dict):
                    rejected.append({
                        "id": "",
                        "reason": "missing_email"
                    })
                    continue

                record_id = (row.get("id") or "").strip()

                # Normalize the record.
                record = normalize_record(row)

                # Validate the record.
                reason = validate_record(record)

                if reason:
                    rejected.append({
                        "id": record_id,
                        "reason": reason
                    })
                    continue

                email = record["email"]

                # Merge records with duplicate email addresses.
                if email in contacts:
                    contacts[email] = merge_records(
                        contacts[email], record
                    )
                else:
                    contacts[email] = record

            except (ValueError, TypeError, AttributeError):
                # Reject a malformed row and continue processing.
                rejected.append({
                    "id": (row.get("id") or "").strip()
                    if isinstance(row, dict) else "",
                    "reason": "missing_email"
                })

    # Prepare the clean output.
    clean_records = []

    for email, record in contacts.items():

        domain = email.split("@", 1)[1]

        clean_records.append({
            "full_name": record["full_name"],
            "email": email,
            "domain": domain,
            "company": record["company"],
            "updated_at": record["updated_at"]
        })

    # Output files are created beside the input file.
    clean_path = input_path.parent / "clean.csv"
    rejected_path = input_path.parent / "rejected.csv"

    # Write clean.csv.
    clean_columns = [
        "full_name",
        "email",
        "domain",
        "company",
        "updated_at"
    ]

    with clean_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=clean_columns
        )

        writer.writeheader()
        writer.writerows(clean_records)

    # Write rejected.csv.
    rejected_columns = ["id", "reason"]

    with rejected_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=rejected_columns
        )

        writer.writeheader()
        writer.writerows(rejected)

    print("CSV processing completed successfully!")
    print(f"Valid unique contacts: {len(clean_records)}")
    print(f"Rejected records: {len(rejected)}")
    print(f"Clean output: {clean_path}")
    print(f"Rejected output: {rejected_path}")


# =====================================
# 7. COMMAND LINE INTERFACE
# =====================================

def main():
    parser = argparse.ArgumentParser(
        description="Clean and validate contact CSV data."
    )

    parser.add_argument(
        "input_file",
        help="Path to the input contacts CSV file"
    )

    args = parser.parse_args()

    process_csv(args.input_file)


if __name__ == "__main__":
    main()
