
import os
import csv
import smtplib

from pathlib import Path
from dotenv import load_dotenv
from email.message import EmailMessage
from datetime import datetime

from utils.csv_handler import process_recipient_csv, read_recipients
from utils.run_manager import (
    create_run_directory,
    copy_original_csv,
    write_campaign_summary,
)

from services.template_service import (
    DEFAULT_SUBJECT,
    DEFAULT_BODY,
    get_personalized_email,
)



# Project paths and environment variables
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

load_dotenv(BASE_DIR / ".env", override=True)


def display_banner() -> None:
    """Display the application welcome screen."""

    print("\n" + "=" * 48)
    print("       PERSONALIZED EMAIL CAMPAIGN")
    print("=" * 48)
    print("       Automate personalized emails")
    print("=" * 48)


def validate_input_file(input_file: Path) -> bool:
    """Check whether the input CSV file is available."""

    print("\nChecking input file...")

    if not input_file.exists():
        print("\nERROR: Recipient CSV file was not found.")
        print(f"Expected location: {input_file}")
        return False

    if not input_file.is_file():
        print("\nERROR: The provided path is not a file.")
        return False

    if input_file.suffix.lower() != ".csv":
        print("\nERROR: Please provide a CSV file.")
        return False

    print("Input CSV file found successfully.")
    return True


def display_campaign_preview(
    total_count: int,
    valid_count: int,
    invalid_count: int
) -> None:
    """Display recipient counts before starting the campaign."""

    print("\n========== CAMPAIGN PREVIEW ==========")
    print(f"Total recipients : {total_count}")
    print(f"Valid recipients : {valid_count}")
    print(f"Rejected         : {invalid_count}")
    print("======================================")

    print("\nOnly validated recipients will receive emails.")


def confirm_campaign() -> bool:
    """Ask the user before sending emails."""

    while True:
        choice = input(
            "\nDo you want to start this campaign? (y/n): "
        ).strip().lower()

        if choice in ("y", "yes"):
            return True

        if choice in ("n", "no"):
            return False

        print("Invalid choice. Please enter y or n.")




def create_email_message(
    recipient_details,
    sender_email,
    subject_template=DEFAULT_SUBJECT,
    body_template=DEFAULT_BODY,
):
    """Create a personalized email message."""

    recipient_email = recipient_details["Email"]

    subject, body = get_personalized_email(
        subject_template,
        body_template,
        recipient_details,
    )

    message = EmailMessage()
    message["From"] = sender_email
    message["To"] = recipient_email
    message["Subject"] = subject
    message.set_content(body)

    return message

def send_email(
    server: smtplib.SMTP_SSL,
    email: EmailMessage
) -> None:
    """Send an email using an existing Gmail SMTP connection."""

    try:
        refused_recipients = server.send_message(email)

        if refused_recipients:
            raise smtplib.SMTPRecipientsRefused(refused_recipients)

        print(f"Email submitted to Gmail: {email['To']}")

    except smtplib.SMTPRecipientsRefused:
        print(f"Recipient rejected: {email['To']}")
        raise

    except smtplib.SMTPServerDisconnected as error:
        print(f"SMTP connection lost: {error}")
        raise

    except smtplib.SMTPException as error:
        print(f"SMTP error: {error}")
        raise

    except OSError as error:
        print(f"Network error: {error}")
        raise


def log_campaign_result(
    log_file: Path,
    recipient_email: str,
    status: str,
    error: str = ""
) -> None:
    """Append an email campaign result to the campaign log."""

    with log_file.open(
        mode="a",
        encoding="utf-8",
        newline=""
    ) as csv_file:

        writer = csv.writer(csv_file)

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            recipient_email,
            status,
            error,
        ])


def record_campaign_result(
    log_file: Path,
    recipient_email: str,
    status: str,
    error: str = ""
) -> None:
    """Log a result without stopping the campaign if logging fails."""

    try:
        log_campaign_result(
            log_file,
            recipient_email,
            status,
            error
        )

    except OSError as log_error:
        print(f"LOGGING ERROR: {recipient_email} | {log_error}")


def display_progress(current: int, total: int) -> None:
    """Display the current campaign progress."""

    print(f"\nProcessing recipient {current}/{total}")


def display_campaign_summary(
    summary: dict,
    run_directory: Path,
    failed_recipients: list
) -> None:
    """Display the final campaign report."""

    print("\n========== CAMPAIGN SUMMARY ==========")

    print(f"Status           : {summary['campaign_status']}")
    print(f"Total records    : {summary['total_records']}")
    print(f"Valid records    : {summary['valid_records']}")
    print(f"Rejected records : {summary['invalid_records']}")
    print(f"Submitted        : {summary['submitted']}")
    print(f"Failed           : {summary['failed']}")
    print(f"Duration         : {summary['duration_seconds']} seconds")

    if failed_recipients:
        print("\nFailed or unconfirmed recipients:")

        for item in failed_recipients:
            print(f"- {item['email']}: {item['error']}")

    print(f"\nCampaign folder: {run_directory}")
    print("\nCampaign execution completed!")
    print("======================================")


