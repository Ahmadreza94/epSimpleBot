#!/usr/bin/env python3
"""
Simple run script for the Telegram Admin Bot Multi-Child System
"""

import subprocess
import sys
import os

def main():
    print("🚀 Starting Telegram Admin Bot Multi-Child System...")
    
    # Check if .env exists
    if not os.path.exists('.env'):
        print("❌ .env file not found. Please run 'python setup.py' first.")
        sys.exit(1)
    
    # Check if requirements are installed
    try:
        import telegram
        import cryptography
        import dotenv
    except ImportError:
        print("❌ Required packages not installed. Please run 'pip install -r requirements.txt' first.")
        sys.exit(1)
    
    # Run the main application
    try:
        subprocess.run([sys.executable, 'main.py'], check=True)
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"❌ Application failed with exit code {e.returncode}")
        sys.exit(1)

if __name__ == "__main__":
    main()



