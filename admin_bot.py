import asyncio
import logging
import uuid
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, ContextTypes
from database import Database
from crypto import Crypto
from filters import FilterManager
from child_bot import ChildBot

logger = logging.getLogger(__name__)

class AdminBot:
    def __init__(self, token: str, admin_id: int, db: Database, crypto: Crypto, filter_manager: FilterManager):
        self.token = token
        self.admin_id = admin_id
        self.db = db
        self.crypto = crypto
        self.filter_manager = filter_manager
        self.child_bots = {}  # Store running child bots
        self.application = None
    
    async def start(self):
        """Start the admin bot with polling"""
        self.application = Application.builder().token(self.token).build()
        
        # Add handlers
        self._add_handlers()
        
        # Start polling
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        
        # Load existing child bots
        await self.load_child_bots()
        
        logger.info("Admin bot started with polling")
    
    async def start_webhook(self, webhook_url: str):
        """Start the admin bot with webhook"""
        self.application = Application.builder().token(self.token).build()
        
        # Add handlers
        self._add_handlers()
        
        # Start webhook
        await self.application.initialize()
        await self.application.start()
        await self.application.bot.set_webhook(url=webhook_url)
        
        # Load existing child bots
        await self.load_child_bots()
        
        logger.info(f"Admin bot started with webhook: {webhook_url}")
    
    async def start_optimized(self):
        """Start the admin bot with optimized polling"""
        self.application = Application.builder().token(self.token).build()
        
        # Add handlers
        self._add_handlers()
        
        # Start with optimized polling settings
        await self.application.initialize()
        await self.application.start()
        
        # Configure polling with longer intervals and better error handling
        await self.application.updater.start_polling(
            poll_interval=2.0,  # Reduced from default 1.0
            timeout=10,         # Reduced timeout
            drop_pending_updates=True,  # Drop old updates
            allowed_updates=['message', 'callback_query']  # Only listen to what we need
        )
        
        # Load existing child bots
        await self.load_child_bots()
        
        logger.info("Admin bot started with optimized polling")
    
    def _add_handlers(self):
        """Add all command handlers"""
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("addbot", self.addbot_command))
        self.application.add_handler(CommandHandler("listbots", self.listbots_command))
        self.application.add_handler(CommandHandler("deletebot", self.deletebot_command))
        self.application.add_handler(CommandHandler("verifychannel", self.verifychannel_command))
        self.application.add_handler(CommandHandler("approvechannel", self.approvechannel_command))
        self.application.add_handler(CommandHandler("filters", self.filters_command))
        self.application.add_handler(CommandHandler("setfilters", self.setfilters_command))
        self.application.add_handler(CommandHandler("addregex", self.addregex_command))
        self.application.add_handler(CommandHandler("delregex", self.delregex_command))
        self.application.add_handler(CommandHandler("listchannels", self.listchannels_command))
    
    async def stop(self):
        """Stop the admin bot and all child bots"""
        # Stop all child bots
        for child_bot in self.child_bots.values():
            await child_bot.stop()
        
        if self.application:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()
        
        logger.info("Admin bot stopped")
    
    def is_admin(self, user_id: int) -> bool:
        """Check if user is admin"""
        return user_id == self.admin_id
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        await update.message.reply_text(
            f"🤖 Admin Bot Management System\n\n"
            f"Your Admin ID: {self.admin_id}\n\n"
            "Available commands:\n"
            "/addbot <token> [name] - Register a child bot\n"
            "/listbots - List all child bots\n"
            "/deletebot <ref|username> - Remove a child bot\n"
            "/verifychannel <ref|username> <@channel|chat_id> - Verify channel\n"
            "/approvechannel <ref|username> <@channel|chat_id> <on|off> - Toggle channel approval\n"
            "/filters <ref|username> [show] - Show filters\n"
            "/setfilters <ref|username> [urls:on|off] [usernames:on|off] [ids:on|off] - Set built-in filters\n"
            "/addregex <ref|username> /pattern/ - Add custom regex\n"
            "/delregex <ref|username> <index> - Remove custom regex\n"
            "/listchannels <ref|username> - List channels\n"
            "/help - Show this help"
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        await update.message.reply_text(
            "🤖 Admin Bot Commands:\n\n"
            "/addbot <token> [name] - Register a child bot\n"
            "/listbots - List all child bots\n"
            "/deletebot <ref|username> - Remove a child bot\n"
            "/verifychannel <ref|username> <@channel|chat_id> - Verify channel\n"
            "/approvechannel <ref|username> <@channel|chat_id> <on|off> - Toggle channel approval\n"
            "/filters <ref|username> [show] - Show filters\n"
            "/setfilters <ref|username> [urls:on|off] [usernames:on|off] [ids:on|off] - Set built-in filters\n"
            "/addregex <ref|username> /pattern/ - Add custom regex\n"
            "/delregex <ref|username> <index> - Remove custom regex\n"
            "/listchannels <ref|username> - List channels"
        )
    
    async def addbot_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /addbot command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 1:
                await update.message.reply_text("Usage: /addbot <token> [name]")
                return
            
            token = args[0]
            name = args[1] if len(args) > 1 else None
            
            # Validate token by calling getMe
            test_bot = Bot(token=token)
            bot_info = await test_bot.get_me()
            
            # Generate bot ID
            bot_id = str(uuid.uuid4())
            
            # Encrypt token
            encrypted_token = self.crypto.encrypt(token)
            
            # Store bot
            self.db.insert_bot({
                'id': bot_id,
                'name': name,
                'username': bot_info.username,
                'tg_bot_id': str(bot_info.id),
                'token_enc': encrypted_token,
                'status': 'active'
            })
            
            # Start the child bot
            child_bot = ChildBot(bot_id, token, name or bot_info.username or "Unnamed", self.db, self.crypto, self.filter_manager)
            await child_bot.start()
            self.child_bots[bot_id] = child_bot
            
            await update.message.reply_text(
                f"✅ Bot added successfully!\n\n"
                f"ID: {bot_id}\n"
                f"Username: @{bot_info.username or 'N/A'}\n"
                f"Name: {name or 'N/A'}\n"
                f"Telegram ID: {bot_info.id}"
            )
        
        except Exception as e:
            logger.error(f"Error adding bot: {e}")
            await update.message.reply_text("❌ Failed to add bot. Please check the token and try again.")
    
    async def listbots_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /listbots command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            bots = self.db.get_all_bots()
            
            if not bots:
                await update.message.reply_text("No child bots registered.")
                return
            
            message = "🤖 Registered Child Bots:\n\n"
            for i, bot in enumerate(bots, 1):
                message += f"#{i} - {bot['name'] or 'Unnamed'}\n"
                message += f"   ID: {bot['id']}\n"
                message += f"   Username: @{bot['username'] or 'N/A'}\n"
                message += f"   Status: {bot['status']}\n\n"
            
            await update.message.reply_text(message)
        
        except Exception as e:
            logger.error(f"Error listing bots: {e}")
            await update.message.reply_text("❌ Failed to list bots.")
    
    async def deletebot_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /deletebot command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 1:
                await update.message.reply_text("Usage: /deletebot <ref|username>")
                return
            
            identifier = args[0]
            bot = self.find_bot_by_identifier(identifier)
            
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            # Stop the child bot
            if bot['id'] in self.child_bots:
                await self.child_bots[bot['id']].stop()
                del self.child_bots[bot['id']]
            
            # Remove from database
            self.db.delete_bot(bot['id'])
            
            await update.message.reply_text(f"✅ Bot {bot['username'] or bot['id']} deleted successfully.")
        
        except Exception as e:
            logger.error(f"Error deleting bot: {e}")
            await update.message.reply_text("❌ Failed to delete bot.")
    
    def find_bot_by_identifier(self, identifier: str):
        """Find bot by reference number or username"""
        bots = self.db.get_all_bots()
        
        if identifier.startswith('#'):
            try:
                ref_num = int(identifier[1:]) - 1
                if 0 <= ref_num < len(bots):
                    return bots[ref_num]
            except ValueError:
                pass
        else:
            for bot in bots:
                if bot['username'] == identifier:
                    return bot
        
        return None
    
    async def verifychannel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /verifychannel command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 2:
                await update.message.reply_text("Usage: /verifychannel <ref|username> <@channel|chat_id>")
                return
            
            bot_identifier = args[0]
            channel_identifier = args[1]
            
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            # Get channel info using the child bot
            if bot['id'] not in self.child_bots:
                await update.message.reply_text("❌ Child bot is not running.")
                return
            
            child_bot = self.child_bots[bot['id']]
            child_bot_instance = Bot(token=child_bot.token)
            
            try:
                chat_info = await child_bot_instance.get_chat(channel_identifier)
                member_info = await child_bot_instance.get_chat_member(chat_info.id, int(bot['tg_bot_id']))
                
                if member_info.status not in ['administrator', 'creator']:
                    await update.message.reply_text("❌ Bot is not an administrator in this channel.")
                    return
                
                # Store channel info
                channel_id = str(uuid.uuid4())
                self.db.insert_channel({
                    'id': channel_id,
                    'bot_id': bot['id'],
                    'chat_id': str(chat_info.id),
                    'title': getattr(chat_info, 'title', None),
                    'username': getattr(chat_info, 'username', None),
                    'approved': 0
                })
                
                await update.message.reply_text(
                    f"✅ Channel verified successfully!\n\n"
                    f"Channel: {getattr(chat_info, 'title', 'N/A')}\n"
                    f"Username: @{getattr(chat_info, 'username', 'N/A')}\n"
                    f"Chat ID: {chat_info.id}\n"
                    f"Bot Status: {member_info.status}\n\n"
                    "Use /approvechannel to enable posting to this channel."
                )
            
            except Exception as e:
                logger.error(f"Error verifying channel: {e}")
                await update.message.reply_text("❌ Failed to verify channel. Check if the bot is added to the channel and has admin rights.")
        
        except Exception as e:
            logger.error(f"Error in verifychannel command: {e}")
            await update.message.reply_text("❌ An error occurred while verifying the channel.")
    
    async def approvechannel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /approvechannel command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 3:
                await update.message.reply_text("Usage: /approvechannel <ref|username> <@channel|chat_id> <on|off>")
                return
            
            bot_identifier = args[0]
            channel_identifier = args[1]
            approval = args[2].lower()
            
            if approval not in ['on', 'off']:
                await update.message.reply_text("Approval must be 'on' or 'off'.")
                return
            
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            # Find channel
            channels = self.db.get_channels_by_bot(bot['id'])
            channel = None
            for c in channels:
                if c['chat_id'] == channel_identifier or c['username'] == channel_identifier.replace('@', ''):
                    channel = c
                    break
            
            if not channel:
                await update.message.reply_text("❌ Channel not found. Use /verifychannel first.")
                return
            
            # Update approval status
            self.db.update_channel_approval(channel['id'], approval == 'on')
            
            await update.message.reply_text(
                f"✅ Channel approval {'enabled' if approval == 'on' else 'disabled'}.\n\n"
                f"Channel: {channel['title'] or channel['username'] or channel['chat_id']}\n"
                f"Status: {'Approved' if approval == 'on' else 'Not approved'}"
            )
        
        except Exception as e:
            logger.error(f"Error in approvechannel command: {e}")
            await update.message.reply_text("❌ An error occurred while updating channel approval.")
    
    async def filters_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /filters command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 1:
                await update.message.reply_text("Usage: /filters <ref|username> [show]")
                return
            
            bot_identifier = args[0]
            show_details = len(args) > 1 and args[1] == 'show'
            
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            filter_config = self.db.get_filter(bot['id'])
            if not filter_config:
                await update.message.reply_text("No filters configured for this bot.")
                return
            
            message = f"🔍 Filters for {bot['username'] or bot['id']}:\n\n"
            message += f"URLs: {'Blocked' if filter_config['block_urls'] else 'Allowed'}\n"
            message += f"Usernames: {'Blocked' if filter_config['block_usernames'] else 'Allowed'}\n"
            message += f"Numeric IDs: {'Blocked' if filter_config['block_numeric_ids'] else 'Allowed'}\n"
            
            if show_details:
                import json
                custom_regex = json.loads(filter_config['custom_regex_json'])
                message += f"\nCustom Regex Patterns ({len(custom_regex)}):\n"
                for i, pattern in enumerate(custom_regex, 1):
                    message += f"{i}. {pattern}\n"
            
            await update.message.reply_text(message)
        
        except Exception as e:
            logger.error(f"Error in filters command: {e}")
            await update.message.reply_text("❌ An error occurred while retrieving filters.")
    
    async def setfilters_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /setfilters command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 2:
                await update.message.reply_text("Usage: /setfilters <ref|username> [urls:on|off] [usernames:on|off] [ids:on|off]")
                return
            
            bot_identifier = args[0]
            filter_args = args[1:]
            
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            # Parse filter settings
            updates = {}
            for arg in filter_args:
                if ':' in arg:
                    filter_type, value = arg.split(':', 1)
                    if value in ['on', 'off']:
                        enabled = 1 if value == 'on' else 0
                        if filter_type == 'urls':
                            updates['block_urls'] = enabled
                        elif filter_type == 'usernames':
                            updates['block_usernames'] = enabled
                        elif filter_type == 'ids':
                            updates['block_numeric_ids'] = enabled
            
            # Update filters
            self.db.update_filter(bot['id'], updates)
            self.filter_manager.update_filter(bot['id'], updates)
            
            await update.message.reply_text("✅ Filters updated successfully!")
        
        except Exception as e:
            logger.error(f"Error in setfilters command: {e}")
            await update.message.reply_text("❌ An error occurred while updating filters.")
    
    async def addregex_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /addregex command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 2:
                await update.message.reply_text("Usage: /addregex <ref|username> /pattern/")
                return
            
            bot_identifier = args[0]
            pattern = args[1]
            
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            # Validate regex pattern
            import re
            try:
                re.compile(pattern)
            except re.error as e:
                await update.message.reply_text(f"❌ Invalid regex pattern: {e}")
                return
            
            # Get current filters
            filter_config = self.db.get_filter(bot['id'])
            if not filter_config:
                # Create new filter
                filter_data = {
                    'id': f"filter_{bot['id']}",
                    'bot_id': bot['id'],
                    'block_urls': 0,
                    'block_usernames': 0,
                    'block_numeric_ids': 0,
                    'custom_regex_json': '[]'
                }
                self.db.insert_filter(filter_data)
                filter_config = filter_data
            
            # Add pattern to custom regex
            import json
            custom_regex = json.loads(filter_config['custom_regex_json'])
            custom_regex.append(pattern)
            
            self.db.update_filter(bot['id'], {'custom_regex_json': json.dumps(custom_regex)})
            self.filter_manager.update_filter(bot['id'], {'custom_regex_json': json.dumps(custom_regex)})
            
            await update.message.reply_text(f"✅ Regex pattern added: {pattern}")
        
        except Exception as e:
            logger.error(f"Error in addregex command: {e}")
            await update.message.reply_text("❌ An error occurred while adding regex pattern.")
    
    async def delregex_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /delregex command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 2:
                await update.message.reply_text("Usage: /delregex <ref|username> <index>")
                return
            
            bot_identifier = args[0]
            index = int(args[1]) - 1
            
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            filter_config = self.db.get_filter(bot['id'])
            if not filter_config:
                await update.message.reply_text("❌ No filters configured for this bot.")
                return
            
            import json
            custom_regex = json.loads(filter_config['custom_regex_json'])
            if index < 0 or index >= len(custom_regex):
                await update.message.reply_text("❌ Invalid index.")
                return
            
            removed_pattern = custom_regex.pop(index)
            self.db.update_filter(bot['id'], {'custom_regex_json': json.dumps(custom_regex)})
            self.filter_manager.update_filter(bot['id'], {'custom_regex_json': json.dumps(custom_regex)})
            
            await update.message.reply_text(f"✅ Regex pattern removed: {removed_pattern}")
        
        except Exception as e:
            logger.error(f"Error in delregex command: {e}")
            await update.message.reply_text("❌ An error occurred while removing regex pattern.")
    
    async def listchannels_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /listchannels command"""
        if not self.is_admin(update.effective_user.id):
            await update.message.reply_text("Access denied. Only the admin can use this bot.")
            return
        
        try:
            args = context.args
            if len(args) < 1:
                await update.message.reply_text("Usage: /listchannels <ref|username>")
                return
            
            bot_identifier = args[0]
            bot = self.find_bot_by_identifier(bot_identifier)
            if not bot:
                await update.message.reply_text("❌ Bot not found.")
                return
            
            channels = self.db.get_channels_by_bot(bot['id'])
            
            if not channels:
                await update.message.reply_text("No channels registered for this bot.")
                return
            
            message = f"📋 Channels for {bot['username'] or bot['id']}:\n\n"
            for i, channel in enumerate(channels, 1):
                message += f"{i}. {channel['title'] or channel['username'] or channel['chat_id']}\n"
                message += f"   Status: {'✅ Approved' if channel['approved'] else '❌ Not approved'}\n"
                message += f"   Chat ID: {channel['chat_id']}\n\n"
            
            await update.message.reply_text(message)
        
        except Exception as e:
            logger.error(f"Error in listchannels command: {e}")
            await update.message.reply_text("❌ An error occurred while listing channels.")
    
    async def load_child_bots(self):
        """Load and start existing child bots"""
        try:
            bots = self.db.get_all_bots()
            for bot in bots:
                try:
                    # Decrypt token
                    token = self.crypto.decrypt(bot['token_enc'])
                    
                    # Create and start child bot
                    child_bot = ChildBot(
                        bot['id'], 
                        token, 
                        bot['name'] or bot['username'] or "Unnamed",
                        self.db, 
                        self.crypto, 
                        self.filter_manager
                    )
                    await child_bot.start()
                    self.child_bots[bot['id']] = child_bot
                    
                except Exception as e:
                    logger.error(f"Failed to start child bot {bot['id']}: {e}")
            
            logger.info(f"Loaded {len(self.child_bots)} child bots")
        
        except Exception as e:
            logger.error(f"Failed to load child bots: {e}")



