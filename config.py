import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Telegram Bot Token
BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Admin Telegram ID (for restricted commands)
# Ensure it's an integer
try:
    ADMIN_ID = int(os.getenv("ADMIN_ID"))
except (TypeError, ValueError):
    ADMIN_ID = None

# Admin Username (for contact)
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "@YourAdminUsername")

# Database file path
# Database file path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "bloodlink.db")

# Default Language
DEFAULT_LANG = "ar"

# Broadcast Channel (Optional)
CHANNEL_ID = os.getenv("CHANNEL_ID")
