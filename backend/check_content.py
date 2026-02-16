import asyncio
import sys
import os

# Add current dir to path
sys.path.append(os.getcwd())

from app.db.qdrant import qdrant_manager

async def check_source(source_id: int):
    print(f"--- Checking Source {source_id} ---")
    
    # We can't search by ID directly easily without payload filter
    # But we can scroll/search
    
    # Actually qdrant_manager.search needs a vector.
    # Let's use the client directly to scroll
    
    client = qdrant_manager.client
    if not client:
        qdrant_manager.initialize()
        client = qdrant_manager.client
        
    from qdrant_client import models
    
    # Scroll points with filter on source_id (if we stored it? No we stored source filename)
    # We stored 'source': filename.
    # We need to find the source name for ID 39 first from Postgres, but I can't access PG easily here without async session setup.
    # Let's just dump the latest points.
    
    print("Fetching latest points...")
    response = client.scroll(
        collection_name=qdrant_manager.collection_name,
        limit=10,
        with_payload=True,
        with_vectors=False
    )
    
    points, _ = response
    
    for point in points:
        payload = point.payload
        print(f"\nID: {point.id}")
        print(f"Source: {payload.get('source')}")
        text = payload.get('text', '')
        print(f"Text Preview: {text[:200]}...")
        if "SMART PARSING" in text:
            print("!!! SMART PARSING DETECTED !!!")
        else:
            print("Standard text extraction.")

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(check_source(39))
