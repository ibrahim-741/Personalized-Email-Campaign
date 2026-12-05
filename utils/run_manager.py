import json
import shutil

from datetime import datetime
from pathlib import Path
from typing import Any


def create_run_directory(base_dir: Path) -> Path:
    """Create a unique folder for each campaign execution."""

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S-%f"
    )

    run_directory = (
        base_dir / "data" / f"campaign_{timestamp}"
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=False
    )

    return run_directory


def copy_original_csv(
    source_file: Path,
    run_directory: Path
) -> Path:
    """Copy the original recipient CSV into the campaign folder."""

    destination = run_directory / "original_recipients.csv"

    shutil.copy2(source_file, destination)

    return destination


def write_campaign_summary(
    summary: dict[str, Any],
    run_directory: Path
) -> Path:
    """Save campaign statistics as a JSON file."""

    summary_file = run_directory / "campaign_summary.json"

    with summary_file.open(
        mode="w",
        encoding="utf-8"
    ) as json_file:

        json.dump(
            summary,
            json_file,
            indent=4
        )

    return summary_file
