"""
Main FastAPI application for AMKIP
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
import asyncio

# Fix for Windows Event Loop (Proactor required for subprocesses/playwright)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from .core.config import settings
from .core.logging import logger
from .db.postgres import init_db, close_db
from .db.postgres_graph import postgres_graph_manager
from .api.routes import ingest, query, repo, health, analysis, embeddings, graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    # Startup
    logger.info(f"Starting {settings.APP_NAME}")
    
    # Initialize databases
    await init_db()
    
    # Initialize Qdrant
    from .db.qdrant import qdrant_manager
    qdrant_manager.initialize()
    
    # Connect graph manager (mock/ensure tables)
    await postgres_graph_manager.connect()
    await postgres_graph_manager.create_indexes()
    
    logger.info("All services initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down services")
    
    # Close web scraper browser
    from .ingestion.web_scraper import web_scraper
    await web_scraper.close()
    
    await close_db()
    await postgres_graph_manager.close()
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="Autonomous Multi-Source Knowledge Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix=f"{settings.API_V1_PREFIX}/health", tags=["health"])
app.include_router(ingest.router, prefix=f"{settings.API_V1_PREFIX}/ingest", tags=["ingest"])
app.include_router(query.router, prefix=f"{settings.API_V1_PREFIX}/query", tags=["query"])
app.include_router(repo.router, prefix=f"{settings.API_V1_PREFIX}/repo", tags=["repository"])
app.include_router(analysis.router, prefix=f"{settings.API_V1_PREFIX}/analysis", tags=["analysis"])
app.include_router(embeddings.router, prefix=f"{settings.API_V1_PREFIX}/embeddings", tags=["embeddings"])
app.include_router(graph.router, prefix=f"{settings.API_V1_PREFIX}/graph", tags=["graph"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "environment": settings.APP_ENV
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=settings.WORKERS if not settings.DEBUG else 1
    )
