from neo4j import GraphDatabase
from typing import List, Dict, Optional
import logging
from datetime import datetime

class Neo4jManager:
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="password"):
        self.driver = None
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            logging.info("Connected to Neo4j database")
        except Exception as e:
            logging.error(f"Error connecting to Neo4j: {e}")
            self.driver = None

    def close(self):
        if self.driver:
            self.driver.close()

    def create_constraints(self):
        if not self.driver:
            return
            
        try:
            with self.driver.session() as session:
                # Create constraints for better performance
                session.run("CREATE CONSTRAINT post_id_unique IF NOT EXISTS FOR (p:Post) REQUIRE p.id IS UNIQUE")
                session.run("CREATE CONSTRAINT channel_id_unique IF NOT EXISTS FOR (c:Channel) REQUIRE c.id IS UNIQUE")
                session.run("CREATE CONSTRAINT phone_unique IF NOT EXISTS FOR (ph:PhoneNumber) REQUIRE ph.number IS UNIQUE")
                session.run("CREATE CONSTRAINT email_unique IF NOT EXISTS FOR (e:Email) REQUIRE e.address IS UNIQUE")
                session.run("CREATE CONSTRAINT url_unique IF NOT EXISTS FOR (u:URL) REQUIRE u.url IS UNIQUE")
                session.run("CREATE CONSTRAINT account_unique IF NOT EXISTS FOR (a:Account) REQUIRE a.handle IS UNIQUE")
                session.run("CREATE CONSTRAINT keyword_unique IF NOT EXISTS FOR (k:DrugKeyword) REQUIRE k.term IS UNIQUE")
                logging.info("Neo4j constraints created successfully")
        except Exception as e:
            logging.error(f"Error creating Neo4j constraints: {e}")

    def link_entities_from_post(self, post, analysis_result: Dict):
        if not self.driver:
            return
            
        try:
            with self.driver.session() as session:
                # Create or update post node
                session.run("""
                    MERGE (p:Post {id: $post_id})
                    SET p.source = $source,
                        p.timestamp = $timestamp,
                        p.text = $text,
                        p.text_snippet = $text_snippet,
                        p.flagged = $flagged,
                        p.confidence = $confidence,
                        p.reason = $reason,
                        p.intent = $intent,
                        p.updated_at = datetime()
                """, 
                post_id=post.id,
                source=post.source,
                timestamp=post.timestamp,
                text=post.text,
                text_snippet=post.text[:100],
                flagged=analysis_result.get("is_drug_related", False),
                confidence=analysis_result.get("confidence", 0.0),
                reason=analysis_result.get("reason", ""),
                intent=analysis_result.get("intent", "unknown")
                )

                # Create or update channel node
                if post.channel_id and post.channel_name:
                    session.run("""
                        MERGE (c:Channel {id: $channel_id})
                        SET c.name = $channel_name,
                            c.platform = $platform,
                            c.updated_at = datetime()
                        MERGE (c)-[:POSTED]->(p:Post {id: $post_id})
                    """,
                    channel_id=f"{post.source}_{post.channel_id}",
                    channel_name=post.channel_name,
                    platform=post.source,
                    post_id=post.id
                    )

                # Link phone numbers
                for phone in post.phones:
                    session.run("""
                        MERGE (ph:PhoneNumber {number: $phone})
                        SET ph.updated_at = datetime()
                        MERGE (p:Post {id: $post_id})-[:MENTIONS_PHONE]->(ph)
                    """, phone=phone, post_id=post.id)

                # Link emails
                for email in post.emails:
                    session.run("""
                        MERGE (e:Email {address: $email})
                        SET e.updated_at = datetime()
                        MERGE (p:Post {id: $post_id})-[:MENTIONS_EMAIL]->(e)
                    """, email=email, post_id=post.id)

                # Link URLs
                for url in post.urls:
                    session.run("""
                        MERGE (u:URL {url: $url})
                        SET u.updated_at = datetime()
                        MERGE (p:Post {id: $post_id})-[:CONTAINS_URL]->(u)
                    """, url=url, post_id=post.id)

                # Link usernames/accounts
                for username in post.usernames:
                    session.run("""
                        MERGE (a:Account {handle: $username})
                        SET a.platform = $platform,
                            a.updated_at = datetime()
                        MERGE (p:Post {id: $post_id})-[:MENTIONS_ACCOUNT]->(a)
                    """, username=username, platform=post.source, post_id=post.id)

                # Link drug keywords
                for term in analysis_result.get("drug_terms", []) + post.raw_json.get("detected_keywords", []):
                    session.run("""
                        MERGE (k:DrugKeyword {term: $term})
                        SET k.updated_at = datetime()
                        MERGE (p:Post {id: $post_id})-[:CONTAINS_KEYWORD]->(k)
                    """, term=term.lower(), post_id=post.id)

                # Link flagged activity to channel
                if analysis_result.get("is_drug_related", False) and post.channel_id:
                    session.run("""
                        MATCH (c:Channel {id: $channel_id})
                        MATCH (p:Post {id: $post_id})
                        MERGE (c)-[:HAS_FLAGGED_ACTIVITY {
                            confidence: $confidence,
                            reason: $reason,
                            timestamp: $timestamp
                        }]->(p)
                    """,
                    channel_id=f"{post.source}_{post.channel_id}",
                    post_id=post.id,
                    confidence=analysis_result.get("confidence", 0.0),
                    reason=analysis_result.get("reason", ""),
                    timestamp=post.timestamp
                    )

        except Exception as e:
            logging.error(f"Error linking entities in Neo4j: {e}")

    def get_graph_data(self) -> Dict:
        if not self.driver:
            return {"nodes": [], "edges": []}
            
        try:
            with self.driver.session() as session:
                # Get all nodes
                nodes_result = session.run("""
                    MATCH (n)
                    RETURN n, labels(n) as node_type
                    LIMIT 100
                """)
                
                nodes = []
                node_id_map = {}
                node_counter = 0
                
                for record in nodes_result:
                    node = record["n"]
                    node_type = record["node_type"][0] if record["node_type"] else "Unknown"
                    
                    # Create a simple ID for the node
                    node_id = f"n{node_counter}"
                    node_id_map[node.id] = node_id
                    node_counter += 1
                    
                    # Extract properties
                    properties = dict(node)
                    identifier = properties.get("id", properties.get("number", properties.get("address", properties.get("url", properties.get("handle", properties.get("term", "unknown"))))))
                    
                    nodes.append({
                        "id": node_id,
                        "type": node_type,
                        "identifier": identifier,
                        "properties": properties
                    })
                
                # Get all relationships
                edges_result = session.run("""
                    MATCH (a)-[r]->(b)
                    RETURN a, r, b
                    LIMIT 200
                """)
                
                edges = []
                for record in edges_result:
                    start_node = record["a"]
                    relationship = record["r"]
                    end_node = record["b"]
                    
                    start_id = node_id_map.get(start_node.id)
                    end_id = node_id_map.get(end_node.id)
                    
                    if start_id and end_id:
                        edges.append({
                            "source": start_id,
                            "target": end_id,
                            "type": relationship.type,
                            "properties": dict(relationship)
                        })
                
                return {"nodes": nodes, "edges": edges}
                
        except Exception as e:
            logging.error(f"Error getting graph data from Neo4j: {e}")
            return {"nodes": [], "edges": []}

    def get_related_entities(self, node_id: str) -> List[Dict]:
        if not self.driver:
            return []
            
        try:
            with self.driver.session() as session:
                result = session.run("""
                    MATCH (n {id: $node_id})-[r]-(related)
                    RETURN related, r, labels(related) as node_type
                    LIMIT 50
                """, node_id=node_id)
                
                related = []
                for record in result:
                    related_node = record["related"]
                    relationship = record["r"]
                    node_type = record["node_type"][0] if record["node_type"] else "Unknown"
                    
                    related.append({
                        "node": {
                            "id": related_node.id,
                            "type": node_type,
                            "properties": dict(related_node)
                        },
                        "relationship": relationship.type,
                        "properties": dict(relationship)
                    })
                
                return related
                
        except Exception as e:
            logging.error(f"Error getting related entities from Neo4j: {e}")
            return []

    def search_by_keywords(self, keywords: List[str]) -> List[Dict]:
        if not self.driver:
            return []
            
        try:
            with self.driver.session() as session:
                result = session.run("""
                    MATCH (p:Post)-[:CONTAINS_KEYWORD]->(k:DrugKeyword)
                    WHERE k.term IN $keywords
                    RETURN p, k
                    ORDER BY p.timestamp DESC
                    LIMIT 50
                """, keywords=keywords)
                
                posts = []
                for record in result:
                    post = record["p"]
                    keyword = record["k"]
                    posts.append({
                        "post": dict(post),
                        "matched_keyword": keyword.term
                    })
                
                return posts
                
        except Exception as e:
            logging.error(f"Error searching by keywords in Neo4j: {e}")
            return []

    def get_flagged_posts(self, limit: int = 50) -> List[Dict]:
        if not self.driver:
            return []
            
        try:
            with self.driver.session() as session:
                result = session.run("""
                    MATCH (p:Post)
                    WHERE p.flagged = true
                    RETURN p
                    ORDER BY p.timestamp DESC
                    LIMIT $limit
                """, limit=limit)
                
                posts = []
                for record in result:
                    post = record["p"]
                    posts.append(dict(post))
                
                return posts
                
        except Exception as e:
            logging.error(f"Error getting flagged posts from Neo4j: {e}")
            return []

    def clear_database(self):
        if not self.driver:
            return
            
        try:
            with self.driver.session() as session:
                session.run("MATCH (n) DETACH DELETE n")
                logging.info("Neo4j database cleared")
        except Exception as e:
            logging.error(f"Error clearing Neo4j database: {e}")
