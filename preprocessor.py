import re
from typing import List

from models import NormalizedPost
from config import DRUG_KEYWORDS, NER_PATTERNS # Import NER_PATTERNS

class Preprocessor:
    def __init__(self):
        # Regex for phone numbers (simple for now, can be improved)
        self.phone_regex = re.compile(r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[--.\s]?\d{3}[-.\s]?\d{4}\b')
        # Regex for emails
        self.email_regex = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        # Regex for URLs
        self.url_regex = re.compile(r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+')
        
        self.ner_compilers = {}
        for entity_type, patterns in NER_PATTERNS.items():
            self.ner_compilers[entity_type] = [re.compile(p, re.IGNORECASE) for p in patterns]

    def extract_entities(self, text: str):
        extracted = {
            "PHONE_NUMBER": [],
            "EMAIL": [],
            "URL": [],
            "DRUG_NAME": [],
            "TELEGRAM_HANDLE": [],
            "LOCATION": [],
            "PAYMENT_HANDLE": []
        }

        # Use the existing phone, email, URL regex for initial extraction
        extracted["PHONE_NUMBER"].extend(self.phone_regex.findall(text))
        extracted["EMAIL"].extend(self.email_regex.findall(text))
        extracted["URL"].extend(self.url_regex.findall(text))

        # Use NER_PATTERNS for other entity types
        for entity_type, compilers in self.ner_compilers.items():
            if entity_type not in ["PHONE_NUMBER", "EMAIL", "URL"]: # Already handled above
                for compiler in compilers:
                    extracted[entity_type].extend(compiler.findall(text))
        
        # Clean and deduplicate
        for entity_type in extracted:
            extracted[entity_type] = list(set([e.strip() for e in extracted[entity_type] if e.strip()]))

        return extracted

    def detect_keywords(self, text: str) -> List[str]:
        detected = []
        text_lower = text.lower()
        for keyword in DRUG_KEYWORDS:
            if keyword in text_lower:
                detected.append(keyword)
        return detected

    def process_post(self, post: NormalizedPost) -> NormalizedPost:
        # Combine main text and OCR text for analysis
        full_text_for_analysis = post.text
        if post.ocr_texts:
            full_text_for_analysis += " " + " ".join(post.ocr_texts)

        # Basic text cleaning (can be expanded)
        cleaned_text = full_text_for_analysis.strip()

        # Extract all entities
        extracted_named_entities = self.extract_entities(cleaned_text)
        post.named_entities = extracted_named_entities

        # Populate basic fields from named entities (for backward compatibility / convenience)
        post.phones.extend(extracted_named_entities.get("PHONE_NUMBER", []))
        post.emails.extend(extracted_named_entities.get("EMAIL", []))
        post.urls.extend(extracted_named_entities.get("URL", []))
        post.usernames.extend(extracted_named_entities.get("TELEGRAM_HANDLE", []))
        
        # Deduplicate entities in posts
        post.phones = list(set(post.phones))
        post.emails = list(set(post.emails))
        post.urls = list(set(post.urls))
        post.usernames = list(set(post.usernames))

        # Keyword detection
        post.raw_json["detected_keywords"] = self.detect_keywords(cleaned_text)

        return post
