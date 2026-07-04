"""
Long-term memory for the agent, backed by self-hosted Qdrant.

Every fact, decision, or research finding worth keeping gets embedded
locally (via fastembed, no external API) and stored as a point in Qdrant.
Recall is a similarity search, optionally scoped to one project so
memories from different projects don't bleed into each other.
"""

import os
import uuid
import time

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from fastembed import TextEmbedding

QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
COLLECTION = "agent_memory"
EMBED_DIM = 384  # matches the default fastembed model (BAAI/bge-small-en-v1.5)

_client = QdrantClient(url=QDRANT_URL)
_embedder = TextEmbedding()


def _ensure_collection():
    existing = [c.name for c in _client.get_collections().collections]
    if COLLECTION not in existing:
        _client.create_collection(
            collection_name=COLLECTION,
            vectors_config=qmodels.VectorParams(
                size=EMBED_DIM, distance=qmodels.Distance.COSINE
            ),
        )


_ensure_collection()


def save_memory(text: str, project: str = "general", tag: str = "note") -> str:
    """Store a fact/finding/decision in long-term memory."""
    vector = list(_embedder.embed([text]))[0].tolist()
    point_id = str(uuid.uuid4())
    _client.upsert(
        collection_name=COLLECTION,
        points=[
            qmodels.PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "text": text,
                    "project": project,
                    "tag": tag,
                    "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                },
            )
        ],
    )
    return f"Saved to memory (project={project}, tag={tag})."


def recall_memory(query: str, project: str | None = None, top_k: int = 5) -> str:
    """Retrieve the most relevant memories for a query, optionally scoped to a project."""
    vector = list(_embedder.embed([query]))[0].tolist()

    query_filter = None
    if project:
        query_filter = qmodels.Filter(
            must=[qmodels.FieldCondition(key="project", match=qmodels.MatchValue(value=project))]
        )

    hits = _client.query_points(
        collection_name=COLLECTION,
        query=vector,
        query_filter=query_filter,
        limit=top_k,
    ).points

    if not hits:
        return "No relevant memories found."

    lines = []
    for h in hits:
        p = h.payload
        lines.append(f"- [{p.get('project')}/{p.get('tag')}, {p.get('saved_at')}] {p.get('text')}")
    return "\n".join(lines)
