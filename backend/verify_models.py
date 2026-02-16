import sys
import os
import asyncio
from sqlalchemy import inspection

# Add backend to path
sys.path.append(os.getcwd())

try:
    from app.db.postgres import Base, KnowledgeSource, Document
    print("Imports successful.")

    # Inspect models to ensure no schema errors
    # This triggers the Declarative system to process attributes
    insp = inspection.inspect(KnowledgeSource)
    print(f"KnowledgeSource columns: {[c.key for c in insp.mapper.column_attrs]}")
    
    if 'meta_data' not in [c.key for c in insp.mapper.column_attrs]:
        print("Error: meta_data column not found in KnowledgeSource")
        sys.exit(1)
        
    insp_doc = inspection.inspect(Document)
    print(f"Document columns: {[c.key for c in insp_doc.mapper.column_attrs]}")
    
    if 'meta_data' not in [c.key for c in insp_doc.mapper.column_attrs]:
        print("Error: meta_data column not found in Document")
        sys.exit(1)

    print("Verification successful: Models are valid and 'metadata' conflict is resolved.")

except Exception as e:
    print(f"Verification failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
