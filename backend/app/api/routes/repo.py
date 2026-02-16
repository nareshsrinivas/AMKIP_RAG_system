"""
Repository management routes
"""
from fastapi import APIRouter, HTTPException
from typing import List
from sqlalchemy import text

from ...db.postgres import AsyncSessionLocal
from ...db.qdrant import qdrant_manager
from ...core.logging import logger

router = APIRouter()


@router.get("/list")
async def list_repositories():
    """List all ingested repositories"""
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text("SELECT id, source_type, source_url, name, status, created_at FROM knowledge_sources ORDER BY created_at DESC")
            )
            sources = result.fetchall()
            
            return {
                "sources": [
                    {
                        "id": s.id,
                        "type": s.source_type,
                        "url": s.source_url,
                        "name": s.name,
                        "status": s.status,
                        "created_at": s.created_at.isoformat()
                    }
                    for s in sources
                ],
                "count": len(sources)
            }
    except Exception as e:
        logger.error(f"Error listing repositories: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{source_id}")
async def get_repository(source_id: int):
    """Get repository details"""
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text(f"SELECT * FROM knowledge_sources WHERE id = {source_id}")
            )
            source = result.fetchone()
            
            if not source:
                raise HTTPException(status_code=404, detail="Repository not found")
            
            return {
                "id": source.id,
                "type": source.source_type,
                "url": source.source_url,
                "name": source.name,
                "status": source.status,
                "metadata": source.meta_data,
                "created_at": source.created_at.isoformat(),
                "updated_at": source.updated_at.isoformat()
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting repository: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{source_id}")
async def delete_repository(source_id: int):
    """Delete repository and its data"""
    try:
        async with AsyncSessionLocal() as session:
            # Get source
            result = await session.execute(
                text(f"SELECT source_url FROM knowledge_sources WHERE id = {source_id}")
            )
            source = result.fetchone()
            
            if not source:
                raise HTTPException(status_code=404, detail="Repository not found")
            
            # Delete from Qdrant
            await qdrant_manager.delete_by_source(source.source_url)
            
            # Delete from Postgres Graph
            # ... (omitted)
            
            # Delete from PostgreSQL
            await session.execute(
                text(f"DELETE FROM knowledge_sources WHERE id = {source_id}")
            )
            await session.commit()
            
            return {"message": "Repository deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting repository: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
