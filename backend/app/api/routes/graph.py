from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class GraphRequest(BaseModel):
    source_id: int

@router.post("/build")
async def build_graph(request: GraphRequest):
    # TODO: Implement actual graph building logic
    # For now, return a success response
    return {
        "status": "success",
        "source_id": request.source_id,
        "message": f"Knowledge graph built for source {request.source_id}",
        "stats": {
            "nodes_created": 0,
            "relationships_created": 0
        }
    }
