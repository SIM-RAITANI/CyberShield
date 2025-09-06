from dataclasses import dataclass, field
from typing import List, Optional, Dict
import datetime

@dataclass
class NormalizedPost:
    id: str
    source: str  # telegram/instagram/whatsapp
    channel_id: Optional[str]
    channel_name: Optional[str]
    post_id: str
    timestamp: str  # ISO format string
    text: str
    ocr_texts: List[str] = field(default_factory=list)
    image_hashes: List[str] = field(default_factory=list)
    urls: List[str] = field(default_factory=list)
    phones: List[str] = field(default_factory=list)
    emails: List[str] = field(default_factory=list)
    usernames: List[str] = field(default_factory=list)
    language: Optional[str] = None
    raw_json: dict = field(default_factory=dict)
    named_entities: Dict[str, List[str]] = field(default_factory=dict)
