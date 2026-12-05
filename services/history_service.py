import csv
import json

from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def get_campaign_history() -> list[dict[str, Any]]:
    """Return all saved campaign summaries, newest first."""

    campaigns = []

    if not DATA_DIR.exists():
        return campaigns

    for campaign_dir in DATA_DIR.glob("campaign_*"):

        if not campaign_dir.is_dir():
            continue

        summary_file = campaign_dir / "campaign_summary.json"

        if not summary_file.exists():
            continue

        try:
            with summary_file.open(
                mode="r",
                encoding="utf-8",
            ) as file:
                summary = json.load(file)

            summary["campaign_directory"] = campaign_dir
            campaigns.append(summary)

        except (OSError, json.JSONDecodeError):
            continue

    campaigns.sort(
        key=lambda campaign: campaign["campaign_directory"].stat().st_mtime,
        reverse=True,
    )

    return campaigns


def get_campaign_log(campaign_dir: Path) -> list[dict[str, str]]:
    """Read the delivery log for a selected campaign."""

    log_file = campaign_dir / "email_delivery_log.csv"

    if not log_file.exists():
        return []

    with log_file.open(
        mode="r",
        encoding="utf-8",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def get_campaign_file(
    campaign_dir: Path,
    filename: str,
) -> Path | None:
    """Return a campaign report path if it exists."""

    file_path = campaign_dir / filename

    if file_path.exists() and file_path.is_file():
        return file_path

    return None
