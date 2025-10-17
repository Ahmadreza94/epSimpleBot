import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
ADMIN_BOT_TOKEN = os.getenv('ADMIN_BOT_TOKEN')
ADMIN_TELEGRAM_ID = int(os.getenv('ADMIN_TELEGRAM_ID', '0'))
MASTER_KEY = os.getenv('MASTER_KEY', 'your_32_byte_encryption_key_here')
DB_PATH = os.getenv('DB_PATH', 'data/multibot.db')

# Validate required environment variables
if not ADMIN_BOT_TOKEN:
    raise ValueError("ADMIN_BOT_TOKEN environment variable is required")
if ADMIN_TELEGRAM_ID == 0:
    raise ValueError("ADMIN_TELEGRAM_ID environment variable is required")
if len(MASTER_KEY) != 32:
    raise ValueError("MASTER_KEY must be exactly 32 bytes")



