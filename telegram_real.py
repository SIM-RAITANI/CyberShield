import asyncio
import logging
from typing import List, Dict, Optional
from datetime import datetime, timezone
import uuid
import re

from models import NormalizedPost
from config import DRUG_KEYWORDS
import os
from dotenv import load_dotenv

load_dotenv()
class TelegramRealCollector:
    def __init__(self, bot_token: str, api_id: int, api_hash: str, phone_number: str):
        self.bot_token = bot_token
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone_number = phone_number
        self.client = None
        self.bot = None
        self.monitored_channels = []
        
    async def initialize(self):
        """Initialize Telegram client and bot"""
        try:
            # Import here to avoid import errors if telethon is not installed
            from telethon import TelegramClient
            from telethon.tl.functions.channels import GetFullChannelRequest
            from telethon.tl.types import Channel, Chat
            import telegram
            
            # Initialize bot
            self.bot = telegram.Bot(token=self.bot_token)
            
            # Initialize client for MTProto access
            self.client = TelegramClient('honeypot_session', self.api_id, self.api_hash)
            await self.client.start(phone=self.phone_number)
            
            logging.info("Telegram client and bot initialized successfully")
            return True
            
        except ImportError:
            logging.error("Telethon or python-telegram-bot not installed. Install with: pip install telethon python-telegram-bot")
            return False
        except Exception as e:
            logging.error(f"Error initializing Telegram client: {e}")
            return False

    async def add_channel_to_monitor(self, channel_username: str) -> bool:
        """Add a channel to monitor"""
        try:
            if not self.client:
                return False
                
            # Get channel entity
            entity = await self.client.get_entity(channel_username)
            
            if isinstance(entity, (Channel, Chat)):
                self.monitored_channels.append({
                    'username': channel_username,
                    'id': entity.id,
                    'title': getattr(entity, 'title', channel_username),
                    'type': 'channel' if isinstance(entity, Channel) else 'chat'
                })
                logging.info(f"Added channel to monitor: {channel_username}")
                return True
            else:
                logging.warning(f"Entity {channel_username} is not a channel or chat")
                return False
                
        except Exception as e:
            logging.error(f"Error adding channel {channel_username}: {e}")
            return False

    async def collect_recent_messages(self, limit: int = 50) -> List[NormalizedPost]:
        """Collect recent messages from monitored channels"""
        if not self.client or not self.monitored_channels:
            return []
            
        posts = []
        
        try:
            for channel_info in self.monitored_channels:
                try:
                    # Get recent messages from channel
                    messages = await self.client.get_messages(
                        channel_info['username'], 
                        limit=limit
                    )
                    
                    for message in messages:
                        if message.text:  # Only process text messages
                            post = self._convert_message_to_post(message, channel_info)
                            if post:
                                posts.append(post)
                                
                except Exception as e:
                    logging.error(f"Error collecting messages from {channel_info['username']}: {e}")
                    continue
                    
        except Exception as e:
            logging.error(f"Error collecting messages: {e}")
            
        return posts

    def _convert_message_to_post(self, message, channel_info: Dict) -> Optional[NormalizedPost]:
        """Convert Telegram message to NormalizedPost"""
        try:
            # Extract basic information
            post_id = str(message.id)
            timestamp = message.date.isoformat() if message.date else datetime.now(timezone.utc).isoformat()
            text = message.text or ""
            
            # Extract entities from message
            phones = self._extract_phones(text)
            emails = self._extract_emails(text)
            urls = self._extract_urls(text)
            usernames = self._extract_usernames(text)
            
            # Check for drug-related content
            detected_keywords = self._detect_keywords(text)
            
            # Create raw JSON with additional metadata
            raw_json = {
                "original_message": text,
                "message_id": message.id,
                "date": message.date.isoformat() if message.date else None,
                "views": getattr(message, 'views', None),
                "forwards": getattr(message, 'forwards', None),
                "replies": getattr(message, 'replies', None) if hasattr(message, 'replies') else None,
                "channel_info": channel_info,
                "detected_keywords": detected_keywords
            }
            
            return NormalizedPost(
                id=str(uuid.uuid4()),
                source="telegram",
                channel_id=str(channel_info['id']),
                channel_name=f"@{channel_info['username']}",
                post_id=post_id,
                timestamp=timestamp,
                text=text,
                phones=phones,
                emails=emails,
                urls=urls,
                usernames=usernames,
                raw_json=raw_json
            )
            
        except Exception as e:
            logging.error(f"Error converting message to post: {e}")
            return None

    def _extract_phones(self, text: str) -> List[str]:
        """Extract phone numbers from text"""
        phone_pattern = r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
        return re.findall(phone_pattern, text)

    def _extract_emails(self, text: str) -> List[str]:
        """Extract email addresses from text"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        return re.findall(email_pattern, text)

    def _extract_urls(self, text: str) -> List[str]:
        """Extract URLs from text"""
        url_pattern = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
        return re.findall(url_pattern, text)

    def _extract_usernames(self, text: str) -> List[str]:
        """Extract usernames from text"""
        username_pattern = r'@\w+'
        return re.findall(username_pattern, text)

    def _detect_keywords(self, text: str) -> List[str]:
        """Detect drug-related keywords in text"""
        detected = []
        text_lower = text.lower()
        for keyword in DRUG_KEYWORDS:
            if keyword in text_lower:
                detected.append(keyword)
        return detected

    async def get_channel_info(self, channel_username: str) -> Optional[Dict]:
        """Get information about a channel"""
        try:
            if not self.client:
                return None
                
            entity = await self.client.get_entity(channel_username)
            
            if isinstance(entity, Channel):
                full_channel = await self.client(GetFullChannelRequest(entity))
                
                return {
                    'id': entity.id,
                    'username': entity.username,
                    'title': entity.title,
                    'description': full_channel.full_chat.about,
                    'members_count': getattr(full_channel.full_chat, 'participants_count', 0),
                    'type': 'channel'
                }
            else:
                return {
                    'id': entity.id,
                    'username': getattr(entity, 'username', None),
                    'title': getattr(entity, 'title', None),
                    'type': 'chat'
                }
                
        except Exception as e:
            logging.error(f"Error getting channel info for {channel_username}: {e}")
            return None

    async def search_channels(self, query: str, limit: int = 20) -> List[Dict]:
        """Search for channels by query"""
        try:
            if not self.client:
                return []
                
            # This is a simplified search - in practice, you'd use Telegram's search API
            # For now, return empty list as this requires more complex implementation
            logging.info(f"Channel search for '{query}' not implemented yet")
            return []
            
        except Exception as e:
            logging.error(f"Error searching channels: {e}")
            return []

    async def close(self):
        """Close Telegram client"""
        if self.client:
            await self.client.disconnect()
            logging.info("Telegram client disconnected")

# Example usage and configuration
async def main():
    """Example usage of TelegramRealCollector"""
    # Configuration - these should be set via environment variables or config file
    BOT_TOKEN = "YOUR_BOT_TOKEN"  # Get from @BotFather
    API_ID = int(os.getenv("TG_API_ID"))
    API_HASH = os.getenv("TG_API_HASH")
    PHONE_NUMBER = "+918146720344"  # Your phone number
    
    collector = TelegramRealCollector(BOT_TOKEN, API_ID, API_HASH, PHONE_NUMBER)
    
    if await collector.initialize():
        # Add channels to monitor
        await collector.add_channel_to_monitor("@example_channel")
        
        # Collect recent messages
        posts = await collector.collect_recent_messages(limit=10)
        print(f"Collected {len(posts)} posts")
        
        # Close connection
        await collector.close()

if __name__ == "__main__":
    asyncio.run(main())
