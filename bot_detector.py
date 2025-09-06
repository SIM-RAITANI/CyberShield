import re
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import statistics

class BotDetector:
    def __init__(self):
        self.message_patterns = defaultdict(list)  # Store message patterns by channel
        self.timing_patterns = defaultdict(list)   # Store timing patterns by channel
        self.bot_indicators = {
            'command_patterns': [
                r'^/[a-zA-Z_]+',  # Commands starting with /
                r'^!buy\s+',      # Buy commands
                r'^!price\s+',    # Price commands
                r'^!order\s+',    # Order commands
                r'^!contact\s+',  # Contact commands
                r'^!delivery\s+', # Delivery commands
                r'^!payment\s+',  # Payment commands
            ],
            'response_patterns': [
                r'^Thank you for your interest',
                r'^Please contact us at',
                r'^We have the following available',
                r'^Prices are as follows',
                r'^Delivery available',
                r'^Payment methods',
                r'^For more information',
            ],
            'bot_keywords': [
                'bot', 'automated', 'auto', 'system', 'service',
                'available 24/7', 'instant reply', 'quick response'
            ],
            'repetitive_phrases': [
                'contact us', 'dm me', 'message me', 'hit me up',
                'serious inquiries only', 'cash only', 'discreet delivery'
            ]
        }

    def analyze_message(self, message: str, channel_id: str, timestamp: str) -> Dict:
        """Analyze a single message for bot indicators"""
        analysis = {
            'is_likely_bot': False,
            'bot_confidence': 0.0,
            'indicators': [],
            'patterns_detected': []
        }
        
        confidence_score = 0.0
        indicators = []
        patterns = []
        
        # Check for command patterns
        for pattern in self.bot_indicators['command_patterns']:
            if re.search(pattern, message, re.IGNORECASE):
                confidence_score += 0.3
                indicators.append('command_pattern')
                patterns.append(f"Command pattern: {pattern}")
        
        # Check for response patterns
        for pattern in self.bot_indicators['response_patterns']:
            if re.search(pattern, message, re.IGNORECASE):
                confidence_score += 0.2
                indicators.append('response_pattern')
                patterns.append(f"Response pattern: {pattern}")
        
        # Check for bot keywords
        message_lower = message.lower()
        for keyword in self.bot_indicators['bot_keywords']:
            if keyword in message_lower:
                confidence_score += 0.15
                indicators.append('bot_keyword')
                patterns.append(f"Bot keyword: {keyword}")
        
        # Check for repetitive phrases
        for phrase in self.bot_indicators['repetitive_phrases']:
            if phrase in message_lower:
                confidence_score += 0.1
                indicators.append('repetitive_phrase')
                patterns.append(f"Repetitive phrase: {phrase}")
        
        # Check message length and structure
        if len(message) < 20:
            confidence_score += 0.1
            indicators.append('short_message')
            patterns.append("Very short message")
        
        if len(message) > 500:
            confidence_score += 0.05
            indicators.append('long_message')
            patterns.append("Very long message")
        
        # Check for excessive punctuation
        if message.count('!') > 3 or message.count('?') > 3:
            confidence_score += 0.1
            indicators.append('excessive_punctuation')
            patterns.append("Excessive punctuation")
        
        # Check for all caps
        if len(message) > 10 and message.isupper():
            confidence_score += 0.15
            indicators.append('all_caps')
            patterns.append("All caps message")
        
        # Check for phone/email patterns (common in bot responses)
        phone_pattern = r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        
        if re.search(phone_pattern, message) or re.search(email_pattern, message):
            confidence_score += 0.2
            indicators.append('contact_info')
            patterns.append("Contains contact information")
        
        # Store message for pattern analysis
        self.message_patterns[channel_id].append({
            'message': message,
            'timestamp': timestamp,
            'confidence': confidence_score
        })
        
        # Keep only last 100 messages per channel
        if len(self.message_patterns[channel_id]) > 100:
            self.message_patterns[channel_id] = self.message_patterns[channel_id][-100:]
        
        # Determine if likely bot
        analysis['is_likely_bot'] = confidence_score > 0.5
        analysis['bot_confidence'] = min(confidence_score, 1.0)
        analysis['indicators'] = list(set(indicators))
        analysis['patterns_detected'] = patterns
        
        return analysis

    def analyze_channel_patterns(self, channel_id: str) -> Dict:
        """Analyze patterns across multiple messages in a channel"""
        if channel_id not in self.message_patterns or len(self.message_patterns[channel_id]) < 5:
            return {
                'is_likely_bot_channel': False,
                'bot_confidence': 0.0,
                'indicators': [],
                'analysis': 'Insufficient data'
            }
        
        messages = self.message_patterns[channel_id]
        analysis = {
            'is_likely_bot_channel': False,
            'bot_confidence': 0.0,
            'indicators': [],
            'analysis': {}
        }
        
        confidence_scores = [msg['confidence'] for msg in messages]
        avg_confidence = statistics.mean(confidence_scores)
        
        # Check for repetitive messages
        message_texts = [msg['message'] for msg in messages]
        text_counter = Counter(message_texts)
        most_common = text_counter.most_common(1)[0]
        
        if most_common[1] > len(messages) * 0.3:  # 30% of messages are identical
            avg_confidence += 0.3
            analysis['indicators'].append('repetitive_messages')
            analysis['analysis']['repetitive_messages'] = {
                'most_common_text': most_common[0][:100] + "..." if len(most_common[0]) > 100 else most_common[0],
                'count': most_common[1],
                'percentage': (most_common[1] / len(messages)) * 100
            }
        
        # Check for timing patterns (messages sent at regular intervals)
        if len(messages) >= 10:
            timestamps = []
            for msg in messages[-20:]:  # Check last 20 messages
                try:
                    dt = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00'))
                    timestamps.append(dt.timestamp())
                except:
                    continue
            
            if len(timestamps) >= 5:
                intervals = []
                for i in range(1, len(timestamps)):
                    intervals.append(timestamps[i] - timestamps[i-1])
                
                if intervals:
                    interval_std = statistics.stdev(intervals) if len(intervals) > 1 else 0
                    interval_mean = statistics.mean(intervals)
                    
                    # Low standard deviation suggests regular timing
                    if interval_std < interval_mean * 0.2:  # Less than 20% variation
                        avg_confidence += 0.2
                        analysis['indicators'].append('regular_timing')
                        analysis['analysis']['timing_pattern'] = {
                            'mean_interval': interval_mean,
                            'std_deviation': interval_std,
                            'regularity_score': 1 - (interval_std / interval_mean) if interval_mean > 0 else 0
                        }
        
        # Check for message length consistency
        message_lengths = [len(msg['message']) for msg in messages]
        if len(message_lengths) > 5:
            length_std = statistics.stdev(message_lengths)
            length_mean = statistics.mean(message_lengths)
            
            if length_std < length_mean * 0.3:  # Very consistent message lengths
                avg_confidence += 0.15
                analysis['indicators'].append('consistent_length')
                analysis['analysis']['length_consistency'] = {
                    'mean_length': length_mean,
                    'std_deviation': length_std,
                    'consistency_score': 1 - (length_std / length_mean) if length_mean > 0 else 0
                }
        
        # Check for keyword density
        all_text = ' '.join(message_texts).lower()
        keyword_density = {}
        for keyword in self.bot_indicators['repetitive_phrases']:
            count = all_text.count(keyword)
            if count > 0:
                density = count / len(all_text.split())
                keyword_density[keyword] = density
                if density > 0.01:  # 1% density
                    avg_confidence += 0.1
        
        if keyword_density:
            analysis['analysis']['keyword_density'] = keyword_density
        
        analysis['is_likely_bot_channel'] = avg_confidence > 0.6
        analysis['bot_confidence'] = min(avg_confidence, 1.0)
        
        return analysis

    def get_bot_summary(self) -> Dict:
        """Get summary of bot detection across all channels"""
        summary = {
            'total_channels': len(self.message_patterns),
            'likely_bot_channels': 0,
            'total_messages_analyzed': 0,
            'channels': {}
        }
        
        for channel_id, messages in self.message_patterns.items():
            channel_analysis = self.analyze_channel_patterns(channel_id)
            summary['channels'][channel_id] = channel_analysis
            summary['total_messages_analyzed'] += len(messages)
            
            if channel_analysis['is_likely_bot_channel']:
                summary['likely_bot_channels'] += 1
        
        return summary

    def clear_old_data(self, max_age_hours: int = 24):
        """Clear old message data to prevent memory issues"""
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        for channel_id in list(self.message_patterns.keys()):
            filtered_messages = []
            for msg in self.message_patterns[channel_id]:
                try:
                    msg_time = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00'))
                    if msg_time > cutoff_time:
                        filtered_messages.append(msg)
                except:
                    continue
            
            if filtered_messages:
                self.message_patterns[channel_id] = filtered_messages
            else:
                del self.message_patterns[channel_id]

# Example usage
def main():
    """Example usage of BotDetector"""
    detector = BotDetector()
    
    # Simulate some messages
    test_messages = [
        ("/buy MDMA 5g", "channel1", "2024-01-01T10:00:00Z"),
        ("Thank you for your interest. Please contact us at +1234567890", "channel1", "2024-01-01T10:01:00Z"),
        ("/price cocaine", "channel1", "2024-01-01T10:02:00Z"),
        ("Prices are as follows: $100 per gram", "channel1", "2024-01-01T10:03:00Z"),
        ("Hello, how are you?", "channel2", "2024-01-01T10:04:00Z"),
    ]
    
    for message, channel, timestamp in test_messages:
        analysis = detector.analyze_message(message, channel, timestamp)
        print(f"Channel: {channel}, Message: {message[:50]}...")
        print(f"Bot Analysis: {analysis}")
        print()
    
    # Analyze channel patterns
    for channel in ["channel1", "channel2"]:
        channel_analysis = detector.analyze_channel_patterns(channel)
        print(f"Channel {channel} analysis: {channel_analysis}")
        print()
    
    # Get summary
    summary = detector.get_bot_summary()
    print(f"Bot detection summary: {summary}")

if __name__ == "__main__":
    main()
