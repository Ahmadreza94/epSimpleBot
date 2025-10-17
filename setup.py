#!/usr/bin/env python3
"""
Setup script for Telegram Admin Bot Multi-Child System
"""

import os
import secrets
from crypto import Crypto

def main():
    print("Setting up Telegram Admin Bot Multi-Child System...\n")
    
    # Check if .env already exists
    if os.path.exists('.env'):
        print("WARNING: .env file already exists. Skipping creation.")
    else:
        # Generate master key
        master_key = Crypto.generate_master_key()
        
        # Create .env file
        env_content = f"""# Admin Bot Configuration
ADMIN_BOT_TOKEN=your_admin_bot_token_here
ADMIN_TELEGRAM_ID=your_telegram_user_id_here

# Encryption key for storing child bot tokens (32 bytes hex)
MASTER_KEY={master_key}

# Database file path (optional, defaults to data/multibot.db)
DB_PATH=data/multibot.db
"""
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("SUCCESS: Created .env file with generated master key")
    
    # Create data directory
    os.makedirs('data', exist_ok=True)
    print("SUCCESS: Created data directory")
    
    print("\nNext steps:")
    print("1. Edit .env file and add your ADMIN_BOT_TOKEN and ADMIN_TELEGRAM_ID")
    print("2. Run: pip install -r requirements.txt")
    print("3. Run: python main.py")
    print("\nTo get your Telegram User ID, message @userinfobot on Telegram")
    print("To create a bot token, message @BotFather on Telegram")

if __name__ == "__main__":
    main()
