import re
import json
from typing import Dict, List, Tuple

class ContentFilter:
    def __init__(self, filter_config: Dict):
        self.config = filter_config
        self.compiled_filters = self._compile_filters()
    
    def _compile_filters(self) -> List[Tuple[re.Pattern, str]]:
        """Compile all filter patterns"""
        filters = []
        
        # Custom regex filters
        custom_regex = json.loads(self.config.get('custom_regex_json', '[]'))
        for pattern in custom_regex:
            try:
                filters.append((re.compile(pattern, re.IGNORECASE), f"Custom filter: {pattern}"))
            except re.error:
                continue  # Skip invalid patterns
        
        # Built-in filters
        if self.config.get('block_urls', 0):
            filters.append((re.compile(r'(https?://|www\.)\S+', re.IGNORECASE), "URLs are not allowed"))
        
        if self.config.get('block_usernames', 0):
            filters.append((re.compile(r'@[A-Za-z0-9_]{5,}', re.IGNORECASE), "Usernames are not allowed"))
        
        if self.config.get('block_numeric_ids', 0):
            filters.append((re.compile(r'\b[0-9]{6,}\b', re.IGNORECASE), "Numeric IDs are not allowed"))
        
        return filters
    
    def check(self, text: str) -> Tuple[bool, str]:
        """Check if text passes all filters. Returns (passed, reason)"""
        for pattern, reason in self.compiled_filters:
            if pattern.search(text):
                return False, reason
        return True, ""

class FilterManager:
    def __init__(self, db):
        self.db = db
        self.filters = {}
    
    def get_filter(self, bot_id: str) -> ContentFilter:
        """Get or create filter for a bot"""
        if bot_id not in self.filters:
            filter_config = self.db.get_filter(bot_id)
            if not filter_config:
                # Create default filter
                filter_data = {
                    'id': f"filter_{bot_id}",
                    'bot_id': bot_id,
                    'block_urls': 0,
                    'block_usernames': 0,
                    'block_numeric_ids': 0,
                    'custom_regex_json': '[]'
                }
                self.db.insert_filter(filter_data)
                filter_config = filter_data
            
            self.filters[bot_id] = ContentFilter(filter_config)
        
        return self.filters[bot_id]
    
    def check_message(self, bot_id: str, text: str) -> Tuple[bool, str]:
        """Check if message passes filters"""
        filter_obj = self.get_filter(bot_id)
        return filter_obj.check(text)
    
    def update_filter(self, bot_id: str, updates: Dict):
        """Update filter settings and refresh cache"""
        self.db.update_filter(bot_id, updates)
        if bot_id in self.filters:
            del self.filters[bot_id]  # Force refresh



