"""
PostgreSQL database connection and models
"""
from typing import AsyncGenerator, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Text, Integer, DateTime, Boolean, JSON, ForeignKey, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSON, ARRAY
from datetime import datetime

from ..core.config import settings
from ..core.logging import logger


# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models"""
    pass


class KnowledgeSource(Base):
    """Model for knowledge sources (repos, websites, files)"""
    __tablename__ = "knowledge_sources"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_type: Mapped[str] = mapped_column(String(50))  # github, website, file
    source_url: Mapped[str] = mapped_column(String(500), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending, processing, completed, failed
    meta_data: Mapped[dict] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    documents: Mapped[List["Document"]] = relationship(back_populates="source")

    def __repr__(self) -> str:
        return f"<KnowledgeSource(id={self.id}, type={self.source_type}, url={self.source_url})>"


class Document(Base):
    """Document model"""
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("knowledge_sources.id"))
    file_path: Mapped[str] = mapped_column(String(500))
    file_type: Mapped[str] = mapped_column(String(50))
    content: Mapped[str] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    meta_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # embedding column removed as we use Qdrant
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationships
    source: Mapped["KnowledgeSource"] = relationship(back_populates="documents")
    
    def __repr__(self) -> str:
        return f"<Document(id={self.id}, file_path={self.file_path})>"


# Graph Nodes Models (Replacements for Neo4j)

class FileNode(Base):
    """Node representing a file in the graph"""
    __tablename__ = "file_nodes"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    path: Mapped[str] = mapped_column(String(500), unique=True, index=True)
    language: Mapped[str] = mapped_column(String(50), nullable=True)
    source_url: Mapped[str] = mapped_column(String(500), index=True)
    meta_data: Mapped[dict] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class FunctionNode(Base):
    """Node representing a function"""
    __tablename__ = "function_nodes"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    file_id: Mapped[int] = mapped_column(Integer, ForeignKey("file_nodes.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    line_start: Mapped[int] = mapped_column(Integer)
    line_end: Mapped[int] = mapped_column(Integer)
    meta_data: Mapped[dict] = mapped_column(JSON, nullable=True)
    
    __table_args__ = (UniqueConstraint('file_id', 'name', name='uix_func_file_name'),)

class ClassNode(Base):
    """Node representing a class"""
    __tablename__ = "class_nodes"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    file_id: Mapped[int] = mapped_column(Integer, ForeignKey("file_nodes.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    line_start: Mapped[int] = mapped_column(Integer)
    line_end: Mapped[int] = mapped_column(Integer)
    meta_data: Mapped[dict] = mapped_column(JSON, nullable=True)

    __table_args__ = (UniqueConstraint('file_id', 'name', name='uix_class_file_name'),)

class DependencyEdge(Base):
    """Edge representing file dependencies (imports)"""
    __tablename__ = "dependency_edges"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_file_id: Mapped[int] = mapped_column(Integer, ForeignKey("file_nodes.id"))
    target_file_id: Mapped[int] = mapped_column(Integer, ForeignKey("file_nodes.id"))
    import_name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    __table_args__ = (UniqueConstraint('source_file_id', 'target_file_id', name='uix_dep_edge'),)


class CodeAnalysis(Base):
    """Model for code analysis results"""
    __tablename__ = "code_analysis"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id"))
    file_path: Mapped[str] = mapped_column(String(500))
    language: Mapped[str] = mapped_column(String(50))
    issues: Mapped[list] = mapped_column(JSON, default=list)  # List of detected issues
    metrics: Mapped[dict] = mapped_column(JSON, nullable=True)  # Complexity, LOC, etc.
    dependencies: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"<CodeAnalysis(id={self.id}, file={self.file_path}, issues={len(self.issues)})>"


class Query(Base):
    """Model for user queries"""
    __tablename__ = "queries"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    query_text: Mapped[str] = mapped_column(Text)
    response: Mapped[str] = mapped_column(Text)
    sources_used: Mapped[list] = mapped_column(JSON, default=list)
    execution_time: Mapped[float] = mapped_column(default=0.0)
    feedback: Mapped[str] = mapped_column(String(50), nullable=True)  # positive, negative, neutral
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"<Query(id={self.id}, text={self.query_text[:50]}...)>"


class Evaluation(Base):
    """Model for evaluation metrics"""
    __tablename__ = "evaluations"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    query_id: Mapped[int] = mapped_column(Integer, ForeignKey("queries.id"))
    faithfulness: Mapped[float] = mapped_column(nullable=True)
    relevance: Mapped[float] = mapped_column(nullable=True)
    precision: Mapped[float] = mapped_column(nullable=True)
    recall: Mapped[float] = mapped_column(nullable=True)
    latency: Mapped[float] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"<Evaluation(id={self.id}, query_id={self.query_id})>"


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting async database session
    
    Yields:
        AsyncSession: Database session
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {str(e)}")
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables"""
    # Create extension first
    async with engine.begin() as conn:
        # await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector")) # Not needed for Qdrant
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created successfully")


async def close_db():
    """Close database connections"""
    await engine.dispose()
    logger.info("Database connections closed")
