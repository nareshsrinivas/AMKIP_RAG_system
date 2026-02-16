"""
Ingestion API routes
Handles file upload, URL ingestion, and GitHub repo ingestion
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks
from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from pathlib import Path
from fastapi.concurrency import run_in_threadpool

from ...ingestion.link_classifier import link_classifier
from ...ingestion.web_scraper import web_scraper
from ...ingestion.github_ingestor import github_ingestor
from ...processing.chunker import chunker
from ...processing.embeddings import embedding_manager
from ...db.qdrant import qdrant_manager
from ...db.postgres import AsyncSessionLocal, KnowledgeSource
from ...core.config import settings
from ...core.logging import logger

router = APIRouter()


class URLIngestRequest(BaseModel):
    """Request model for URL ingestion"""
    url: str
    source_type: Optional[str] = None


class IngestResponse(BaseModel):
    """Response model for ingestion"""
    source_id: int
    source_type: str
    status: str
    message: str


async def process_ingestion_task(source_id: int, classified_input: dict):
    """Background task for processing ingestion"""
    try:
        async with AsyncSessionLocal() as session:
            # Get source from database
            result = await session.execute(
                text(f"SELECT * FROM knowledge_sources WHERE id = {source_id}")
            )
            source = result.fetchone()
            
            if not source:
                logger.error(f"Source {source_id} not found")
                return
            
            # Update status to processing
            await session.execute(
                text(f"UPDATE knowledge_sources SET status = 'processing' WHERE id = {source_id}")
            )
            await session.commit()
            
            # Process based on source type
            source_type = classified_input["source_type"]
            
            if source_type == "github":
                await process_github(source_id, classified_input, session)
            elif source_type == "website":
                await process_website(source_id, classified_input, session)
            
            # Update status to completed
            await session.execute(
                text(f"UPDATE knowledge_sources SET status = 'completed' WHERE id = {source_id}")
            )
            await session.commit()
            
            logger.info(f"Successfully processed source {source_id}")
            
            # Trigger n8n post-processing workflow
            try:
                import httpx
                # Use localhost since backend runs on host and n8n maps port 5678
                webhook_url = "http://localhost:5678/webhook/amkip-post-ingest"
                
                async with httpx.AsyncClient() as client:
                    await client.post(webhook_url, json={
                        "source_id": source_id,
                        "source_type": source_type
                    })
                    logger.info(f"Triggered n8n post-ingestion workflow for source {source_id}")
            except Exception as e:
                logger.error(f"Failed to trigger n8n workflow: {str(e)}")
            
    except Exception as e:
        logger.error(f"Error processing source {source_id}: {str(e)}")
        async with AsyncSessionLocal() as session:
            await session.execute(
                text(f"UPDATE knowledge_sources SET status = 'failed' WHERE id = {source_id}")
            )
            await session.commit()


async def process_github(source_id: int, classified_input: dict, session):
    """Process GitHub repository"""
    try:
        # Ingest repository
        result = await github_ingestor.ingest_repository(
            url=classified_input["url"],
            owner=classified_input.get("owner", ""),
            repo=classified_input.get("repo", ""),
            branch=classified_input.get("branch", "main")
        )
        
        # Process each file
        documents_to_embed = []
        
        from fastapi.concurrency import run_in_threadpool
        
        for file_info in result["files"]:
            # Chunk content (Offload CPU bound)
            chunks = await run_in_threadpool(
                chunker.chunk_code,
                file_info["content"],
                file_info["extension"].replace(".", ""),
                metadata={
                    "source": classified_input["url"],
                    "source_type": "github",
                    "file_path": file_info["path"]
                }
            )
            
            # Prepare for embedding
            for chunk in chunks:
                documents_to_embed.append({
                    "text": chunk.text,
                    "source": classified_input["url"],
                    "source_type": "github",
                    "file_path": file_info["path"],
                    "metadata": chunk.metadata,
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        # Generate embeddings
        if documents_to_embed:
            texts = [doc["text"] for doc in documents_to_embed]
            # Embed in threadpool to avoid blocking loop
            embeddings = await run_in_threadpool(embedding_manager.embed_batch, texts)
            
            # Store in Qdrant
            await qdrant_manager.add_documents(documents_to_embed, embeddings)
            
            logger.info(f"Stored {len(documents_to_embed)} chunks from GitHub repo")
        
    except Exception as e:
        logger.error(f"Error processing GitHub repo: {str(e)}")
        raise


async def process_website(source_id: int, classified_input: dict, session):
    """Process website URL"""
    try:
        # Scrape website
        result = await web_scraper.scrape_url(classified_input["url"])
        
        from fastapi.concurrency import run_in_threadpool
        
        # Chunk content (Offload CPU bound)
        chunks = await run_in_threadpool(
            chunker.chunk_text,
            result["text_content"],
            metadata={
                "source": classified_input["url"],
                "source_type": "website",
                "title": result.get("title", "")
            }
        )
        
        # Prepare for embedding
        documents_to_embed = []
        for chunk in chunks:
            documents_to_embed.append({
                "text": chunk.text,
                "source": classified_input["url"],
                "source_type": "website",
                "metadata": chunk.metadata,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Generate embeddings
        if documents_to_embed:
            texts = [doc["text"] for doc in documents_to_embed]
            # Embed in threadpool
            embeddings = await run_in_threadpool(embedding_manager.embed_batch, texts)
            
            # Store in Qdrant
            await qdrant_manager.add_documents(documents_to_embed, embeddings)
            
            logger.info(f"Stored {len(documents_to_embed)} chunks from website")
        
    except Exception as e:
        logger.error(f"Error processing website: {str(e)}")
        raise


@router.post("/url", response_model=IngestResponse)
async def ingest_url(request: URLIngestRequest, background_tasks: BackgroundTasks):
    """
    Ingest content from URL (GitHub or website)
    """
    try:
        # Classify input
        classified = link_classifier.classify(request.url)
        
        if classified["source_type"] == "unknown":
            raise HTTPException(status_code=400, detail="Could not classify URL")
        
        # Check if URL already exists
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text("SELECT * FROM knowledge_sources WHERE source_url ILIKE :url"),
                {"url": request.url}
            )
            existing_source = result.fetchone()
            
            if existing_source:
                return IngestResponse(
                    source_id=existing_source.id,
                    source_type=existing_source.source_type,
                    status=existing_source.status,
                    message=f"Source already exists. Status: {existing_source.status}"
                )

            # Create knowledge source record
            source = KnowledgeSource(
                source_type=classified["source_type"],
                source_url=request.url,
                name=classified.get("full_name", classified.get("domain", request.url)),
                status="pending",
                meta_data=classified
            )
            session.add(source)
            await session.commit()
            await session.refresh(source)
            
            source_id = source.id
        
        # Add background task for processing
        background_tasks.add_task(process_ingestion_task, source_id, classified)
        
        return IngestResponse(
            source_id=source_id,
            source_type=classified["source_type"],
            status="pending",
            message=f"Ingestion started for {classified['source_type']}"
        )
        
    except Exception as e:
        logger.error(f"Error in URL ingestion: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))



async def process_file_task(source_id: int, file_path: str, filename: str):
    """Background task for processing file ingestion"""
    try:
        from fastapi.concurrency import run_in_threadpool
        
        async with AsyncSessionLocal() as session:
            # Update status to processing
            await session.execute(
                text(f"UPDATE knowledge_sources SET status = 'processing' WHERE id = {source_id}")
            )
            await session.commit()
            
            try:
                # Read and process content (Offload blocking IO/CPU)
                from ...ingestion.file_parser import file_parser
                content_text = await run_in_threadpool(file_parser.extract_text, Path(file_path))
                
                # Chunk content (Offload blocking CPU)
                chunks = await run_in_threadpool(
                    chunker.chunk_text,
                    content_text,
                    metadata={
                        "source": filename,
                        "source_type": "file",
                        "file_path": str(file_path)
                    }
                )
                
                # Embed and store
                documents = [
                    {
                        "text": chunk.text,
                        "source": filename,
                        "source_type": "file",
                        "file_path": str(file_path),
                        "metadata": chunk.metadata,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    for chunk in chunks
                ]
                
                if documents:
                    texts = [doc["text"] for doc in documents]
                    # Embedding is internally batched/threaded usually, but we call it direct
                    embeddings = await run_in_threadpool(embedding_manager.embed_batch, texts)
                    await qdrant_manager.add_documents(documents, embeddings)
                
                # Update status to completed
                await session.execute(
                    text(f"UPDATE knowledge_sources SET status = 'completed' WHERE id = {source_id}")
                )
                await session.commit()
                logger.info(f"Successfully processed file source {source_id}")
                
                 # Trigger n8n post-processing workflow
                try:
                    import httpx
                    webhook_url = "http://localhost:5678/webhook/amkip-post-ingest"
                    async with httpx.AsyncClient() as client:
                        await client.post(webhook_url, json={
                            "source_id": source_id,
                            "source_type": "file"
                        })
                        logger.info(f"Triggered n8n post-ingestion workflow for file source {source_id}")
                except Exception as e:
                    logger.error(f"Failed to trigger n8n workflow for file: {str(e)}")

            except Exception as e:
                # Mark as failed if processing errors
                logger.error(f"Error logic in process_file_task: {str(e)}")
                await session.execute(
                    text(f"UPDATE knowledge_sources SET status = 'failed' WHERE id = {source_id}")
                )
                await session.commit()
                raise e

    except Exception as e:
        logger.error(f"Error processing file source {source_id}: {str(e)}")


@router.post("/file")
async def ingest_file(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    """
    Ingest uploaded file (Asynchronous)
    """
    try:
        # Save file
        file_path = settings.UPLOAD_DIR / file.filename
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Classify file (Lightweight)
        classified = link_classifier.classify(str(file_path))
        
        source_id = None
        
        # Create or update knowledge source
        async with AsyncSessionLocal() as session:
            try:
                # Try to create new source
                source = KnowledgeSource(
                    source_type="file",
                    source_url=str(file_path),
                    name=file.filename,
                    status="pending",
                    meta_data=classified
                )
                session.add(source)
                await session.commit()
                await session.refresh(source)
                source_id = source.id
            except Exception as e:
                await session.rollback()
                logger.error(f"Error during file ingestion insert (likely duplicate): {str(e)}")
                # Source likely exists, fetch and update
                result = await session.execute(
                    text("SELECT * FROM knowledge_sources WHERE source_url = :url"),
                    {"url": str(file_path)}
                )
                existing_source = result.fetchone()
                
                if existing_source:
                    await session.execute(
                        text("UPDATE knowledge_sources SET status = 'pending', updated_at = NOW() WHERE id = :id"),
                        {"id": existing_source.id}
                    )
                    await session.commit()
                    source_id = existing_source.id
                else:
                     # Fallback search ILIKE just in case
                     result = await session.execute(
                        text("SELECT * FROM knowledge_sources WHERE source_url ILIKE :url"),
                        {"url": str(file_path)}
                     )
                     existing_source = result.fetchone()
                     if existing_source:
                         source_id = existing_source.id
                     else:
                         raise HTTPException(status_code=500, detail="Database integrity error but source not found")
        
        # Offload heavy processing to background task
        if background_tasks:
            background_tasks.add_task(process_file_task, source_id, str(file_path), file.filename)
        else:
            # Fallback for sync if background_tasks not provided (should not happen in FastAPI)
            await process_file_task(source_id, str(file_path), file.filename)
        
        return {
            "filename": file.filename,
            "status": "pending",
            "message": "File ingestion started in background",
            "source_id": source_id
        }
        
    except Exception as e:
        logger.error(f"Error ingesting file: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{source_id}")
async def get_ingestion_status(source_id: int):
    """Get ingestion status for a source"""
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text(f"SELECT * FROM knowledge_sources WHERE id = {source_id}")
            )
            source = result.fetchone()
            
            if not source:
                raise HTTPException(status_code=404, detail="Source not found")
            
            return {
                "source_id": source.id,
                "source_type": source.source_type,
                "status": source.status,
                "name": source.name,
                "created_at": source.created_at.isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
