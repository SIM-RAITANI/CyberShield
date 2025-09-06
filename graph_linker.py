from typing import Dict, List, Any
from collections import defaultdict

class GraphLinker:
    def __init__(self):
        self.nodes = {}
        self.edges = defaultdict(list)
        self.next_node_id = 0

    def _get_or_create_node(self, node_type: str, identifier: str, properties: Dict = None) -> int:
        node_key = (node_type, identifier)
        if node_key not in self.nodes:
            node_id = self.next_node_id
            self.next_node_id += 1
            self.nodes[node_key] = {"id": node_id, "type": node_type, "identifier": identifier, "properties": properties or {}}
            return node_id
        return self.nodes[node_key]["id"]

    def add_edge(self, source_node_id: int, target_node_id: int, edge_type: str, properties: Dict = None):
        edge = {"type": edge_type, "source": source_node_id, "target": target_node_id, "properties": properties or {}}
        self.edges[source_node_id].append(edge)
        # For undirected or bidirectional relationships, add the reverse edge
        # self.edges[target_node_id].append(edge)

    def link_entities_from_post(self, post: Any, analysis_result: Dict):
        # Create a node for the post itself
        post_node_id = self._get_or_create_node("Post", post.id, {"source": post.source, "timestamp": post.timestamp, "text_snippet": post.text[:100]})

        # Create a node for the channel/profile
        if post.channel_id and post.channel_name:
            channel_node_id = self._get_or_create_node("Channel", f"{post.source}_{post.channel_id}", {"name": post.channel_name, "platform": post.source})
            self.add_edge(channel_node_id, post_node_id, "POSTED")

        # Link phones
        for phone in post.phones:
            phone_node_id = self._get_or_create_node("PhoneNumber", phone)
            self.add_edge(post_node_id, phone_node_id, "MENTIONS_PHONE")

        # Link emails
        for email in post.emails:
            email_node_id = self._get_or_create_node("Email", email)
            self.add_edge(post_node_id, email_node_id, "MENTIONS_EMAIL")

        # Link URLs
        for url in post.urls:
            url_node_id = self._get_or_create_node("URL", url)
            self.add_edge(post_node_id, url_node_id, "CONTAINS_URL")

        # Link usernames (if applicable)
        for username in post.usernames:
            username_node_id = self._get_or_create_node("Account", f"{post.source}_{username}", {"platform": post.source, "handle": username})
            self.add_edge(post_node_id, username_node_id, "MENTIONS_ACCOUNT")

        # Link keywords/drug terms (can be represented as tags or entities)
        for term in analysis_result.get("drug_terms", []) + post.raw_json.get("detected_keywords",[]):
            term_node_id = self._get_or_create_node("DrugKeyword", term.lower())
            self.add_edge(post_node_id, term_node_id, "CONTAINS_KEYWORD")
        
        # If the post is flagged, add an edge from the channel to a 'FlaggedActivity' node or directly to the post
        if analysis_result["is_drug_related"] and post.channel_id:
            channel_node_id = self._get_or_create_node("Channel", f"{post.source}_{post.channel_id}")
            flag_props = {"confidence": analysis_result["confidence"], "reason": analysis_result["reason"], "timestamp": post.timestamp}
            self.add_edge(channel_node_id, post_node_id, "HAS_FLAGGED_ACTIVITY", flag_props)

    def get_graph_data(self) -> Dict:
        # Convert nodes dictionary to a list of node objects for easier consumption
        nodes_list = list(self.nodes.values())
        # Convert edges defaultdict to a more standard list of edges
        edges_list = []
        for source_id, outgoing_edges in self.edges.items():
            for edge in outgoing_edges:
                edges_list.append(edge)

        return {"nodes": nodes_list, "edges": edges_list}

    def get_related_entities(self, node_id: int) -> List[Dict]:
        related = []
        # Find direct connections
        for edge in self.edges[node_id]:
            target_node = next((n for n_key, n in self.nodes.items() if n["id"] == edge["target"]), None)
            if target_node:
                related.append({"node": target_node, "relationship": edge["type"], "direction": "outgoing"})
        # Find incoming connections (less efficient without reverse edges)
        for source_id, outgoing_edges in self.edges.items():
            for edge in outgoing_edges:
                if edge["target"] == node_id:
                    source_node = next((n for n_key, n in self.nodes.items() if n["id"] == source_id), None)
                    if source_node:
                        related.append({"node": source_node, "relationship": edge["type"], "direction": "incoming"})
        return related

    def reset_graph(self):
        self.nodes = {}
        self.edges = defaultdict(list)
        self.next_node_id = 0

    def to_mermaid(self) -> str:
        mermaid_lines = ["graph TD"]
        node_id_to_mermaid_id = {}
        for node_key, node in self.nodes.items():
            mermaid_id = f"n{node['id']}"
            node_id_to_mermaid_id[node['id']] = mermaid_id
            node_label = f"{node['type']}: {node['identifier'][:20]}..." if len(node['identifier']) > 20 else f"{node['type']}: {node['identifier']}"
            mermaid_lines.append(f"    {mermaid_id}[\"{node_label}\"]")
        
        for source_id, outgoing_edges in self.edges.items():
            for edge in outgoing_edges:
                source_mermaid_id = node_id_to_mermaid_id.get(source_id, f"n{source_id}")
                target_mermaid_id = node_id_to_mermaid_id.get(edge['target'], f"n{edge['target']}")
                mermaid_lines.append(f"    {source_mermaid_id} -->|{edge['type']}| {target_mermaid_id}")
        
        return "\n".join(mermaid_lines)
