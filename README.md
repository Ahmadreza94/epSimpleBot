# Telegram Admin Bot Multi-Child (Python)

A simple Python implementation of a Telegram admin bot that manages multiple child bots, approves channels, configures content filters, and allows end-users to send messages to approved channels via DM.

## Features

- **Single Admin Bot**: One bot to manage all child bots
- **Channel Management**: Verify and approve channels for each child bot
- **Content Filtering**: Built-in and custom regex filters
- **Secure Token Storage**: Fernet encryption for bot tokens
- **SQLite Database**: Local file-based storage
- **No Web UI Required**: Everything works through Telegram DMs
- **Simple Python**: Clean, readable code without TypeScript complexity

## Quick Start

### 1. Prerequisites

- Python 3.8+
- pip package manager

### 2. Installation

```bash
# Clone or download the project
cd telegram-admin-bot-multi-child

# Install dependencies
pip install -r requirements.txt

# Run setup script
python setup.py
```

### 3. Configuration

Edit `.env` file with your settings:

```env
# Admin Bot Configuration
ADMIN_BOT_TOKEN=your_admin_bot_token_here
ADMIN_TELEGRAM_ID=your_telegram_user_id_here

# Encryption key for storing child bot tokens (32 bytes hex)
MASTER_KEY=your_32_byte_encryption_key_here

# Database file path (optional, defaults to data/multibot.db)
DB_PATH=data/multibot.db
```

#### Getting Your Telegram User ID

1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. Copy your numeric user ID

#### Getting a Bot Token

1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Use `/newbot` command
3. Copy the bot token

### 4. Run the Application

```bash
python main.py
```

## Usage

### Admin Bot Commands

Send these commands to your admin bot:

- `/start` - Show help and current admin ID
- `/addbot <token> [name]` - Register a child bot
- `/listbots` - List all child bots
- `/deletebot <ref|username>` - Remove a child bot
- `/verifychannel <ref|username> <@channel|chat_id>` - Verify a channel
- `/approvechannel <ref|username> <@channel|chat_id> <on|off>` - Toggle channel approval
- `/filters <ref|username> [show]` - Show current filters
- `/setfilters <ref|username> [urls:on|off] [usernames:on|off] [ids:on|off]` - Set built-in filters
- `/addregex <ref|username> /pattern/` - Add custom regex filter
- `/delregex <ref|username> <index>` - Remove custom regex filter
- `/listchannels <ref|username>` - List channels for a bot

### Child Bot Commands

End-users can send these commands to child bots:

- `/start` - Show introduction
- `/send` - Send a message to an approved channel
- `/help` - Show available commands

## Workflow

1. **Setup**: Configure admin bot and start the application
2. **Add Child Bots**: Use `/addbot` to register child bots with their tokens
3. **Verify Channels**: Use `/verifychannel` to verify the child bot is admin in channels
4. **Approve Channels**: Use `/approvechannel` to enable posting to specific channels
5. **Configure Filters**: Set up content filters using `/setfilters` and `/addregex`
6. **End-User Usage**: Users DM child bots and use `/send` to post to approved channels

## Content Filters

### Built-in Filters

- **URLs**: Blocks messages containing URLs (http/https/www)
- **Usernames**: Blocks messages containing @usernames
- **Numeric IDs**: Blocks messages containing long numeric IDs

### Custom Regex Filters

Add custom regex patterns using `/addregex` command. Patterns are compiled with case-insensitive matching.

## Security

- **Admin Access**: Only the configured `ADMIN_TELEGRAM_ID` can use admin commands
- **Token Encryption**: All child bot tokens are encrypted using Fernet (AES-128)
- **Input Validation**: All inputs are validated and sanitized

## Database Schema

The application uses SQLite with the following tables:

- `bots` - Child bot configurations
- `channels` - Channel information and approval status
- `filters` - Content filter settings
- `logs` - Message send/block/fail logs

## Project Structure

```
telegram-admin-bot-multi-child/
├── main.py              # Main entry point
├── admin_bot.py         # Admin bot command handlers
├── child_bot.py         # Child bot implementation
├── database.py          # Database operations
├── crypto.py            # Token encryption/decryption
├── filters.py           # Content filtering system
├── config.py            # Configuration management
├── setup.py             # Setup script
├── requirements.txt     # Python dependencies
├── env.example          # Environment template
├── README.md           # This file
└── data/               # SQLite database storage
```

## Development

### Scripts

- `python setup.py` - Run setup and generate .env file
- `python main.py` - Run the application

### Dependencies

- `python-telegram-bot` - Telegram Bot API wrapper
- `cryptography` - Encryption utilities
- `python-dotenv` - Environment variable management

## Troubleshooting

### Common Issues

1. **"Access denied"**: Check your `ADMIN_TELEGRAM_ID` in the `.env` file
2. **"Invalid token"**: Verify the bot token is correct and the bot is not already in use
3. **"Bot not found"**: Use `/listbots` to see available bots and their references
4. **"Channel not found"**: Use `/verifychannel` before trying to approve a channel
5. **"Failed to send message"**: Ensure the child bot is admin in the target channel

### Logs

Check the console output for detailed logs. The application uses Python's built-in logging.

### Database

The SQLite database is stored in `data/multibot.db` by default. You can inspect it using any SQLite client.

## License

MIT License - see LICENSE file for details.