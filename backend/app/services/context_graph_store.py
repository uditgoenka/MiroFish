"""
Graph data storage layer — manages nodes and edges using the OpenViking filesystem.

Maps graph concepts (nodes, edges, ontology) to OpenViking directory/file structures:
  viking://resources/{graph_id}/
    ├── ontology.json          # ontology definition
    ├── entities/{name}.json   # entity nodes
    ├── edges/{uuid}.json      # relationship edges
    └── episodes/{n}.txt       # raw text segments
"""

import hashlib
import json
import os
import threading
import uuid as uuid_mod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from ..config import Config
from ..utils.logger import get_logger

logger = get_logger('mirofish.context_graph.store')


# ---------------------------------------------------------------------------
# Data classes — interface-compatible with Zep's NodeInfo / EdgeInfo
# ---------------------------------------------------------------------------

@dataclass
class GraphNode:
    """Graph node (entity)."""
    uuid: str
    name: str
    labels: List[str] = field(default_factory=lambda: ['Entity'])
    summary: str = ''
    attributes: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'uuid': self.uuid,
            'name': self.name,
            'labels': self.labels,
            'summary': self.summary,
            'attributes': self.attributes,
            'created_at': self.created_at,
        }


@dataclass
class GraphEdge:
    """Graph edge (relationship)."""
    uuid: str
    name: str
    fact: str
    source_node_uuid: str
    target_node_uuid: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    valid_at: Optional[str] = None
    invalid_at: Optional[str] = None
    expired_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'uuid': self.uuid,
            'name': self.name,
            'fact': self.fact,
            'source_node_uuid': self.source_node_uuid,
            'target_node_uuid': self.target_node_uuid,
            'attributes': self.attributes,
            'created_at': self.created_at,
            'valid_at': self.valid_at,
            'invalid_at': self.invalid_at,
            'expired_at': self.expired_at,
        }


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def _deterministic_uuid(text: str) -> str:
    """Generate a deterministic UUID from text content (16 hex characters)."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def _graph_dir(graph_id: str) -> str:
    """Return the root directory path for a graph on the local filesystem."""
    return os.path.join(Config.OPENVIKING_DATA_PATH, 'graphs', graph_id)


# ---------------------------------------------------------------------------
# GraphStore — graph CRUD operations
# ---------------------------------------------------------------------------

class GraphStore:
    """Graph data storage backed by the local filesystem."""

    def __init__(self, ov_client):
        self.client = ov_client
        self._write_lock = threading.Lock()

    # ---- Graph lifecycle ----

    def create_graph(self, graph_id: str, name: str = '') -> str:
        """Create the graph directory structure and return the graph_id."""
        root = _graph_dir(graph_id)
        for sub in ('entities', 'edges', 'episodes'):
            os.makedirs(os.path.join(root, sub), exist_ok=True)

        # Write metadata
        meta = {'graph_id': graph_id, 'name': name,
                'created_at': datetime.now(datetime.now().astimezone().tzinfo).isoformat()}
        self._write_json(os.path.join(root, 'meta.json'), meta)
        logger.info(f"Graph created: {graph_id}")
        return graph_id

    def delete_graph(self, graph_id: str):
        """Delete the entire graph directory."""
        import shutil
        root = _graph_dir(graph_id)
        if os.path.isdir(root):
            shutil.rmtree(root)
            logger.info(f"Graph deleted: {graph_id}")

    # ---- Ontology ----

    def save_ontology(self, graph_id: str, ontology: Dict[str, Any]):
        """Save the ontology definition as a JSON file."""
        path = os.path.join(_graph_dir(graph_id), 'ontology.json')
        self._write_json(path, ontology)
        logger.info(f"Ontology saved: {graph_id}")

    def get_ontology(self, graph_id: str) -> Optional[Dict[str, Any]]:
        """Read the ontology definition."""
        path = os.path.join(_graph_dir(graph_id), 'ontology.json')
        return self._read_json(path)

    # ---- Node CRUD ----

    def add_node(self, graph_id: str, node: GraphNode):
        """Write a single node file."""
        path = os.path.join(_graph_dir(graph_id), 'entities', f'{node.uuid}.json')
        self._write_json(path, node.to_dict())

    def get_node(self, graph_id: str, node_uuid: str) -> Optional[GraphNode]:
        """Read a node by UUID."""
        path = os.path.join(_graph_dir(graph_id), 'entities', f'{node_uuid}.json')
        data = self._read_json(path)
        if data is None:
            return None
        return GraphNode(**{k: data.get(k, v) for k, v in GraphNode.__dataclass_fields__.items()
                           if k in data or k in ('labels', 'attributes')})

    def get_nodes(self, graph_id: str) -> List[GraphNode]:
        """Get all nodes in the graph."""
        entities_dir = os.path.join(_graph_dir(graph_id), 'entities')
        if not os.path.isdir(entities_dir):
            return []
        nodes = []
        for fname in os.listdir(entities_dir):
            if not fname.endswith('.json'):
                continue
            data = self._read_json(os.path.join(entities_dir, fname))
            if data:
                nodes.append(GraphNode(
                    uuid=data.get('uuid', ''),
                    name=data.get('name', ''),
                    labels=data.get('labels', ['Entity']),
                    summary=data.get('summary', ''),
                    attributes=data.get('attributes', {}),
                    created_at=data.get('created_at'),
                ))
        return nodes

    # ---- Edge CRUD ----

    def add_edge(self, graph_id: str, edge: GraphEdge):
        """Write a single edge file."""
        path = os.path.join(_graph_dir(graph_id), 'edges', f'{edge.uuid}.json')
        self._write_json(path, edge.to_dict())

    def get_edges(self, graph_id: str) -> List[GraphEdge]:
        """Get all edges in the graph."""
        edges_dir = os.path.join(_graph_dir(graph_id), 'edges')
        if not os.path.isdir(edges_dir):
            return []
        edges = []
        for fname in os.listdir(edges_dir):
            if not fname.endswith('.json'):
                continue
            data = self._read_json(os.path.join(edges_dir, fname))
            if data:
                edges.append(GraphEdge(
                    uuid=data.get('uuid', ''),
                    name=data.get('name', ''),
                    fact=data.get('fact', ''),
                    source_node_uuid=data.get('source_node_uuid', ''),
                    target_node_uuid=data.get('target_node_uuid', ''),
                    attributes=data.get('attributes', {}),
                    created_at=data.get('created_at'),
                    valid_at=data.get('valid_at'),
                    invalid_at=data.get('invalid_at'),
                    expired_at=data.get('expired_at'),
                ))
        return edges

    def get_node_edges(self, graph_id: str, node_uuid: str) -> List[GraphEdge]:
        """Get all edges connected to the specified node."""
        return [e for e in self.get_edges(graph_id)
                if e.source_node_uuid == node_uuid or e.target_node_uuid == node_uuid]

    # ---- Text segment (Episode) processing ----

    def add_episodes(self, graph_id: str, texts: List[str],
                     progress_callback: Optional[Callable] = None) -> List[str]:
        """
        Write a list of texts to episodes and extract entities/relationships via LLM.

        Returns a list of episode IDs.
        """
        episode_ids: List[str] = []
        ontology = self.get_ontology(graph_id)
        total = len(texts)

        for idx, text in enumerate(texts):
            ep_id = f"ep_{uuid_mod.uuid4().hex[:12]}"
            # Save raw text
            ep_path = os.path.join(_graph_dir(graph_id), 'episodes', f'{ep_id}.txt')
            with self._write_lock:
                with open(ep_path, 'w', encoding='utf-8') as f:
                    f.write(text)

            # Extract entities and relationships via LLM
            try:
                self._extract_entities_edges(graph_id, text, ontology)
            except Exception as e:
                logger.warning(f"LLM entity extraction failed (episode={ep_id}): {e}")

            episode_ids.append(ep_id)
            if progress_callback:
                progress_callback(
                    f"Processing chunk {idx + 1}/{total}...",
                    (idx + 1) / total
                )

        logger.info(f"Processed {len(episode_ids)} text chunks (graph={graph_id})")
        return episode_ids

    def _extract_entities_edges(self, graph_id: str, text: str,
                                ontology: Optional[Dict[str, Any]] = None):
        """Use LLM to extract entities and relationships from text and write them to the graph."""
        from ..utils.llm_client import LLMClient

        # Build prompt
        entity_types_desc = ''
        edge_types_desc = ''
        if ontology:
            et = ontology.get('entity_types', [])
            if et:
                entity_types_desc = 'Predefined entity types: ' + ', '.join(
                    t['name'] for t in et if isinstance(t, dict))
            ed = ontology.get('edge_types', [])
            if ed:
                edge_types_desc = 'Predefined relationship types: ' + ', '.join(
                    t['name'] for t in ed if isinstance(t, dict))

        prompt = f"""Extract entities and relationships from the following text.
{entity_types_desc}
{edge_types_desc}

