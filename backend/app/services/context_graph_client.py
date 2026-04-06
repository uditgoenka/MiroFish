"""
OpenViking context graph client — unified entry point replacing Zep Cloud.

Provides a graph operation interface similar to Zep (nodes, edges, search),
backed by the OpenViking filesystem paradigm.
"""

import os
import threading
from typing import Optional

from openviking import OpenViking, SyncHTTPClient

from ..config import Config
from ..utils.logger import get_logger

logger = get_logger('mirofish.context_graph')


class ContextGraphClient:
    """Singleton client wrapping OpenViking and exposing graph operation interfaces."""

    _instance: Optional['ContextGraphClient'] = None
    _lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> 'ContextGraphClient':
        """Get or create the singleton instance (thread-safe)."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls._create()
        return cls._instance

    @classmethod
    def _create(cls) -> 'ContextGraphClient':
        """Create a client instance based on configuration."""
        # Ensure the OpenViking config file exists
        Config.ensure_openviking_config()

        if Config.OPENVIKING_MODE == 'server':
            ov = SyncHTTPClient(url=Config.OPENVIKING_SERVER_URL)
            logger.info(f"OpenViking client connected (server mode): {Config.OPENVIKING_SERVER_URL}")
        else:
            data_path = Config.OPENVIKING_DATA_PATH
            os.makedirs(data_path, exist_ok=True)
            ov = OpenViking(path=data_path)
            logger.info(f"OpenViking client initialized (local mode): {data_path}")

        return cls(ov)

    @classmethod
    def reset(cls):
        """Reset the singleton (for testing)."""
        with cls._lock:
            cls._instance = None

    def __init__(self, ov_client):
        self.client = ov_client
        # Deferred import to avoid circular dependencies
        from .context_graph_store import GraphStore
        from .context_graph_search import GraphSearch
        self.store = GraphStore(ov_client)
        self.search = GraphSearch(ov_client)
