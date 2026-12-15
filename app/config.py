import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    AI_API_KEY = os.getenv("AI_API_KEY")
    CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    DATABASE_URL = os.getenv("DATABASE_URL")
    WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
