from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = PROJECT_DIR / "idol.db"
PROFILES_DIR = DATA_DIR / "profiles"