def main() -> None:
    """Run the personalized email campaign."""

    display_banner()

    original_csv = DATA_DIR / "recipients.csv"

    # Validate the input file before creating a campaign
    if not validate_input_file(original_csv):
        return

    # Create a new folder for every campaign execution
    run_directory = create_run_directory(BASE_DIR)

    print(f"\nCampaign folder: {run_directory}")

    # Define files for the current campaign
    original_snapshot = run_directory / "original_recipients.csv"
    clean_csv = run_directory / "validated_recipients.csv"
    invalid_csv = run_directory / "rejected_recipients.csv"
    campaign_log = run_directory / "email_delivery_log.csv"

    start_time = datetime.now()

    successful_recipients = []
    failed_recipients = []
    recipients = []

    summary = {
        "campaign_status": "INITIALIZING",
        "started_at": start_time.isoformat(),
        "completed_at": None,
        "input_file": original_csv.name,
        "run_directory": run_directory.name,
        "total_records": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "submitted": 0,
        "failed": 0,
        "error": None,
    }

    try:

        # Initialize the campaign log
        with campaign_log.open(
            mode="w",
            encoding="utf-8",
            newline=""
        ) as csv_file:

            writer = csv.writer(csv_file)
            writer.writerow([
                "Timestamp",
                "Email",
                "Status",
                "Error"
            ])

        # Keep a copy of the original recipient file
        copy_original_csv(original_csv, run_directory)

        print("\nOriginal CSV copied successfully.")

        # Validate and clean recipient records
        valid_count, invalid_count = process_recipient_csv(
            input_file=original_snapshot,
            clean_file=clean_csv,
            invalid_file=invalid_csv,
        )

        summary["valid_records"] = valid_count
        summary["invalid_records"] = invalid_count
        summary["total_records"] = valid_count + invalid_count

        # Stop if no valid recipients are found
        if valid_count == 0:

            summary["campaign_status"] = "NO_VALID_RECIPIENTS"

            print("\nNo valid recipients found. Campaign stopped.")

        else:

            # Read recipients from the validated CSV
            recipients = read_recipients(clean_csv)

            # Show the campaign preview
            display_campaign_preview(
                total_count=summary["total_records"],
                valid_count=valid_count,
                invalid_count=invalid_count,
            )

            # Ask for confirmation before sending
            if not confirm_campaign():

                summary["campaign_status"] = "CANCELLED"

                print("\nCampaign cancelled by user.")

            else:

                # Load Gmail credentials
                sender_email = os.getenv(
                    "GMAIL_ADDRESS", ""
                ).strip()

                gmail_password = (
                    os.getenv("GMAIL_APP_PASSWORD", "")
                    .replace(" ", "")
                    .strip()
                )

                if not sender_email or not gmail_password:
                    raise ValueError(
                        "Gmail credentials are missing. "
                        "Check your .env file."
                    )

                print("\n========== CAMPAIGN STARTED ==========\n")

                try:

                    # Establish one SMTP connection
                    with smtplib.SMTP_SSL(
                        "smtp.gmail.com",
                        465,
                        timeout=20
                    ) as server:

                        # Authenticate with Gmail
                        server.login(sender_email, gmail_password)

                        # Send emails to validated recipients
                        for index, recipient in enumerate(
                            recipients,
                            start=1
                        ):

                            recipient_email = (
                                recipient.get("Email", "").strip()
                                or "Unknown"
                            )

                            display_progress(index, len(recipients))

                            try:

                                email_message = create_email_message(
                                    recipient,
                                    sender_email
                                )

                                send_email(server, email_message)

                                successful_recipients.append(
                                    recipient_email
                                )

                                record_campaign_result(
                                    campaign_log,
                                    recipient_email,
                                    status="SUBMITTED"
                                )

                            except smtplib.SMTPServerDisconnected as error:

                                failed_recipients.append({
                                    "email": recipient_email,
                                    "error": (
                                        "Delivery outcome uncertain: "
                                        f"{error}"
                                    )
                                })

                                record_campaign_result(
                                    campaign_log,
                                    recipient_email,
                                    status="UNKNOWN",
                                    error=str(error)
                                )

                                # Remaining recipients were not attempted
                                for remaining in recipients[index:]:

                                    remaining_email = (
                                        remaining.get("Email", "").strip()
                                        or "Unknown"
                                    )

                                    failed_recipients.append({
                                        "email": remaining_email,
                                        "error": (
                                            "Not attempted: "
                                            "SMTP connection lost"
                                        )
                                    })

                                    record_campaign_result(
                                        campaign_log,
                                        remaining_email,
                                        status="NOT_ATTEMPTED",
                                        error="SMTP connection lost"
                                    )

                                summary["campaign_status"] = (
                                    "CONNECTION_FAILED"
                                )
                                summary["error"] = str(error)

                                break

                            except OSError as error:

                                failed_recipients.append({
                                    "email": recipient_email,
                                    "error": (
                                        "Delivery outcome uncertain: "
                                        f"{error}"
                                    )
                                })

                                record_campaign_result(
                                    campaign_log,
                                    recipient_email,
                                    status="UNKNOWN",
                                    error=str(error)
                                )

                                for remaining in recipients[index:]:

                                    remaining_email = (
                                        remaining.get("Email", "").strip()
                                        or "Unknown"
                                    )

                                    failed_recipients.append({
                                        "email": remaining_email,
                                        "error": (
                                            "Not attempted: "
                                            "network connection lost"
                                        )
                                    })

                                    record_campaign_result(
                                        campaign_log,
                                        remaining_email,
                                        status="NOT_ATTEMPTED",
                                        error="Network connection lost"
                                    )

                                summary["campaign_status"] = (
                                    "CONNECTION_FAILED"
                                )
                                summary["error"] = str(error)

                                break

                            except smtplib.SMTPException as error:

                                failed_recipients.append({
                                    "email": recipient_email,
                                    "error": str(error)
                                })

                                print(
                                    f"FAILED: {recipient_email} | {error}"
                                )

                                record_campaign_result(
                                    campaign_log,
                                    recipient_email,
                                    status="FAILED",
                                    error=str(error)
                                )

                            except Exception as error:

                                failed_recipients.append({
                                    "email": recipient_email,
                                    "error": str(error)
                                })

                                print(
                                    f"FAILED: {recipient_email} | {error}"
                                )

                                record_campaign_result(
                                    campaign_log,
                                    recipient_email,
                                    status="FAILED",
                                    error=str(error)
                                )

                except smtplib.SMTPAuthenticationError as error:

                    summary["campaign_status"] = (
                        "AUTHENTICATION_FAILED"
                    )
                    summary["error"] = str(error)

                    print(
                        "\nGmail authentication failed. "
                        "Check your credentials."
                    )

                    # No recipients were attempted if login failed
                    for recipient in recipients:

                        recipient_email = (
                            recipient.get("Email", "").strip()
                            or "Unknown"
                        )

                        failed_recipients.append({
                            "email": recipient_email,
                            "error": "Not attempted: authentication failed"
                        })

                        record_campaign_result(
                            campaign_log,
                            recipient_email,
                            status="NOT_ATTEMPTED",
                            error="Gmail authentication failed"
                        )

                except (smtplib.SMTPException, OSError) as error:

                    summary["campaign_status"] = "CONNECTION_FAILED"
                    summary["error"] = str(error)

                    print(f"\nSMTP connection failed: {error}")

                    # Mark recipients not processed as not attempted
                    processed = (
                        len(successful_recipients)
                        + len(failed_recipients)
                    )

                    for recipient in recipients[processed:]:

                        recipient_email = (
                            recipient.get("Email", "").strip()
                            or "Unknown"
                        )

                        failed_recipients.append({
                            "email": recipient_email,
                            "error": "SMTP connection unavailable"
                        })

                        record_campaign_result(
                            campaign_log,
                            recipient_email,
                            status="NOT_ATTEMPTED",
                            error="SMTP connection unavailable"
                        )

                # Determine the final campaign status
                if summary["campaign_status"] in [
                    "AUTHENTICATION_FAILED",
                    "CONNECTION_FAILED"
                ]:
                    pass

                elif not failed_recipients:
                    summary["campaign_status"] = "COMPLETED"

                elif successful_recipients:
                    summary["campaign_status"] = (
                        "COMPLETED_WITH_ERRORS"
                    )

                else:
                    summary["campaign_status"] = "FAILED"

    except Exception as error:

        summary["campaign_status"] = "ERROR"
        summary["error"] = str(error)

        print(
            f"\nCAMPAIGN ERROR: {type(error).__name__}: {error}"
        )

    finally:

        # Update final campaign statistics
        summary["submitted"] = len(successful_recipients)
        summary["failed"] = len(failed_recipients)

        completed_time = datetime.now()

        summary["completed_at"] = completed_time.isoformat()

        summary["duration_seconds"] = round(
            (completed_time - start_time).total_seconds(),
            2
        )

        # Save the campaign summary
        try:

            summary_file = write_campaign_summary(
                summary,
                run_directory
            )

            print(f"\nCampaign summary saved: {summary_file}")

        except OSError as error:

            print(f"Could not save campaign summary: {error}")

        # Display the final campaign report
        display_campaign_summary(
            summary,
            run_directory,
            failed_recipients
        )


if __name__ == "__main__":
    main()
