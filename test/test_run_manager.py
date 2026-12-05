from pathlib import Path

from utils.run_manager import create_run_directory


BASE_DIR = Path(__file__).resolve().parent

run_directory = create_run_directory(BASE_DIR)

print(f"New campaign directory: {run_directory}")