
import csv
import os
import smtplib

from datetime import datetime
from pathlib import Path
from typing import Callable, Any

from dotenv import load_dotenv

from utils.csv_handler import process_recipient_csv, read_recipients
from utils.run_manager import (
    create_run_directory,
    write_campaign_summary,
)

# Reuse the email functions already present in main.py.
from main import (
    create_email_message,
    send_email,
    record_campaign_result,
)

from services.template_service import (
    DEFAULT_SUBJECT,
    DEFAULT_BODY,
)

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)


def prepare_campaign(
    uploaded_file_name: str,
    uploaded_file_bytes: bytes,
) -> dict[str, Any]:
    """Save and validate an uploaded CSV for a new campaign."""

    run_directory = create_run_directory(BASE_DIR)

    original_csv = run_directory / "original_recipients.csv"
    clean_csv = run_directory / "validated_recipients.csv"
    invalid_csv = run_directory / "rejected_recipients.csv"
    campaign_log = run_directory / "email_delivery_log.csv"

    # Preserve the uploaded CSV in the campaign directory.
    original_csv.write_bytes(uploaded_file_bytes)

    # Validate the uploaded CSV using the existing backend.
    valid_count, invalid_count = process_recipient_csv(
        input_file=original_csv,
        clean_file=clean_csv,
        invalid_file=invalid_csv,
    )

    recipients = read_recipients(clean_csv) if valid_count else []

    # Initialize the delivery log.
    with campaign_log.open(
        mode="w",
        encoding="utf-8",
        newline="",
    ) as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["Timestamp", "Email", "Status", "Error"])

    return {
        "run_directory": run_directory,
        "original_csv": original_csv,
        "clean_csv": clean_csv,
        "invalid_csv": invalid_csv,
        "campaign_log": campaign_log,
        "recipients": recipients,
        "total_records": valid_count + invalid_count,
        "valid_records": valid_count,
        "invalid_records": invalid_count,
        "input_file": uploaded_file_name,
    }


