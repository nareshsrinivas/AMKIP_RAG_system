"""
PostgreSQL Graph implementation using relational tables
"""
from typing import List, Dict, Any, Optional
from sqlalchemy import text

from .postgres import AsyncSessionLocal
from ..core.config import settings
from ..core.logging import logger

class PostgresGraphManager:
    """Manager for Graph operations using PostgreSQL relational tables"""
    
    def __init__(self):
        pass

    async def connect(self):
        """Mock connect for compatibility"""
        pass
        
    async def close(self):
        """Mock close for compatibility"""
        pass
        
    async def create_indexes(self):
        """Indexes created via SQL/Alembic usually, but we can ensure here"""
        pass

    async def add_file_node(
        self,
        file_path: str,
        language: str,
        source: str,
        metadata: Dict[str, Any]
    ) -> str:
        """Add a file node (row in file_nodes table)"""
        try:
            async with AsyncSessionLocal() as session:
                # Check if exists
                res = await session.execute(
                    text("SELECT id FROM file_nodes WHERE path = :path"),
                    {"path": file_path}
                )
                row = res.fetchone()
                if row:
                    return str(row[0])
                
                # Insert
                import json
                res = await session.execute(
                    text("""
                        INSERT INTO file_nodes (path, language, source_url, meta_data, updated_at)
                        VALUES (:path, :language, :source, :metadata, NOW())
                        RETURNING id
                    """),
                    {
                        "path": file_path,
                        "language": language,
                        "source": source,
                        "metadata": json.dumps(metadata)
                    }
                )
                await session.commit()
                return str(res.fetchone()[0])
        except Exception as e:
            logger.error(f"Error adding file node: {e}")
            raise

    async def add_function_node(
        self,
        file_path: str,
        function_name: str,
        line_start: int,
        line_end: int,
        metadata: Dict[str, Any]
    ):
        """Add function node"""
        try:
            async with AsyncSessionLocal() as session:
                # Get file id
                f_res = await session.execute(text("SELECT id FROM file_nodes WHERE path = :path"), {"path": file_path})
                f_row = f_res.fetchone()
                if not f_row:
                    return # Should exist
                file_id = f_row[0]
                
                import json
                await session.execute(
                    text("""
                        INSERT INTO function_nodes (file_id, name, line_start, line_end, meta_data)
                        VALUES (:fid, :name, :ls, :le, :meta)
                        ON CONFLICT (file_id, name) DO UPDATE SET 
                        line_start=:ls, line_end=:le, meta_data=:meta
                    """),
                    {
                        "fid": file_id,
                        "name": function_name,
                        "ls": line_start,
                        "le": line_end,
                        "meta": json.dumps(metadata)
                    }
                )
                await session.commit()
        except Exception as e:
            logger.error(f"Error adding function node: {e}")

    async def add_class_node(
        self,
        file_path: str,
        class_name: str,
        line_start: int,
        line_end: int,
        metadata: Dict[str, Any]
    ):
         """Add class node"""
         try:
            async with AsyncSessionLocal() as session:
                f_res = await session.execute(text("SELECT id FROM file_nodes WHERE path = :path"), {"path": file_path})
                f_row = f_res.fetchone()
                if not f_row: return
                file_id = f_row[0]
                
                import json
                await session.execute(
                    text("""
                        INSERT INTO class_nodes (file_id, name, line_start, line_end, meta_data)
                        VALUES (:fid, :name, :ls, :le, :meta)
                         ON CONFLICT (file_id, name) DO UPDATE SET 
                        line_start=:ls, line_end=:le, meta_data=:meta
                    """),
                    {
                        "fid": file_id,
                        "name": class_name,
                        "ls": line_start,
                        "le": line_end,
                        "meta": json.dumps(metadata)
                    }
                )
                await session.commit()
         except Exception as e:
            logger.error(f"Error adding class node: {e}")

    async def add_import_relationship(self, from_file: str, to_file: str, import_name: str):
        try:
            async with AsyncSessionLocal() as session:
                # Resolve both files
                res1 = await session.execute(text("SELECT id FROM file_nodes WHERE path = :p"), {"p": from_file})
                r1 = res1.fetchone()
                res2 = await session.execute(text("SELECT id FROM file_nodes WHERE path = :p"), {"p": to_file})
                r2 = res2.fetchone()
                
                if r1 and r2:
                    await session.execute(
                        text("""
                            INSERT INTO dependency_edges (source_file_id, target_file_id, import_name)
                            VALUES (:s, :t, :n)
                            ON CONFLICT DO NOTHING
                        """),
                        {"s": r1[0], "t": r2[0], "n": import_name}
                    )
                    await session.commit()
        except Exception as e:
            logger.error(f"Error adding import rel: {e}")

    async def add_function_call(self, caller_file: str, caller_function: str, callee_function: str):
        # This is trickier in relational without joining function nodes.
        # We need to find function IDs.
        # Assuming callee_function matching by name is loose if we don't know the file.
        # But for now, let's implement simplified logic.
        pass 

    async def find_related_files(self, file_path: str, max_depth: int = 2) -> List[Dict[str, Any]]:
        # Simplified 1-hop for now
        results = []
        try:
            async with AsyncSessionLocal() as session:
                res = await session.execute(
                    text("""
                        SELECT f.path, f.language 
                        FROM dependency_edges d
                        JOIN file_nodes f ON f.id = d.target_file_id
                        JOIN file_nodes src ON src.id = d.source_file_id
                        WHERE src.path = :path
                    """),
                    {"path": file_path}
                )
                rows = res.fetchall()
                for r in rows:
                    results.append({"path": r[0], "language": r[1], "distance": 1})
        except Exception as e:
            logger.error(f"Error finding related files: {e}")
        return results

    async def clear_source_data(self, source: str):
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(
                    text("DELETE FROM file_nodes WHERE source_url = :s"),
                    {"s": source}
                )
                await session.commit()
        except Exception as e:
            logger.error(f"Error clearing source data: {e}")

# Global instance
postgres_graph_manager = PostgresGraphManager()
