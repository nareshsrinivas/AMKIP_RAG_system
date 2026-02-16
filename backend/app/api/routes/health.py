"""
Health check endpoints
"""
from fastapi import APIRouter, HTTPException
from datetime import datetime
from sqlalchemy import text

# Update imports to use new Postgres managers

from ...db.qdrant import qdrant_manager
from ...db.postgres_graph import postgres_graph_manager
from ...db.postgres import engine

router = APIRouter()


@router.get("/")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/detailed")
async def detailed_health():
    """Detailed health check with all services"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }
    
    # Check PostgreSQL Core
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        health_status["services"]["postgresql"] = "healthy"
    except Exception as e:
        health_status["services"]["postgresql"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check Qdrant
    try:
        info = await qdrant_manager.get_collection_info()
        health_status["services"]["qdrant"] = {
            "status": "healthy",
            "info": str(info)
        }
    except Exception as e:
        health_status["services"]["qdrant"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check Postgres Graph (via manager or table check)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1 FROM file_nodes LIMIT 1"))
        health_status["services"]["postgres_graph"] = "healthy"
    except Exception as e:
        # Table might be empty, which is fine, but if query fails it's an issue
        # If table doesn't exist, it's an issue
        if "does not exist" in str(e):
             health_status["services"]["postgres_graph"] = f"unhealthy: {str(e)}"
             health_status["status"] = "degraded"
        else:
             health_status["services"]["postgres_graph"] = "healthy (empty)"

    return health_status
