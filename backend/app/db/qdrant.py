import logging
from typing import List, Dict, Any, Optional, Union
import uuid
from qdrant_client import QdrantClient, models
from qdrant_client.http import models as rest
from ..core.config import settings

logger = logging.getLogger(__name__)

class QdrantManager:
    def __init__(self):
        self.client: Optional[QdrantClient] = None
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        
    def initialize(self):
        """Initialize Qdrant client"""
        try:
            if settings.QDRANT_URL:
                logger.info(f"Connecting to Qdrant Cloud at {settings.QDRANT_URL}")
                self.client = QdrantClient(
                    url=settings.QDRANT_URL,
                    api_key=settings.QDRANT_API_KEY,
                )
            else:
                logger.info(f"Connecting to Qdrant Local at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
                self.client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                    api_key=settings.QDRANT_API_KEY,
                )
            
            # Verify connection
            self.client.get_collections()
            logger.info("Successfully connected to Qdrant")
            
            # Check if collection exists, if not create it
            self._ensure_collection()
            
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise

    def _ensure_collection(self):
        """Ensure the collection exists with correct configuration"""
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.collection_name for c in collections)
            
            if not exists:
                logger.info(f"Creating collection {self.collection_name}")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=models.VectorParams(
                        size=settings.POSTGRES_VECTOR_DIMENSION, # Using same dimension setting
                        distance=models.Distance.COSINE
                    )
                )
                logger.info("Collection created successfully")
            
            # Create payload index for source
            try:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="source",
                    field_schema="keyword"
                )
                logger.info("Created payload index for 'source'")
            except Exception as e:
                # Index might already exist
                logger.warning(f"Could not create payload index: {e}")
                
        except Exception as e:
            logger.error(f"Error ensuring collection exists: {e}")
            raise

    async def add_documents(
        self, 
        documents: List[Dict[str, Any]], 
        embeddings: List[List[float]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        Add documents to Qdrant
        
        Args:
            documents: List of dicts containing 'text', 'metadata', etc.
            embeddings: List of embedding vectors corresponding to documents
            ids: Optional list of IDs
            
        Returns:
            List of IDs
        """
        if not self.client:
            self.initialize()
            
        if not documents:
            return []
            
        if not ids:
            ids = [str(uuid.uuid4()) for _ in range(len(documents))]
        
        points = []
        for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
            # Format payload
            payload = doc.get("metadata", {}).copy()
            payload["text"] = doc.get("text", "")
            payload["source"] = doc.get("source", "")
            payload["source_type"] = doc.get("source_type", "")
            payload["file_path"] = doc.get("file_path", "")
            
            points.append(models.PointStruct(
                id=ids[i],
                vector=embedding,
                payload=payload
            ))
            
        try:
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            logger.info(f"Added {len(points)} documents to Qdrant")
            return ids
        except Exception as e:
            logger.error(f"Error adding documents to Qdrant: {e}")
            raise

    async def search(
        self,
        query_embedding: List[float],
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        score_threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents
        """
        if not self.client:
            self.initialize()

        search_params = models.SearchParams(
            hnsw_ef=128,
            exact=False
        )
        
        # Build filter
        query_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                # Handle different value types for Qdrant Match
                if isinstance(value, (str, int, bool)):
                    match_condition = models.MatchValue(value=value)
                elif isinstance(value, list) and value: # If list, use MatchAny (if supported) or just take first? Qdrant Filter supports `match: {any: [...]}`.
                     # For now, let's assume simple scalar filters or skip complex ones to avoid crash
                     # models.FieldCondition(key=key, match=models.MatchAny(any=value))
                     match_condition = models.MatchAny(any=value)
                else:
                    continue

                conditions.append(
                    models.FieldCondition(
                        key=key,
                        match=match_condition
                    )
                )
            if conditions:
                query_filter = models.Filter(must=conditions)

        try:
            # Check for query_points (newer versions) or fallback to search (older)
            # Since 'search' is missing in this env, use 'query_points' or 'search_groups' or similar
            # Based on inspection, 'query_points' exists.
            
            results = self.client.query_points(
                collection_name=self.collection_name,
                query=query_embedding,
                query_filter=query_filter,
                limit=limit,
                score_threshold=score_threshold,
                search_params=search_params
            ).points
            
            # Format results
            formatted_results = []
            for hit in results:
                formatted_results.append({
                    "id": hit.id,
                    "score": hit.score,
                    "text": hit.payload.get("text", ""),
                    "source": hit.payload.get("source", ""),
                    "source_type": hit.payload.get("source_type", ""),
                    "file_path": hit.payload.get("file_path", ""),
                    "metadata": hit.payload
                })
                
            return formatted_results
        except AttributeError:
             # Fallback if query_points doesn't exist but search actually does (weird state)
             # But we know search is missing.
             logger.error("Qdrant client missing search/query_points method")
             raise
        except Exception as e:
            logger.error(f"Error searching Qdrant: {e}")
            raise

    async def delete_by_source(self, source_url: str):
        """Delete all documents from a specific source"""
        if not self.client:
            self.initialize()
            
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="source",
                                match=models.MatchValue(value=source_url)
                            )
                        ]
                    )
                )
            )
            logger.info(f"Deleted documents for source: {source_url}")
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            raise
            
    async def get_collection_info(self):
        """Get collection status"""
        if not self.client:
            self.initialize()
        return self.client.get_collection(self.collection_name)

qdrant_manager = QdrantManager()
