"""
Graph search layer — OpenViking semantic search with local keyword fallback.

Provides a search interface compatible with Zep's graph.search(),
preferring OpenViking find() and falling back to local keyword matching.
"""

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..utils.logger import get_logger

logger = get_logger('mirofish.context_graph.search')


@dataclass
class SearchResult:
    """Search result — compatible with zep_tools.SearchResult."""
    facts: List[str] = field(default_factory=list)
    edges: List[Dict[str, Any]] = field(default_factory=list)
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    query: str = ''
    total_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'facts': self.facts,
            'edges': self.edges,
            'nodes': self.nodes,
            'query': self.query,
            'total_count': self.total_count,
        }

    def to_text(self) -> str:
        parts = [f"Search query: {self.query}", f"Found {self.total_count} relevant results"]
        if self.facts:
            parts.append("\n### Relevant facts:")
            for i, fact in enumerate(self.facts, 1):
                parts.append(f"{i}. {fact}")
        return "\n".join(parts)


class GraphSearch:
    """Graph semantic search, compatible with Zep's search() interface."""

    def __init__(self, ov_client):
        self.client = ov_client

    def search(self, graph_id: str, query: str, limit: int = 10,
               scope: str = 'edges') -> SearchResult:
        """
        Search for relevant information in the graph.

        Attempts OpenViking semantic search first, falling back to local keyword matching.

        Args:
            graph_id: graph ID
            query: search query
            limit: maximum number of results to return
            scope: search scope ("edges", "nodes", "both")
        """
        logger.info(f"Graph search: graph_id={graph_id}, query={query[:50]}...")

        # Attempt OpenViking semantic search
        try:
            return self._ov_search(graph_id, query, limit, scope)
        except Exception as e:
            logger.debug(f"OpenViking search unavailable, falling back to local search: {e}")
            return self._local_search(graph_id, query, limit, scope)

    def _ov_search(self, graph_id: str, query: str, limit: int,
                   scope: str) -> SearchResult:
        """Perform semantic search using OpenViking find()."""
        from .context_graph_store import _graph_dir

        graph_root = _graph_dir(graph_id)
        facts: List[str] = []
        edges_out: List[Dict[str, Any]] = []
        nodes_out: List[Dict[str, Any]] = []

        # Search edges (relationship facts)
        if scope in ('edges', 'both'):
            edges_dir = os.path.join(graph_root, 'edges')
            if os.path.isdir(edges_dir):
                results = self.client.find(query, target_uri=edges_dir)
                if results:
                    for r in results[:limit]:
                        content = self.client.read(r.uri) if hasattr(r, 'uri') else str(r)
                        if isinstance(content, dict):
                            fact = content.get('fact', '')
                            if fact:
                                facts.append(fact)
                            edges_out.append(content)

        # Search nodes (entities)
        if scope in ('nodes', 'both'):
            entities_dir = os.path.join(graph_root, 'entities')
            if os.path.isdir(entities_dir):
                results = self.client.find(query, target_uri=entities_dir)
                if results:
                    for r in results[:limit]:
                        content = self.client.read(r.uri) if hasattr(r, 'uri') else str(r)
                        if isinstance(content, dict):
                            summary = content.get('summary', '')
                            name = content.get('name', '')
                            if summary:
                                facts.append(f"[{name}]: {summary}")
                            nodes_out.append(content)

        return SearchResult(
            facts=facts, edges=edges_out, nodes=nodes_out,
            query=query, total_count=len(facts),
        )

    def _local_search(self, graph_id: str, query: str, limit: int = 10,
                      scope: str = 'edges') -> SearchResult:
        """
        Local keyword matching search (fallback).

        Reads all nodes/edges directly from the filesystem and ranks by keyword match.
        """
        from .context_graph_store import GraphStore, GraphNode, GraphEdge

        # Create a temporary store to read data (no ov_client needed for file reads)
        store = GraphStore(self.client)

        facts: List[str] = []
        edges_out: List[Dict[str, Any]] = []
        nodes_out: List[Dict[str, Any]] = []

        # Extract keywords
        query_lower = query.lower()
        keywords = [w.strip() for w in
                    query_lower.replace(',', ' ').replace('，', ' ').split()
                    if len(w.strip()) > 1]

        def match_score(text: str) -> int:
            if not text:
                return 0
            text_lower = text.lower()
            if query_lower in text_lower:
                return 100
            return sum(10 for kw in keywords if kw in text_lower)

        # Search edges
        if scope in ('edges', 'both'):
            all_edges = store.get_edges(graph_id)
            scored = [(match_score(e.fact) + match_score(e.name), e) for e in all_edges]
            scored = [(s, e) for s, e in scored if s > 0]
            scored.sort(key=lambda x: x[0], reverse=True)
            for _, edge in scored[:limit]:
                if edge.fact:
                    facts.append(edge.fact)
                edges_out.append(edge.to_dict())

        # Search nodes
        if scope in ('nodes', 'both'):
            all_nodes = store.get_nodes(graph_id)
            scored = [(match_score(n.name) + match_score(n.summary), n) for n in all_nodes]
            scored = [(s, n) for s, n in scored if s > 0]
            scored.sort(key=lambda x: x[0], reverse=True)
            for _, node in scored[:limit]:
                if node.summary:
                    facts.append(f"[{node.name}]: {node.summary}")
                nodes_out.append(node.to_dict())

        logger.info(f"Local search complete: found {len(facts)} relevant facts")
        return SearchResult(
            facts=facts, edges=edges_out, nodes=nodes_out,
            query=query, total_count=len(facts),
        )
