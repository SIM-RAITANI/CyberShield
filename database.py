import psycopg2
from psycopg2.extras import RealDictCursor
import json
from typing import List, Dict, Optional
from datetime import datetime
import logging

class DatabaseManager:
    def __init__(self, host="localhost", port=5432, database="honeypot_db", user="postgres", password="password"):
        self.connection_params = {
            "host": host,
            "port": port,
            "database": database,
            "user": user,
            "password": password
        }
        self.conn = None
        # Try to connect but don't block if it fails
        try:
            self.connect()
            if self.conn:
                self.create_tables()
        except Exception as e:
            logging.warning(f"Database initialization failed, using in-memory storage: {e}")
            self.conn = None

    def connect(self):
        try:
            self.conn = psycopg2.connect(**self.connection_params)
            logging.info("Connected to PostgreSQL database")
        except Exception as e:
            logging.warning(f"PostgreSQL not available, using in-memory storage: {e}")
            # Fallback to in-memory storage if database connection fails
            self.conn = None

    def create_tables(self):
        if not self.conn:
            return
            
        try:
            cursor = self.conn.cursor()
            
            # Create logs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    id SERIAL PRIMARY KEY,
                    message TEXT NOT NULL,
                    ip VARCHAR(45),
                    user_agent TEXT,
                    referrer TEXT,
                    time TIMESTAMP,
                    timestamp TIMESTAMP,
                    keywords JSONB,
                    phones JSONB,
                    emails JSONB,
                    urls JSONB,
                    flagged BOOLEAN DEFAULT FALSE,
                    confidence FLOAT,
                    reason TEXT,
                    intent VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create flagged_messages table (subset of logs)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS flagged_messages (
                    id SERIAL PRIMARY KEY,
                    log_id INTEGER REFERENCES logs(id),
                    message TEXT NOT NULL,
                    ip VARCHAR(45),
                    time TIMESTAMP,
                    keywords JSONB,
                    confidence FLOAT,
                    reason TEXT,
                    intent VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create keyword_stats table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keyword_stats (
                    id SERIAL PRIMARY KEY,
                    keyword VARCHAR(100) UNIQUE NOT NULL,
                    count INTEGER DEFAULT 1,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create normalized_posts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS normalized_posts (
                    id SERIAL PRIMARY KEY,
                    post_id VARCHAR(100) UNIQUE NOT NULL,
                    source VARCHAR(50),
                    channel_id VARCHAR(100),
                    channel_name VARCHAR(200),
                    timestamp TIMESTAMP,
                    text TEXT,
                    ocr_texts JSONB,
                    image_hashes JSONB,
                    urls JSONB,
                    phones JSONB,
                    emails JSONB,
                    usernames JSONB,
                    language VARCHAR(10),
                    named_entities JSONB,
                    raw_json JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.conn.commit()
            cursor.close()
            logging.info("Database tables created successfully")
            
        except Exception as e:
            logging.error(f"Error creating tables: {e}")
            self.conn.rollback()

    def insert_log(self, log_entry: Dict) -> Optional[int]:
        if not self.conn:
            return None
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO logs (message, ip, user_agent, referrer, time, timestamp, 
                                keywords, phones, emails, urls, flagged, confidence, reason, intent)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                log_entry.get("message"),
                log_entry.get("ip"),
                log_entry.get("user_agent"),
                log_entry.get("referrer"),
                log_entry.get("time"),
                log_entry.get("timestamp"),
                json.dumps(log_entry.get("keywords", [])),
                json.dumps(log_entry.get("phones", [])),
                json.dumps(log_entry.get("emails", [])),
                json.dumps(log_entry.get("urls", [])),
                log_entry.get("flagged", False),
                log_entry.get("confidence"),
                log_entry.get("reason"),
                log_entry.get("intent")
            ))
            
            log_id = cursor.fetchone()[0]
            
            # If flagged, also insert into flagged_messages
            if log_entry.get("flagged", False):
                cursor.execute("""
                    INSERT INTO flagged_messages (log_id, message, ip, time, keywords, confidence, reason, intent)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    log_id,
                    log_entry.get("message"),
                    log_entry.get("ip"),
                    log_entry.get("time"),
                    json.dumps(log_entry.get("keywords", [])),
                    log_entry.get("confidence"),
                    log_entry.get("reason"),
                    log_entry.get("intent")
                ))
            
            # Update keyword stats
            for keyword in log_entry.get("keywords", []):
                cursor.execute("""
                    INSERT INTO keyword_stats (keyword, count) 
                    VALUES (%s, 1)
                    ON CONFLICT (keyword) 
                    DO UPDATE SET count = keyword_stats.count + 1, last_seen = CURRENT_TIMESTAMP
                """, (keyword,))
            
            self.conn.commit()
            cursor.close()
            return log_id
            
        except Exception as e:
            logging.error(f"Error inserting log: {e}")
            self.conn.rollback()
            return None

    def insert_normalized_post(self, post) -> Optional[int]:
        if not self.conn:
            return None
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO normalized_posts (post_id, source, channel_id, channel_name, timestamp, 
                                            text, ocr_texts, image_hashes, urls, phones, emails, 
                                            usernames, language, named_entities, raw_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (post_id) DO NOTHING
                RETURNING id
            """, (
                post.id,
                post.source,
                post.channel_id,
                post.channel_name,
                post.timestamp,
                post.text,
                json.dumps(post.ocr_texts),
                json.dumps(post.image_hashes),
                json.dumps(post.urls),
                json.dumps(post.phones),
                json.dumps(post.emails),
                json.dumps(post.usernames),
                post.language,
                json.dumps(post.named_entities),
                json.dumps(post.raw_json)
            ))
            
            result = cursor.fetchone()
            post_id = result[0] if result else None
            
            self.conn.commit()
            cursor.close()
            return post_id
            
        except Exception as e:
            logging.error(f"Error inserting normalized post: {e}")
            self.conn.rollback()
            return None

    def get_logs(self, limit: int = 50) -> List[Dict]:
        if not self.conn:
            return []
            
        try:
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT * FROM logs 
                ORDER BY created_at DESC 
                LIMIT %s
            """, (limit,))
            
            logs = cursor.fetchall()
            cursor.close()
            
            # Convert to list of dicts and parse JSON fields
            result = []
            for log in logs:
                log_dict = dict(log)
                log_dict['keywords'] = json.loads(log_dict['keywords']) if log_dict['keywords'] else []
                log_dict['phones'] = json.loads(log_dict['phones']) if log_dict['phones'] else []
                log_dict['emails'] = json.loads(log_dict['emails']) if log_dict['emails'] else []
                log_dict['urls'] = json.loads(log_dict['urls']) if log_dict['urls'] else []
                result.append(log_dict)
            
            return result
            
        except Exception as e:
            logging.error(f"Error getting logs: {e}")
            return []

    def get_flagged_messages(self, limit: int = 50) -> List[Dict]:
        if not self.conn:
            return []
            
        try:
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT * FROM flagged_messages 
                ORDER BY created_at DESC 
                LIMIT %s
            """, (limit,))
            
            flagged = cursor.fetchall()
            cursor.close()
            
            # Convert to list of dicts and parse JSON fields
            result = []
            for msg in flagged:
                msg_dict = dict(msg)
                msg_dict['keywords'] = json.loads(msg_dict['keywords']) if msg_dict['keywords'] else []
                result.append(msg_dict)
            
            return result
            
        except Exception as e:
            logging.error(f"Error getting flagged messages: {e}")
            return []

    def get_keyword_stats(self) -> Dict[str, int]:
        if not self.conn:
            return {}
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT keyword, count FROM keyword_stats 
                ORDER BY count DESC 
                LIMIT 20
            """)
            
            stats = cursor.fetchall()
            cursor.close()
            
            return {keyword: count for keyword, count in stats}
            
        except Exception as e:
            logging.error(f"Error getting keyword stats: {e}")
            return {}

    def get_normalized_posts(self, limit: int = 50) -> List[Dict]:
        if not self.conn:
            return []
            
        try:
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT * FROM normalized_posts 
                ORDER BY created_at DESC 
                LIMIT %s
            """, (limit,))
            
            posts = cursor.fetchall()
            cursor.close()
            
            # Convert to list of dicts and parse JSON fields
            result = []
            for post in posts:
                post_dict = dict(post)
                # Parse all JSON fields
                for field in ['ocr_texts', 'image_hashes', 'urls', 'phones', 'emails', 'usernames', 'named_entities', 'raw_json']:
                    if post_dict[field]:
                        post_dict[field] = json.loads(post_dict[field])
                    else:
                        post_dict[field] = [] if field != 'raw_json' else {}
                result.append(post_dict)
            
            return result
            
        except Exception as e:
            logging.error(f"Error getting normalized posts: {e}")
            return []

    def get_unique_ips_count(self) -> int:
        if not self.conn:
            return 0
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(DISTINCT ip) FROM logs")
            count = cursor.fetchone()[0]
            cursor.close()
            return count
        except Exception as e:
            logging.error(f"Error getting unique IPs count: {e}")
            return 0

    def close(self):
        if self.conn:
            self.conn.close()
            logging.info("Database connection closed")
