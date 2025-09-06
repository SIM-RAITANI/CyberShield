import logging
from typing import List, Dict, Optional
from datetime import datetime, timezone
import uuid
import re
import os

from models import NormalizedPost
from config import DRUG_KEYWORDS

class InstagramRealCollector:
    def __init__(self, username: str = None, password: str = None):
        self.username = username
        self.password = password
        self.loader = None
        self.monitored_profiles = []
        
    def initialize(self) -> bool:
        """Initialize Instaloader"""
        try:
            import instaloader
            self.loader = instaloader.Instaloader()
            
            # Login if credentials provided
            if self.username and self.password:
                try:
                    self.loader.login(self.username, self.password)
                    logging.info("Instagram login successful")
                except Exception as e:
                    logging.warning(f"Instagram login failed: {e}")
                    logging.info("Continuing without login (limited access)")
            else:
                logging.info("No Instagram credentials provided, using limited access")
            
            return True
            
        except ImportError:
            logging.error("Instaloader not installed. Install with: pip install instaloader")
            return False
        except Exception as e:
            logging.error(f"Error initializing Instagram collector: {e}")
            return False

    def add_profile_to_monitor(self, username: str) -> bool:
        """Add a profile to monitor"""
        try:
            if not self.loader:
                return False
                
            # Test if profile exists
            profile = instaloader.Profile.from_username(self.loader.context, username)
            
            self.monitored_profiles.append({
                'username': username,
                'user_id': profile.userid,
                'full_name': profile.full_name,
                'followers': profile.followers,
                'followees': profile.followees,
                'is_private': profile.is_private
            })
            
            logging.info(f"Added profile to monitor: @{username}")
            return True
            
        except Exception as e:
            logging.error(f"Error adding profile @{username}: {e}")
            return False

    def collect_recent_posts(self, limit: int = 50) -> List[NormalizedPost]:
        """Collect recent posts from monitored profiles"""
        if not self.loader or not self.monitored_profiles:
            return []
            
        posts = []
        
        try:
            for profile_info in self.monitored_profiles:
                try:
                    # Get profile
                    profile = instaloader.Profile.from_username(
                        self.loader.context, 
                        profile_info['username']
                    )
                    
                    # Get recent posts
                    post_count = 0
                    for post in profile.get_posts():
                        if post_count >= limit:
                            break
                            
                        if post.caption:  # Only process posts with captions
                            normalized_post = self._convert_post_to_normalized(post, profile_info)
                            if normalized_post:
                                posts.append(normalized_post)
                                post_count += 1
                                
                except Exception as e:
                    logging.error(f"Error collecting posts from @{profile_info['username']}: {e}")
                    continue
                    
        except Exception as e:
            logging.error(f"Error collecting Instagram posts: {e}")
            
        return posts

    def _convert_post_to_normalized(self, post, profile_info: Dict) -> Optional[NormalizedPost]:
        """Convert Instagram post to NormalizedPost"""
        try:
            # Extract basic information
            post_id = str(post.mediaid)
            timestamp = post.date.isoformat() if post.date else datetime.now(timezone.utc).isoformat()
            text = post.caption or ""
            
            # Extract entities from caption
            phones = self._extract_phones(text)
            emails = self._extract_emails(text)
            urls = self._extract_urls(text)
            usernames = self._extract_usernames(text)
            
            # Extract hashtags
            hashtags = self._extract_hashtags(text)
            
            # Check for drug-related content
            detected_keywords = self._detect_keywords(text)
            
            # Extract image URLs
            image_urls = []
            if post.url:
                image_urls.append(post.url)
            if hasattr(post, 'sidecar_nodes') and post.sidecar_nodes:
                for node in post.sidecar_nodes:
                    if hasattr(node, 'display_url') and node.display_url:
                        image_urls.append(node.display_url)
            
            # Create raw JSON with additional metadata
            raw_json = {
                "original_caption": text,
                "post_id": post.mediaid,
                "date": post.date.isoformat() if post.date else None,
                "likes": post.likes,
                "comments": post.comments,
                "is_video": post.is_video,
                "video_view_count": getattr(post, 'video_view_count', None),
                "location": str(post.location) if post.location else None,
                "profile_info": profile_info,
                "detected_keywords": detected_keywords,
                "hashtags": hashtags,
                "image_urls": image_urls
            }
            
            return NormalizedPost(
                id=str(uuid.uuid4()),
                source="instagram",
                channel_id=str(profile_info['user_id']),
                channel_name=f"@{profile_info['username']}",
                post_id=post_id,
                timestamp=timestamp,
                text=text,
                urls=image_urls,
                usernames=usernames,
                raw_json=raw_json
            )
            
        except Exception as e:
            logging.error(f"Error converting Instagram post to normalized post: {e}")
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

    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        hashtag_pattern = r'#\w+'
        return re.findall(hashtag_pattern, text)

    def _detect_keywords(self, text: str) -> List[str]:
        """Detect drug-related keywords in text"""
        detected = []
        text_lower = text.lower()
        for keyword in DRUG_KEYWORDS:
            if keyword in text_lower:
                detected.append(keyword)
        return detected

    def search_profiles(self, query: str, limit: int = 20) -> List[Dict]:
        """Search for profiles by query"""
        try:
            if not self.loader:
                return []
                
            # This is a simplified search - in practice, you'd use Instagram's search API
            # For now, return empty list as this requires more complex implementation
            logging.info(f"Profile search for '{query}' not implemented yet")
            return []
            
        except Exception as e:
            logging.error(f"Error searching profiles: {e}")
            return []

    def get_profile_info(self, username: str) -> Optional[Dict]:
        """Get information about a profile"""
        try:
            if not self.loader:
                return None
                
            profile = instaloader.Profile.from_username(self.loader.context, username)
            
            return {
                'user_id': profile.userid,
                'username': profile.username,
                'full_name': profile.full_name,
                'biography': profile.biography,
                'followers': profile.followers,
                'followees': profile.followees,
                'is_private': profile.is_private,
                'is_verified': profile.is_verified,
                'external_url': profile.external_url,
                'profile_pic_url': profile.profile_pic_url
            }
            
        except Exception as e:
            logging.error(f"Error getting profile info for @{username}: {e}")
            return None

    def download_post_media(self, post_url: str, download_dir: str = "downloads") -> Optional[str]:
        """Download media from a post URL"""
        try:
            if not self.loader:
                return None
                
            # Create download directory if it doesn't exist
            os.makedirs(download_dir, exist_ok=True)
            
            # Download the post
            post = instaloader.Post.from_shortcode(self.loader.context, post_url.split('/')[-2])
            self.loader.download_post(post, target=download_dir)
            
            return os.path.join(download_dir, f"{post.mediaid}")
            
        except Exception as e:
            logging.error(f"Error downloading post media: {e}")
            return None

# Example usage
def main():
    """Example usage of InstagramRealCollector"""
    # Configuration - these should be set via environment variables or config file
    USERNAME = os.getenv('INSTAGRAM_USERNAME')
    PASSWORD = os.getenv('INSTAGRAM_PASSWORD')
    
    collector = InstagramRealCollector(USERNAME, PASSWORD)
    
    if collector.initialize():
        # Add profiles to monitor
        collector.add_profile_to_monitor("example_profile")
        
        # Collect recent posts
        posts = collector.collect_recent_posts(limit=10)
        print(f"Collected {len(posts)} posts")
        
        # Get profile info
        profile_info = collector.get_profile_info("example_profile")
        if profile_info:
            print(f"Profile info: {profile_info}")

if __name__ == "__main__":
    main()
