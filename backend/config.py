import os
from dotenv import load_dotenv

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_root, ".env"))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", os.getenv("OPENAI_MODE", "gpt-4o-mini"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/app.db")
WORKSPACE_DIR = os.getenv("WORKSPACE_DIR", "workspace")