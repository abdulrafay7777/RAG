import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    # API Keys
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    
    # Local Storage Paths
    DB_PATH: str = "./data/chroma_db"
    CHECKPOINT_DB_PATH: str = "./data/checkpoints.db"
    
    # Crawling Targets
    TARGET_URL: str = "https://netsoltech.com/"

settings = Settings()