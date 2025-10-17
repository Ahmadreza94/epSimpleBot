#!/usr/bin/env python3
"""
Telegram Admin Bot Multi-Child System
A simple Python implementation for managing multiple child bots
"""

import asyncio
import logging
import signal
import sys
import os
from aiohttp import web
from config import ADMIN_BOT_TOKEN, ADMIN_TELEGRAM_ID, MASTER_KEY, DB_PATH
from database import Database
from crypto import Crypto
from filters import FilterManager
from admin_bot import AdminBot

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BotManager:
    def __init__(self):
        self.db = Database(DB_PATH)
        self.crypto = Crypto(MASTER_KEY)
        self.filter_manager = FilterManager(self.db)
        self.admin_bot = None
        self.running = False
        self.app = None
        self.webhook_url = os.getenv('WEBHOOK_URL', 'http://localhost:8080/webhook')
        self.webhook_port = int(os.getenv('WEBHOOK_PORT', '8080'))
    
    async def start(self):
        """Start the bot manager with optimized polling"""
        try:
            logger.info("Starting Telegram Admin Bot Multi-Child System with optimized polling...")
            
            # Initialize admin bot
            self.admin_bot = AdminBot(
                ADMIN_BOT_TOKEN, 
                ADMIN_TELEGRAM_ID, 
                self.db, 
                self.crypto, 
                self.filter_manager
            )
            
            # Start admin bot with optimized polling
            await self.admin_bot.start_optimized()
            
            self.running = True
            logger.info("🚀 Telegram Admin Bot Multi-Child System is running!")
            logger.info(f"Admin ID: {ADMIN_TELEGRAM_ID}")
            logger.info(f"Database: {DB_PATH}")
            logger.info("Send /start to the admin bot to begin managing child bots.")
            
            # Keep running
            while self.running:
                await asyncio.sleep(1)
        
        except Exception as e:
            logger.error(f"Failed to start application: {e}")
            raise
    
    async def webhook_handler(self, request):
        """Handle webhook requests"""
        try:
            data = await request.json()
            logger.info(f"Webhook received: {data}")
            
            # Process update through admin bot
            if self.admin_bot and self.admin_bot.application:
                await self.admin_bot.application.process_update(data)
            
            return web.Response(text="OK")
        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return web.Response(text="Error", status=500)
    
    async def stop(self):
        """Stop the bot manager"""
        logger.info("Shutting down...")
        self.running = False
        
        if self.admin_bot:
            await self.admin_bot.stop()
        
        logger.info("Shutdown completed")
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down...")
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

async def main():
    """Main function"""
    bot_manager = BotManager()
    bot_manager.setup_signal_handlers()
    
    try:
        await bot_manager.start()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        await bot_manager.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Application failed: {e}")
        sys.exit(1)



