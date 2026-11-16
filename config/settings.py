"""Configuration centrale (variables d'environnement)."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_DIR = BASE_DIR / "src" / "catalog"
OUTPUT_DIR = BASE_DIR / "outputs"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))
