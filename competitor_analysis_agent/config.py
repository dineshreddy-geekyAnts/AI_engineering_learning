import os
from pathlib import Path
from dotenv import load_dotenv

# Path resolution
CURRENT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = CURRENT_DIR.parent

# Load environment variables in order of priority:
# 1. Local competitor_analysis_agent/.env
# 2. Workspace root .env
# 3. notebooks/LangChain/.env
load_dotenv(dotenv_path=CURRENT_DIR / ".env")
load_dotenv(dotenv_path=WORKSPACE_ROOT / ".env")

curriculum_env = WORKSPACE_ROOT / "notebooks" / "LangChain" / ".env"
if curriculum_env.exists():
    load_dotenv(dotenv_path=curriculum_env)


class Config:
    """Configuration settings for the Competitor Analysis Agent."""
    
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    GOOGLE_LLM_MODEL = os.getenv("GOOGLE_LLM_MODEL", "models/gemini-2.5-flash")
    
    DATA_DIR = CURRENT_DIR / "data"
    REPORTS_DIR = CURRENT_DIR / "reports"
    
    # Ensure directories exist
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def validate(cls):
        """Validate that the necessary API credentials are present."""
        if not cls.GOOGLE_API_KEY:
            raise ValueError(
                "GOOGLE_API_KEY is not set. Please provide it in a .env file or your shell environment.\n"
                "You can create a .env file in competitor_analysis_agent/ with:\n"
                "GOOGLE_API_KEY=your_key_here"
            )
