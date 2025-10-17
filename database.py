import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional

class Database:
    def __init__(self, db_path: str = 'data/multibot.db'):
        self.db_path = db_path
        # Ensure data directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bots (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    username TEXT,
                    tg_bot_id TEXT,
                    token_enc BLOB,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    updated_at TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS channels (
                    id TEXT PRIMARY KEY,
                    bot_id TEXT,
                    chat_id TEXT,
                    title TEXT,
                    username TEXT,
                    approved INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT,
                    FOREIGN KEY(bot_id) REFERENCES bots(id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS filters (
                    id TEXT PRIMARY KEY,
                    bot_id TEXT UNIQUE,
                    block_urls INTEGER DEFAULT 0,
                    block_usernames INTEGER DEFAULT 0,
                    block_numeric_ids INTEGER DEFAULT 0,
                    custom_regex_json TEXT DEFAULT '[]',
                    created_at TEXT,
                    updated_at TEXT,
                    FOREIGN KEY(bot_id) REFERENCES bots(id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS logs (
                    id TEXT PRIMARY KEY,
                    bot_id TEXT,
                    from_user_id TEXT,
                    to_channel_chat_id TEXT,
                    text TEXT,
                    status TEXT,
                    reason TEXT,
                    created_at TEXT,
                    FOREIGN KEY(bot_id) REFERENCES bots(id)
                )
            ''')
            
            conn.commit()
    
    def insert_bot(self, bot_data: Dict) -> None:
        """Insert a new bot"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO bots (id, name, username, tg_bot_id, token_enc, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                bot_data['id'],
                bot_data['name'],
                bot_data['username'],
                bot_data['tg_bot_id'],
                bot_data['token_enc'],
                bot_data['status'],
                now,
                now
            ))
            conn.commit()
    
    def get_bot(self, bot_id: str) -> Optional[Dict]:
        """Get bot by ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM bots WHERE id = ?', (bot_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_bots(self) -> List[Dict]:
        """Get all active bots"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM bots WHERE status = "active" ORDER BY created_at')
            return [dict(row) for row in cursor.fetchall()]
    
    def delete_bot(self, bot_id: str) -> None:
        """Delete a bot"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM bots WHERE id = ?', (bot_id,))
            conn.commit()
    
    def insert_channel(self, channel_data: Dict) -> None:
        """Insert a new channel"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO channels (id, bot_id, chat_id, title, username, approved, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                channel_data['id'],
                channel_data['bot_id'],
                channel_data['chat_id'],
                channel_data['title'],
                channel_data['username'],
                channel_data['approved'],
                now,
                now
            ))
            conn.commit()
    
    def get_channels_by_bot(self, bot_id: str) -> List[Dict]:
        """Get all channels for a bot"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM channels WHERE bot_id = ? ORDER BY created_at', (bot_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_approved_channels_by_bot(self, bot_id: str) -> List[Dict]:
        """Get approved channels for a bot"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM channels WHERE bot_id = ? AND approved = 1 ORDER BY created_at', (bot_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def update_channel_approval(self, channel_id: str, approved: bool) -> None:
        """Update channel approval status"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute('''
                UPDATE channels SET approved = ?, updated_at = ? WHERE id = ?
            ''', (1 if approved else 0, now, channel_id))
            conn.commit()
    
    def get_filter(self, bot_id: str) -> Optional[Dict]:
        """Get filter settings for a bot"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM filters WHERE bot_id = ?', (bot_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def insert_filter(self, filter_data: Dict) -> None:
        """Insert filter settings"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO filters (id, bot_id, block_urls, block_usernames, block_numeric_ids, custom_regex_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                filter_data['id'],
                filter_data['bot_id'],
                filter_data['block_urls'],
                filter_data['block_usernames'],
                filter_data['block_numeric_ids'],
                filter_data['custom_regex_json'],
                now,
                now
            ))
            conn.commit()
    
    def update_filter(self, bot_id: str, updates: Dict) -> None:
        """Update filter settings"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values()) + [now, bot_id]
            cursor.execute(f'''
                UPDATE filters SET {set_clause}, updated_at = ? WHERE bot_id = ?
            ''', values)
            conn.commit()
    
    def insert_log(self, log_data: Dict) -> None:
        """Insert a log entry"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO logs (id, bot_id, from_user_id, to_channel_chat_id, text, status, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                log_data['id'],
                log_data['bot_id'],
                log_data['from_user_id'],
                log_data['to_channel_chat_id'],
                log_data['text'],
                log_data['status'],
                log_data['reason'],
                now
            ))
            conn.commit()



