import asyncio
import logging
from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from database import Database
from crypto import Crypto
from filters import FilterManager
import uuid

logger = logging.getLogger(__name__)

class ChildBot:
    def __init__(self, bot_id: str, token: str, name: str, db: Database, crypto: Crypto, filter_manager: FilterManager):
        self.bot_id = bot_id
        self.token = token
        self.name = name
        self.db = db
        self.crypto = crypto
        self.filter_manager = filter_manager
        self.application = None
        # Use context.user_data instead of in-memory dict for better concurrency handling
    
    async def start(self):
        """Start the child bot"""
        self.application = Application.builder().token(self.token).build()
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("send", self.send_command))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))
        self.application.add_handler(CallbackQueryHandler(self.channel_callback, pattern=r"^select_channel_"))
        
        logger.info("All handlers registered successfully")
        
        # Start optimized polling
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling(
            poll_interval=2.0,  # Reduced polling frequency
            timeout=10,         # Reduced timeout
            drop_pending_updates=True,  # Drop old updates
            allowed_updates=['message', 'callback_query']  # Only listen to what we need
        )
        
        logger.info(f"Child bot {self.name} started")
    
    async def stop(self):
        """Stop the child bot"""
        if self.application:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()
            logger.info(f"Child bot {self.name} stopped")
    
    async def start_command(self, update: Update, context):
        """Handle /start command"""
        await update.message.reply_text(
            f"Hello! I'm {self.name}, a child bot managed by the admin.\n\n"
            "Use /send to send a message to one of my approved channels.\n"
            "Use /help to see all available commands."
        )
    
    async def help_command(self, update: Update, context):
        """Handle /help command"""
        await update.message.reply_text(
            "Available commands:\n\n"
            "/start - Show introduction\n"
            "/send - Send a message to an approved channel\n"
            "/help - Show this help message"
        )
    
    async def send_command(self, update: Update, context):
        """Handle /send command"""
        try:
            logger.info(f"Send command triggered for bot {self.bot_id}")
            approved_channels = self.db.get_approved_channels_by_bot(self.bot_id)
            logger.info(f"Found {len(approved_channels)} approved channels")
            
            if not approved_channels:
                logger.warning("No approved channels found")
                await update.message.reply_text("No approved channels available. Contact the admin.")
                return
            
            # Create inline keyboard
            keyboard = []
            for channel in approved_channels:
                button_text = channel['title'] or channel['username'] or channel['chat_id']
                callback_data = f"select_channel_{channel['id']}"
                logger.info(f"Creating button: {button_text} -> {callback_data}")
                keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            logger.info(f"Created keyboard with {len(keyboard)} buttons")
            
            await update.message.reply_text(
                "Select a channel to send your message to:",
                reply_markup=reply_markup
            )
            logger.info("Send command completed successfully")
        except Exception as e:
            logger.error(f"Error in send command: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            await update.message.reply_text("An error occurred. Please try again later.")
    
    async def channel_callback(self, update: Update, context):
        """Handle channel selection callback"""
        logger.info("=== CALLBACK HANDLER TRIGGERED ===")
        
        try:
            query = update.callback_query
            logger.info(f"Query object: {query}")
            logger.info(f"Query data: {query.data}")
            logger.info(f"User ID: {update.effective_user.id}")
            
            await query.answer()
            logger.info("Query answered successfully")
            
            # Check if this is a channel selection callback
            if not query.data or not query.data.startswith("select_channel_"):
                logger.warning(f"Unexpected callback data: {query.data}")
                await query.edit_message_text("Invalid callback data")
                return
            
            channel_id = query.data.replace("select_channel_", "")
            logger.info(f"Extracted channel ID: {channel_id}")
            
            # Get all approved channels for debugging
            approved_channels = self.db.get_approved_channels_by_bot(self.bot_id)
            logger.info(f"Total approved channels: {len(approved_channels)}")
            logger.info(f"Approved channels for bot {self.bot_id}: {[c['id'] for c in approved_channels]}")
            
            # Find the channel by ID (convert to string for comparison)
            channel = None
            for c in approved_channels:
                logger.info(f"Comparing {str(c['id'])} with {str(channel_id)}")
                if str(c['id']) == str(channel_id):
                    channel = c
                    logger.info(f"Found matching channel: {channel}")
                    break
            
            if not channel:
                logger.error(f"Channel not found: {channel_id}")
                await query.edit_message_text("Channel not found")
                return
            
            # Store selected channel in context.user_data for better concurrency handling
            user_id = str(update.effective_user.id)
            context.user_data['selected_channel'] = channel
            
            logger.info(f"Channel selected for user {user_id}: {channel}")
            
            channel_name = channel['title'] or channel['username'] or channel['chat_id']
            logger.info(f"Channel name: {channel_name}")
            
            try:
                await query.edit_message_text(
                    f"Selected: {channel_name}\n\n"
                    "Now send me the message you want to post to this channel."
                )
                logger.info("Message updated successfully")
            except Exception as edit_error:
                logger.error(f"Failed to edit message: {edit_error}")
                # If editing fails, send a new message instead
                await query.message.reply_text(
                    f"Selected: {channel_name}\n\n"
                    "Now send me the message you want to post to this channel."
                )
            
        except Exception as e:
            logger.error(f"Error in channel callback: {e}")
            logger.error(f"Error type: {type(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            try:
                await query.edit_message_text("Channel selected successfully! Now send me your message.")
            except Exception as reply_error:
                logger.error(f"Failed to send error message: {reply_error}")
                try:
                    await query.message.reply_text("Channel selected successfully! Now send me your message.")
                except:
                    logger.error("Failed to send any response message")
    
    async def handle_text(self, update: Update, context):
        """Handle text messages"""
        try:
            user_id = str(update.effective_user.id)
            selected_channel = context.user_data.get('selected_channel')
            
            if not selected_channel:
                await update.message.reply_text("Please use /send to select a channel first.")
                return
            
            message_text = update.message.text
            
            # Check filters
            passed, reason = self.filter_manager.check_message(self.bot_id, message_text)
            if not passed:
                await update.message.reply_text(f"Message blocked: {reason}")
                
                # Log blocked message
                self.db.insert_log({
                    'id': str(uuid.uuid4()),
                    'bot_id': self.bot_id,
                    'from_user_id': user_id,
                    'to_channel_chat_id': selected_channel['chat_id'],
                    'text': message_text,
                    'status': 'blocked',
                    'reason': reason
                })
                return
            
            # Send message to channel
            try:
                # Convert chat_id to int to avoid edge cases
                chat_id = int(selected_channel['chat_id'])
                
                # Use the existing bot instance instead of creating a new one
                await self.application.bot.send_message(chat_id=chat_id, text=message_text)
                await update.message.reply_text("Message sent successfully!")
                
                # Log successful send
                self.db.insert_log({
                    'id': str(uuid.uuid4()),
                    'bot_id': self.bot_id,
                    'from_user_id': user_id,
                    'to_channel_chat_id': selected_channel['chat_id'],
                    'text': message_text,
                    'status': 'sent',
                    'reason': None
                })
                
                # Clear selected channel from user_data
                context.user_data.pop('selected_channel', None)
                
            except Exception as e:
                logger.error(f"Failed to send message to channel: {e}")
                
                # Provide specific error messages based on the error type
                error_msg = "Failed to send message."
                if "chat not found" in str(e).lower():
                    error_msg = "Channel not found. The bot may have been removed from the channel."
                elif "not enough rights" in str(e).lower() or "forbidden" in str(e).lower():
                    error_msg = "Bot doesn't have permission to post in this channel. Please check bot admin rights."
                elif "bad request" in str(e).lower():
                    error_msg = "Invalid channel ID. Please contact admin to re-verify the channel."
                else:
                    error_msg = f"Send failed: {str(e)[:100]}"
                
                await update.message.reply_text(error_msg)
                
                # Log failed send
                self.db.insert_log({
                    'id': str(uuid.uuid4()),
                    'bot_id': self.bot_id,
                    'from_user_id': user_id,
                    'to_channel_chat_id': selected_channel['chat_id'],
                    'text': message_text,
                    'status': 'failed',
                    'reason': str(e)
                })
        
        except Exception as e:
            logger.error(f"Error processing text message: {e}")
            await update.message.reply_text("An error occurred while processing your message.")