def execute_campaign(
    campaign: dict[str, Any],
    progress_callback: Callable[[int, int, str, str], None] | None = None,
    subject_template: str = DEFAULT_SUBJECT,
    body_template: str = DEFAULT_BODY,
) -> dict[str, Any]:
    """Send campaign emails and report progress to the UI."""

    start_time = datetime.now()

    recipients = campaign["recipients"]
    total = len(recipients)

    successful_recipients = []
    failed_recipients = []

    summary = {
        "campaign_status": "INITIALIZING",
        "started_at": start_time.isoformat(),
        "completed_at": None,
        "input_file": campaign["input_file"],
        "run_directory": campaign["run_directory"].name,
        "total_records": campaign["total_records"],
        "valid_records": campaign["valid_records"],
        "invalid_records": campaign["invalid_records"],
        "submitted": 0,
        "failed": 0,
        "error": None,
    }

    sender_email = os.getenv("GMAIL_ADDRESS", "").strip()
    gmail_password = (
        os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    )

    if not sender_email or not gmail_password:
        raise ValueError(
            "Gmail credentials are missing. Check your .env file."
        )

    try:
        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=20,
        ) as server:

            server.login(sender_email, gmail_password)

            for index, recipient in enumerate(recipients, start=1):
                recipient_email = (
                    recipient.get("Email", "").strip() or "Unknown"
                )

                try:
                    # Create email using the selected template.
                    message = create_email_message(
                        recipient,
                        sender_email,
                        subject_template,
                        body_template,
                    )

                    send_email(server, message)

                    successful_recipients.append(recipient_email)

                    record_campaign_result(
                        campaign["campaign_log"],
                        recipient_email,
                        status="SUBMITTED",
                    )

                    status = "SUBMITTED"

                except (smtplib.SMTPServerDisconnected, OSError) as error:
                    # Delivery may have an uncertain outcome.
                    failed_recipients.append({
                        "email": recipient_email,
                        "error": f"Delivery outcome uncertain: {error}",
                    })

                    record_campaign_result(
                        campaign["campaign_log"],
                        recipient_email,
                        status="UNKNOWN",
                        error=str(error),
                    )

                    summary["campaign_status"] = "CONNECTION_FAILED"
                    summary["error"] = str(error)

                    if progress_callback:
                        progress_callback(
                            index, total, recipient_email, "UNKNOWN"
                        )

                    # Remaining recipients were not attempted.
                    for remaining_index, remaining in enumerate(
                        recipients[index:],
                        start=index + 1,
                    ):
                        remaining_email = (
                            remaining.get("Email", "").strip() or "Unknown"
                        )

                        failed_recipients.append({
                            "email": remaining_email,
                            "error": "Not attempted: connection lost",
                        })

                        record_campaign_result(
                            campaign["campaign_log"],
                            remaining_email,
                            status="NOT_ATTEMPTED",
                            error="Connection lost",
                        )

                        if progress_callback:
                            progress_callback(
                                remaining_index,
                                total,
                                remaining_email,
                                "NOT_ATTEMPTED",
                            )

                    break

                except smtplib.SMTPException as error:
                    failed_recipients.append({
                        "email": recipient_email,
                        "error": str(error),
                    })

                    record_campaign_result(
                        campaign["campaign_log"],
                        recipient_email,
                        status="FAILED",
                        error=str(error),
                    )

                    status = "FAILED"

                if progress_callback:
                    progress_callback(
                        index, total, recipient_email, status
                    )

    except smtplib.SMTPAuthenticationError as error:
        summary["campaign_status"] = "AUTHENTICATION_FAILED"
        summary["error"] = str(error)

        # Login failed before any recipient was processed.
        if not successful_recipients and not failed_recipients:
            for index, recipient in enumerate(recipients, start=1):
                email = recipient.get("Email", "").strip() or "Unknown"

                failed_recipients.append({
                    "email": email,
                    "error": "Not attempted: Gmail authentication failed",
                })

                record_campaign_result(
                    campaign["campaign_log"],
                    email,
                    status="NOT_ATTEMPTED",
                    error="Gmail authentication failed",
                )

                if progress_callback:
                    progress_callback(index, total, email, "NOT_ATTEMPTED")

    except (smtplib.SMTPException, OSError) as error:
        summary["campaign_status"] = "CONNECTION_FAILED"
        summary["error"] = str(error)

        # Connection could fail before the loop begins.
        processed = len(successful_recipients) + len(failed_recipients)

        for index, recipient in enumerate(
            recipients[processed:],
            start=processed + 1,
        ):
            email = recipient.get("Email", "").strip() or "Unknown"

            failed_recipients.append({
                "email": email,
                "error": "Not attempted: SMTP connection unavailable",
            })

            record_campaign_result(
                campaign["campaign_log"],
                email,
                status="NOT_ATTEMPTED",
                error="SMTP connection unavailable",
            )

            if progress_callback:
                progress_callback(index, total, email, "NOT_ATTEMPTED")

    # Determine the final campaign status.
    if summary["campaign_status"] not in [
        "AUTHENTICATION_FAILED",
        "CONNECTION_FAILED",
    ]:
        if not failed_recipients:
            summary["campaign_status"] = "COMPLETED"
        elif successful_recipients:
            summary["campaign_status"] = "COMPLETED_WITH_ERRORS"
        else:
            summary["campaign_status"] = "FAILED"

    summary["submitted"] = len(successful_recipients)
    summary["failed"] = len(failed_recipients)

    completed_time = datetime.now()
    summary["completed_at"] = completed_time.isoformat()
    summary["duration_seconds"] = round(
        (completed_time - start_time).total_seconds(),
        2,
    )

    summary_file = campaign["run_directory"] / "campaign_summary.json"

    write_campaign_summary(summary, campaign["run_directory"])

    return {
        "summary": summary,
        "summary_file": summary_file,
        "successful_recipients": successful_recipients,
        "failed_recipients": failed_recipients,
        "campaign_log": campaign["campaign_log"],
    }
