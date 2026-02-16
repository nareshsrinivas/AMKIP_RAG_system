"""
Query API routes
Handles question answering using RAG
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import time

from ...processing.embeddings import embedding_manager
from ...db.qdrant import qdrant_manager
from ...rag.pipeline import rag_pipeline
from ...core.logging import logger

router = APIRouter()


class QueryRequest(BaseModel):
    """Request model for queries"""
    question: str
    top_k: int = 5
    filters: Optional[Dict[str, Any]] = None


class QueryResponse(BaseModel):
    """Response model for queries"""
    answer: str
    sources: List[Dict[str, Any]]
    execution_time: float


@router.post("/", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Query the knowledge base
    
    Args:
        request: Query request with question and parameters
        
    Returns:
        Answer with sources and metadata
    """
    start_time = time.time()
    
    try:
        # Generate query embedding
        query_embedding = embedding_manager.embed_text(request.question)
        
        # Search vector database
        search_results = await qdrant_manager.search(
            query_embedding=query_embedding,
            limit=request.top_k,
            filters=request.filters
        )
        
        logger.info(f"RAG Search found {len(search_results)} documents. Top score: {search_results[0]['score'] if search_results else 'N/A'}")
        if search_results:
             logger.info(f"Top Result Metadata: {search_results[0].get('metadata', {})}")
             logger.info(f"Top Result Text Preview: {search_results[0]['text'][:100]}")
        
        
        # Generate answer using RAG (even if no results found, let the LLM handle it)
        answer = await rag_pipeline.generate_answer(
            question=request.question,
            context_documents=search_results
        )
        
        # Format sources
        sources = [
            {
                "text": result["text"][:200] + "..." if len(result["text"]) > 200 else result["text"],
                "source": result["source"],
                "source_type": result["source_type"],
                "file_path": result.get("file_path", ""),
                "score": result["score"]
            }
            for result in search_results
        ]
        
        execution_time = time.time() - start_time
        
        logger.info(f"Query processed in {execution_time:.2f}s")
        
        return QueryResponse(
            answer=answer,
            sources=sources,
            execution_time=execution_time
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def semantic_search(request: QueryRequest):
    """
    Semantic search without answer generation
    Just returns relevant documents
    """
    try:
        # Generate query embedding
        query_embedding = embedding_manager.embed_text(request.question)
        
        # Search vector database
        results = await qdrant_manager.search(
            query_embedding=query_embedding,
            limit=request.top_k,
            filters=request.filters,
            score_threshold=0.6 # Adjustable threshold
        )
        
        return {
            "query": request.question,
            "results": results,
            "count": len(results)
        }
        
    except Exception as e:
        logger.error(f"Error in semantic search: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
