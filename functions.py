#Contains all the reusable functions and variables for the project
import subprocess
import sys
from pathlib import Path

# Name says all I guess
BASE_PATH = Path(__file__).resolve().parent

OUTPUT_PATH_CLEANED = BASE_PATH / "Cleaned datasets"

RAW_DATASET_PATH = BASE_PATH / "Raw datasets"

MODEL_PATH = BASE_PATH / "ML models"

def run_next(script_path: Path) -> None:
    if input("Run next step? (Y/N) ").strip().lower() in ("y", "yes"):
        subprocess.run([sys.executable, str(script_path)], check=True)