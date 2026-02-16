import asyncio
import sys
import os

# Add current dir to path
sys.path.append(os.getcwd())

from app.processing.chunker import chunker
from app.processing.embeddings import embedding_manager
from app.db.qdrant import qdrant_manager
from app.rag.pipeline import rag_pipeline

async def test_rag():
    print("--- Starting RAG Verification ---")
    
    # 1. Simulate Ingestion
    print("\n1. Simulating Ingestion...")
    sample_text = """
    The Autonomous Multi-Source Knowledge Intelligence Platform (AMKIP) is a cutting-edge AI system.
    It was developed by the Google Deepmind team to demonstrate advanced RAG capabilities.
    AMKIP can ingest data from GitHub, websites, and local files (PDF, DOCX).
    It uses Qdrant for vector storage and supports both Ollama and Gemini for LLM generation.
    The system is built with FastAPI and React.
    """
    
    chunks = chunker.chunk_text(
        sample_text, 
        metadata={"source": "test_verification", "source_type": "test"}
    )
    print(f"Created {len(chunks)} chunks.")
    
    embeddings = embedding_manager.embed_batch([c.text for c in chunks])
    print(f"Created {len(embeddings)} embeddings.")
    
    documents = [
        {
            "text": c.text,
            "metadata": c.metadata,
            "source": "test_verification",
            "source_type": "test"
        }
        for c in chunks
    ]
    
    await qdrant_manager.add_documents(documents, embeddings)
    print("Stored documents in Qdrant.")
    
    # 2. Simulate Retrieval
    print("\n2. Simulating Retrieval...")
    question = "Who developed AMKIP and what does it do?"
    query_embedding = embedding_manager.embed_text(question)
    
    results = await qdrant_manager.search(query_embedding, limit=3)
    print(f"Retrieved {len(results)} relevant contexts.")
    for res in results:
        print(f" - Score: {res['score']:.4f} | Text: {res['text'][:50]}...")
        
    # 3. Simulate Generation
    print("\n3. Simulating Answer Generation...")
    answer = await rag_pipeline.generate_answer(question, results)
    print(f"\nGenerated Answer:\n{answer}")
    
    print("\n--- Verification Complete ---")

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(test_rag())