Output as JSON with this structure:
{{"entities": [{{"name": "entity name", "type": "type", "summary": "brief description"}}],
  "edges": [{{"source": "source entity name", "target": "target entity name", "relation": "relation name", "fact": "fact description"}}]}}

Text content:
{text[:3000]}"""

        try:
            llm = LLMClient()
            resp = llm.chat(
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.1,
                response_format={'type': 'json_object'},
            )
            data = json.loads(resp)
        except Exception as e:
            logger.debug(f"LLM extraction parse failed: {e}")
            return

        now = datetime.now(tz=datetime.now().astimezone().tzinfo).isoformat()
        node_map: Dict[str, str] = {}  # name -> uuid

        # Write entities
        for ent in data.get('entities', []):
            name = ent.get('name', '').strip()
            if not name:
                continue
            node_uuid = _deterministic_uuid(f"{graph_id}:{name}")
            node_map[name] = node_uuid
            labels = ['Entity']
            etype = ent.get('type', '')
            if etype and etype != 'Entity':
                labels.append(etype)
            node = GraphNode(
                uuid=node_uuid, name=name, labels=labels,
                summary=ent.get('summary', ''),
                created_at=now,
            )
            self.add_node(graph_id, node)

        # Write relationships
        for rel in data.get('edges', []):
            src = rel.get('source', '').strip()
            tgt = rel.get('target', '').strip()
            if not src or not tgt:
                continue
            src_uuid = node_map.get(src, _deterministic_uuid(f"{graph_id}:{src}"))
            tgt_uuid = node_map.get(tgt, _deterministic_uuid(f"{graph_id}:{tgt}"))
            edge_uuid = _deterministic_uuid(f"{graph_id}:{src}:{rel.get('relation', '')}:{tgt}")
            edge = GraphEdge(
                uuid=edge_uuid,
                name=rel.get('relation', ''),
                fact=rel.get('fact', ''),
                source_node_uuid=src_uuid,
                target_node_uuid=tgt_uuid,
                created_at=now,
                valid_at=now,
            )
            self.add_edge(graph_id, edge)

    # ---- Internal utilities ----

    def _write_json(self, path: str, data: Any):
        with self._write_lock:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    def _read_json(self, path: str) -> Optional[Dict[str, Any]]:
        if not os.path.exists(path):
            return None
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Failed to read JSON ({path}): {e}")
            return None
