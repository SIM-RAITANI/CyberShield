import datetime
import uuid
import random
from typing import List

from models import NormalizedPost
from config import DRUG_KEYWORDS

class TelegramCollector:
    def __init__(self):
        self.channels = [
            {"id": "channel_001", "name": "Drug Deals India"},
            {"id": "channel_002", "name": "Party Pills Hub"},
            {"id": "channel_003", "name": "Indian Weed"},
            {"id": "channel_004", "name": "Safe Meds India"},
            {"id": "channel_005", "name": "General Chat"},
        ]
        self.sample_messages = [
            "MDMA available, contact @drugdealer for prices. #party #mdma",
            "Looking for some good weed, who's got the connect? #weed #india",
            "LSD tabs for sale, discreet shipping. DM @lsdking.",
            "Need 5 grams of cocaine, urgent. Ping me!",
            "Casual chat about current events.",
            "Anyone selling Adderall in Mumbai?",
            "How's the weather today?",
            "Trying to find some party pills for the weekend.",
            "Totally legal supplements here!",
            "Mephedrone stock just arrived, best quality. #mephedrone",
            "Discussion about Indian politics.",
            "Genuine prescription meds only.",
            "Heroin for bulk buyers, serious inquiries only.",
            "Just bought a new phone, excited!",
            "Hit me up for some good stuff, cash only. @drugplug",
        ]

    def collect_post(self) -> NormalizedPost:
        channel = random.choice(self.channels)
        message = random.choice(self.sample_messages)
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        post_id = str(uuid.uuid4())

        return NormalizedPost(
            id=str(uuid.uuid4()),
            source="telegram",
            channel_id=channel["id"],
            channel_name=channel["name"],
            post_id=post_id,
            timestamp=timestamp,
            text=message,
            raw_json={"original_message": message, "channel_info": channel}
        )

    def simulate_collection(self, num_posts: int = 10) -> List[NormalizedPost]:
        posts = []
        for _ in range(num_posts):
            posts.append(self.collect_post())
        return posts

class InstagramCollector:
    def __init__(self):
        self.profiles = [
            {"id": "insta_001", "name": "DrugHubIndia", "handle": "@drughubindia"},
            {"id": "insta_002", "name": "PartyScene", "handle": "@partyscene"},
            {"id": "insta_003", "name": "IndianMeds", "handle": "@indianmeds"},
            {"id": "insta_004", "name": "HealthyLife", "handle": "@healthylife"},
        ]
        self.sample_posts = [
            "New stock of #MDMA just dropped! DM for orders. #rave #party",
            "Looking for genuine #weed suppliers in Delhi. Serious inquiries only.",
            "#LSD for sale, discrete packaging. Link in bio.",
            "Check out my healthy eating tips! #health #wellness",
            "Cocaine available for bulk purchase. Contact via secure chat.",
            "Beautiful sunset vibes! #nature #photography",
            "Party pills for the weekend, hit me up!",
            "Workout motivation! #fitness #gym",
            "Mephedrone (Meow Meow) for discreet buyers. Best quality.",
            "Follow me for daily updates!",
            "Hydrocodone and OxyContin available. DM for rates. #opioids",
        ]
        self.sample_image_urls = [
            "https://example.com/image1.jpg",
            "https://example.com/image2.jpg",
            "https://example.com/image_weed.jpg",
            "https://example.com/image_mdma.jpg",
            "https://example.com/image_sunset.jpg",
        ]

    def collect_post(self) -> NormalizedPost:
        profile = random.choice(self.profiles)
        post_text = random.choice(self.sample_posts)
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        post_id = str(uuid.uuid4())

        # Randomly add an image and simulate OCR text
        image_hashes = []
        ocr_texts = []
        urls = []
        if random.random() < 0.6: # 60% chance of having an image
            image_url = random.choice(self.sample_image_urls)
            urls.append(image_url)
            image_hashes.append(f"hash_{uuid.uuid4().hex[:10]}") # Simulate image hash
            # Simulate OCR text based on keywords in the post
            if any(keyword in post_text.lower() for keyword in DRUG_KEYWORDS):
                ocr_texts.append(f"Text from image: {random.choice(['buy now', 'best quality', 'drugs delivery'])}")
            else:
                ocr_texts.append(f"Text from image: {random.choice(['great product', 'check it out'])}")

        return NormalizedPost(
            id=str(uuid.uuid4()),
            source="instagram",
            channel_id=profile["id"],
            channel_name=profile["handle"],
            post_id=post_id,
            timestamp=timestamp,
            text=post_text,
            ocr_texts=ocr_texts,
            image_hashes=image_hashes,
            urls=urls,
            usernames=[profile["handle"]],
            raw_json={"original_post_text": post_text, "profile_info": profile}
        )

    def simulate_collection(self, num_posts: int = 10) -> List[NormalizedPost]:
        posts = []
        for _ in range(num_posts):
            posts.append(self.collect_post())
        return posts
