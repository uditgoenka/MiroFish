"""
Graph building service
Interface 2: Build a standalone graph using the OpenViking adapter.
"""

import uuid
import threading
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass

from ..models.task import TaskManager, TaskStatus
from .context_graph_client import ContextGraphClient
from .text_processor import TextProcessor


@dataclass
class GraphInfo:
    """Graph metadata."""
    graph_id: str
    node_count: int
    edge_count: int
    entity_types: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "graph_id": self.graph_id,
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "entity_types": self.entity_types,
        }


class GraphBuilderService:
    """
    Graph building service.
    Responsible for invoking the OpenViking adapter to build a knowledge graph.
    """

    def __init__(self, api_key=None):
        self.graph_client = ContextGraphClient.get_instance()
        self.task_manager = TaskManager()

    def build_graph_async(
        self,
        text: str,
        ontology: Dict[str, Any],
        graph_name: str = "MiroFish Graph",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        batch_size: int = 3
    ) -> str:
        """
        Build a graph asynchronously.

        Args:
            text: input text
            ontology: ontology definition (output from interface 1)
            graph_name: graph name
            chunk_size: text chunk size
            chunk_overlap: chunk overlap size
            batch_size: number of chunks per batch

        Returns:
            task ID
        """
        task_id = self.task_manager.create_task(
            task_type="graph_build",
            metadata={
                "graph_name": graph_name,
                "chunk_size": chunk_size,
                "text_length": len(text),
            }
        )

        thread = threading.Thread(
            target=self._build_graph_worker,
            args=(task_id, text, ontology, graph_name, chunk_size, chunk_overlap, batch_size)
        )
        thread.daemon = True
        thread.start()

        return task_id

    def _build_graph_worker(
        self,
        task_id: str,
        text: str,
        ontology: Dict[str, Any],
        graph_name: str,
        chunk_size: int,
        chunk_overlap: int,
        batch_size: int
    ):
        """Graph build worker thread."""
        try:
            self.task_manager.update_task(
                task_id,
                status=TaskStatus.PROCESSING,
                progress=5,
                message="Starting graph build..."
            )

            # 1. Create graph
            graph_id = self.create_graph(graph_name)
            self.task_manager.update_task(
                task_id,
                progress=10,
                message=f"Graph created: {graph_id}"
            )

            # 2. Set ontology
            self.set_ontology(graph_id, ontology)
            self.task_manager.update_task(
                task_id,
                progress=15,
                message="Ontology configured"
            )

            # 3. Split text into chunks
            chunks = TextProcessor.split_text(text, chunk_size, chunk_overlap)
            total_chunks = len(chunks)
            self.task_manager.update_task(
                task_id,
                progress=20,
                message=f"Text split into {total_chunks} chunks"
            )

            # 4. Process data in batches
            episode_ids = self.add_text_batches(
                graph_id, chunks, batch_size,
                lambda msg, prog: self.task_manager.update_task(
                    task_id,
                    progress=20 + int(prog * 0.6),  # 20-80%
                    message=msg
                )
            )

            # 5. Mark processing complete (local processing is synchronous, advance directly)
            self.task_manager.update_task(
                task_id,
                progress=85,
                message="Data processing complete"
            )

            self._wait_for_episodes(
                episode_ids,
                lambda msg, prog: self.task_manager.update_task(
                    task_id,
                    progress=85 + int(prog * 0.05),  # 85-90%
                    message=msg
                )
            )

            # 6. Fetch graph info
            self.task_manager.update_task(
                task_id,
                progress=90,
                message="Fetching graph info..."
            )

            graph_info = self._get_graph_info(graph_id)

            # Complete
            self.task_manager.complete_task(task_id, {
                "graph_id": graph_id,
                "graph_info": graph_info.to_dict(),
                "chunks_processed": total_chunks,
            })

        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            self.task_manager.fail_task(task_id, error_msg)

    def create_graph(self, name: str) -> str:
        """Create a graph (public method)."""
        graph_id = f"mirofish_{uuid.uuid4().hex[:16]}"
        self.graph_client.store.create_graph(graph_id, name)
        return graph_id

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]):
        """Set the graph ontology (public method)."""
        self.graph_client.store.save_ontology(graph_id, ontology)

    def add_text_batches(
        self,
        graph_id: str,
        chunks: List[str],
        batch_size: int = 3,
        progress_callback: Optional[Callable] = None
    ) -> List[str]:
        """Add text to the graph in batches, returning all episode IDs."""
        episode_ids = []
        total_chunks = len(chunks)

        for i in range(0, total_chunks, batch_size):
            batch_chunks = chunks[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (total_chunks + batch_size - 1) // batch_size

            if progress_callback:
                progress = (i + len(batch_chunks)) / total_chunks
                progress_callback(
                    f"Sending batch {batch_num}/{total_batches} ({len(batch_chunks)} chunks)...",
                    progress
                )

            try:
                batch_ids = self.graph_client.store.add_episodes(graph_id, batch_chunks)
                episode_ids.extend(batch_ids)
            except Exception as e:
                if progress_callback:
                    progress_callback(f"Batch {batch_num} failed: {str(e)}", 0)
                raise

        return episode_ids

    def _wait_for_episodes(
        self,
        episode_ids: List[str],
        progress_callback: Optional[Callable] = None,
        timeout: int = 600
    ):
        """Local processing is synchronous — mark complete immediately."""
        if progress_callback:
            progress_callback("Processing complete", 1.0)

    def _get_graph_info(self, graph_id: str) -> GraphInfo:
        """Retrieve graph metadata."""
        nodes = self.graph_client.store.get_nodes(graph_id)
        edges = self.graph_client.store.get_edges(graph_id)

        entity_types = set()
        for node in nodes:
            for label in node.labels:
                if label not in ("Entity", "Node"):
                    entity_types.add(label)

        return GraphInfo(
            graph_id=graph_id,
            node_count=len(nodes),
            edge_count=len(edges),
            entity_types=list(entity_types)
        )

    def get_graph_data(self, graph_id: str) -> Dict[str, Any]:
        """
        Get the full graph data (including detailed information).

        Args:
            graph_id: graph ID

        Returns:
            dict containing nodes and edges
        """
        nodes = self.graph_client.store.get_nodes(graph_id)
        edges = self.graph_client.store.get_edges(graph_id)

        node_map = {node.uuid: node.name for node in nodes}

        nodes_data = [
            {
                "uuid": node.uuid,
                "name": node.name,
                "labels": node.labels,
                "summary": node.summary or "",
                "attributes": node.attributes or {},
                "created_at": node.created_at,
            }
            for node in nodes
        ]

        edges_data = [
            {
                "uuid": edge.uuid,
                "name": edge.name or "",
                "fact": edge.fact or "",
                "fact_type": edge.name or "",
                "source_node_uuid": edge.source_node_uuid,
                "target_node_uuid": edge.target_node_uuid,
                "source_node_name": node_map.get(edge.source_node_uuid, ""),
                "target_node_name": node_map.get(edge.target_node_uuid, ""),
                "attributes": edge.attributes or {},
                "created_at": edge.created_at,
                "valid_at": edge.valid_at,
                "invalid_at": edge.invalid_at,
                "expired_at": edge.expired_at,
                "episodes": [],
            }
            for edge in edges
        ]

        return {
            "graph_id": graph_id,
            "nodes": nodes_data,
            "edges": edges_data,
            "node_count": len(nodes_data),
            "edge_count": len(edges_data),
        }

    def delete_graph(self, graph_id: str):
        """Delete a graph."""
        self.graph_client.store.delete_graph(graph_id)
