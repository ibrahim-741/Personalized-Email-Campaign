
import csv

from pathlib import Path
from utils.email_checks import check_email


def read_recipients(file_path: Path) -> list[dict[str, str]]:
    """Read recipient records from a CSV file."""

    with file_path.open(
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as csv_file:

        reader = csv.DictReader(csv_file)

        required_columns = {"Name", "Email"}

        if not required_columns.issubset(set(reader.fieldnames or [])):
            raise ValueError(
                "CSV must contain Name and Email columns."
            )

        return list(reader)


def clean_recipients(
    recipients: list[dict[str, str]]
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Separate valid recipients from rejected records."""

    valid_recipients = []
    invalid_recipients = []

    seen_emails = set()

    for row_number, recipient in enumerate(recipients, start=2):

        name = (recipient.get("Name") or "").strip()
        email = (recipient.get("Email") or "").strip()

        reason = ""

        if not name:
            reason = "Name is missing."

        elif not email:
            reason = "Email is missing."

        else:

            is_valid, normalized_email, error = check_email(email)

            if not is_valid:
                reason = error

            else:

                email_key = normalized_email.casefold()

                if email_key in seen_emails:
                    reason = "Duplicate email address."

                else:
                    seen_emails.add(email_key)
                    email = normalized_email

        if reason:

            invalid_recipients.append({
                "Row": row_number,
                "Name": name,
                "Email": email,
                "Reason": reason,
            })

        else:

            valid_recipients.append({
                "Name": name,
                "Email": email,
            })

    return valid_recipients, invalid_recipients


def write_clean_csv(
    recipients: list[dict[str, str]],
    output_file: Path
) -> None:
    """Write validated recipients to a CSV file."""

    with output_file.open(
        mode="w",
        encoding="utf-8",
        newline=""
    ) as csv_file:

        fieldnames = ["Name", "Email"]

        writer = csv.DictWriter(
            csv_file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(recipients)


def write_invalid_csv(
    recipients: list[dict[str, str]],
    output_file: Path
) -> None:
    """Write rejected recipients and their reasons."""

    with output_file.open(
        mode="w",
        encoding="utf-8",
        newline=""
    ) as csv_file:

        fieldnames = ["Row", "Name", "Email", "Reason"]

        writer = csv.DictWriter(
            csv_file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(recipients)


def process_recipient_csv(
    input_file: Path,
    clean_file: Path,
    invalid_file: Path
) -> tuple[int, int]:
    """Read, validate, and save recipient records."""

    recipients = read_recipients(input_file)

    valid_recipients, invalid_recipients = clean_recipients(
        recipients
    )

    write_clean_csv(valid_recipients, clean_file)

    write_invalid_csv(invalid_recipients, invalid_file)

    valid_count = len(valid_recipients)
    invalid_count = len(invalid_recipients)

    print("\nCSV Validation Report")
    print("-" * 35)
    print(f"Total records   : {valid_count + invalid_count}")
    print(f"Valid records   : {valid_count}")
    print(f"Invalid records : {invalid_count}")
    print(f"Cleaned CSV     : {clean_file}")
    print(f"Rejected CSV    : {invalid_file}")

    return valid_count, invalid_count
