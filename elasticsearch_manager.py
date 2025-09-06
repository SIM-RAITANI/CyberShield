from elasticsearch import Elasticsearch
from typing import List, Dict, Optional
import json
import logging
from datetime import datetime

class ElasticsearchManager:
    def __init__(self, host="localhost", port=9200, index_name="honeypot_logs"):
        self.es = None
        self.index_name = index_name
        try:
            self.es = Elasticsearch([{"host": host, "port": port}])
            if self.es.ping():
                logging.info("Connected to Elasticsearch")
                self.create_index()
            else:
                logging.warning("Elasticsearch not available, falling back to database")
                self.es = None
        except Exception as e:
            logging.error(f"Error connecting to Elasticsearch: {e}")
            self.es = None

    def create_index(self):
        if not self.es:
            return
            
        try:
            # Check if index exists
            if not self.es.indices.exists(index=self.index_name):
                # Create index with mapping
                mapping = {
                    "mappings": {
                        "properties": {
                            "message": {"type": "text", "analyzer": "standard"},
                            "ip": {"type": "keyword"},
                            "user_agent": {"type": "text"},
                            "referrer": {"type": "keyword"},
                            "time": {"type": "date"},
                            "timestamp": {"type": "date"},
                            "keywords": {"type": "keyword"},
                            "phones": {"type": "keyword"},
                            "emails": {"type": "keyword"},
                            "urls": {"type": "keyword"},
                            "flagged": {"type": "boolean"},
                            "confidence": {"type": "float"},
                            "reason": {"type": "text"},
                            "intent": {"type": "keyword"},
                            "source": {"type": "keyword"},
                            "channel_id": {"type": "keyword"},
                            "channel_name": {"type": "text"},
                            "drug_terms": {"type": "keyword"},
                            "named_entities": {"type": "object"},
                            "created_at": {"type": "date"}
                        }
                    }
                }
                self.es.indices.create(index=self.index_name, body=mapping)
                logging.info(f"Created Elasticsearch index: {self.index_name}")
        except Exception as e:
            logging.error(f"Error creating Elasticsearch index: {e}")

    def index_log(self, log_entry: Dict) -> bool:
        if not self.es:
            return False
            
        try:
            # Add timestamp for Elasticsearch
            log_entry["created_at"] = datetime.now().isoformat()
            
            # Index the document
            result = self.es.index(
                index=self.index_name,
                body=log_entry
            )
            return result.get("result") in ["created", "updated"]
        except Exception as e:
            logging.error(f"Error indexing log to Elasticsearch: {e}")
            return False

    def search_logs(self, query: str, size: int = 50) -> List[Dict]:
        if not self.es:
            return []
            
        try:
            search_body = {
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["message", "keywords", "reason", "channel_name"]
                    }
                },
                "sort": [{"created_at": {"order": "desc"}}],
                "size": size
            }
            
            result = self.es.search(index=self.index_name, body=search_body)
            hits = result.get("hits", {}).get("hits", [])
            
            return [hit["_source"] for hit in hits]
        except Exception as e:
            logging.error(f"Error searching Elasticsearch: {e}")
            return []

    def search_by_keywords(self, keywords: List[str], size: int = 50) -> List[Dict]:
        if not self.es:
            return []
            
        try:
            search_body = {
                "query": {
                    "terms": {
                        "keywords": keywords
                    }
                },
                "sort": [{"created_at": {"order": "desc"}}],
                "size": size
            }
            
            result = self.es.search(index=self.index_name, body=search_body)
            hits = result.get("hits", {}).get("hits", [])
            
            return [hit["_source"] for hit in hits]
        except Exception as e:
            logging.error(f"Error searching by keywords in Elasticsearch: {e}")
            return []

    def search_flagged_only(self, size: int = 50) -> List[Dict]:
        if not self.es:
            return []
            
        try:
            search_body = {
                "query": {
                    "term": {
                        "flagged": True
                    }
                },
                "sort": [{"created_at": {"order": "desc"}}],
                "size": size
            }
            
            result = self.es.search(index=self.index_name, body=search_body)
            hits = result.get("hits", {}).get("hits", [])
            
            return [hit["_source"] for hit in hits]
        except Exception as e:
            logging.error(f"Error searching flagged messages in Elasticsearch: {e}")
            return []

    def get_keyword_aggregations(self, size: int = 20) -> Dict[str, int]:
        if not self.es:
            return {}
            
        try:
            search_body = {
                "size": 0,
                "aggs": {
                    "keywords": {
                        "terms": {
                            "field": "keywords",
                            "size": size
                        }
                    }
                }
            }
            
            result = self.es.search(index=self.index_name, body=search_body)
            buckets = result.get("aggregations", {}).get("keywords", {}).get("buckets", [])
            
            return {bucket["key"]: bucket["doc_count"] for bucket in buckets}
        except Exception as e:
            logging.error(f"Error getting keyword aggregations from Elasticsearch: {e}")
            return {}

    def get_stats(self) -> Dict:
        if not self.es:
            return {}
            
        try:
            # Get total count
            total_result = self.es.count(index=self.index_name)
            total_count = total_result.get("count", 0)
            
            # Get flagged count
            flagged_result = self.es.count(
                index=self.index_name,
                body={"query": {"term": {"flagged": True}}}
            )
            flagged_count = flagged_result.get("count", 0)
            
            # Get unique IPs count
            unique_ips_result = self.es.search(
                index=self.index_name,
                body={
                    "size": 0,
                    "aggs": {
                        "unique_ips": {
                            "cardinality": {
                                "field": "ip"
                            }
                        }
                    }
                }
            )
            unique_ips = unique_ips_result.get("aggregations", {}).get("unique_ips", {}).get("value", 0)
            
            return {
                "total_messages": total_count,
                "flagged_count": flagged_count,
                "unique_ips": unique_ips
            }
        except Exception as e:
            logging.error(f"Error getting stats from Elasticsearch: {e}")
            return {}

    def delete_index(self):
        if not self.es:
            return
            
        try:
            if self.es.indices.exists(index=self.index_name):
                self.es.indices.delete(index=self.index_name)
                logging.info(f"Deleted Elasticsearch index: {self.index_name}")
        except Exception as e:
            logging.error(f"Error deleting Elasticsearch index: {e}")
