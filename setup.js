#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

console.log('🚀 Setting up Telegram Admin Bot Multi-Child...\n');

// Check if .env already exists
if (fs.existsSync('.env')) {
  console.log('⚠️  .env file already exists. Skipping creation.');
} else {
  // Create .env file
  const masterKey = crypto.randomBytes(32).toString('hex');
  
  const envContent = `# Admin Bot Configuration
ADMIN_BOT_TOKEN=your_admin_bot_token_here
ADMIN_TELEGRAM_ID=your_telegram_user_id_here

# Encryption key for storing child bot tokens (32 bytes hex)
MASTER_KEY=${masterKey}

# Optional: For webhook mode (leave empty for polling)
PUBLIC_URL=

# Database file path (optional, defaults to ./data/multibot.sqlite)
DB_PATH=./data/multibot.sqlite
`;

  fs.writeFileSync('.env', envContent);
  console.log('✅ Created .env file with generated master key');
}

// Create data directory
const dataDir = './data';
if (!fs.existsSync(dataDir)) {
  fs.mkdirSync(dataDir, { recursive: true });
  console.log('✅ Created data directory');
}

console.log('\n📋 Next steps:');
console.log('1. Edit .env file and add your ADMIN_BOT_TOKEN and ADMIN_TELEGRAM_ID');
console.log('2. Run: pnpm install');
console.log('3. Run: pnpm dev');
console.log('\n💡 To get your Telegram User ID, message @userinfobot on Telegram');
console.log('💡 To create a bot token, message @BotFather on Telegram');



