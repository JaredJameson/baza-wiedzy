"""
Knowledge Base Indexer.

Indexes all knowledge sources into pgvector for RAG retrieval.
"""

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import hashlib

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from argus.db.models import Embedding, EmbeddingType
from argus.db.session import get_async_session
from argus.rag.embeddings import embed_texts
from argus.rag.contextual_chunker import chunk_document, Chunk
from argus.config import settings

logger = logging.getLogger(__name__)


@dataclass
class IndexingResult:
    """Result of indexing operation."""
    source: str
    documents_processed: int
    chunks_created: int
    embeddings_stored: int
    errors: List[str]
    duration_seconds: float


@dataclass 
class KnowledgeSource:
    """Definition of a knowledge source to index."""
    name: str
    path: str
    embedding_type: EmbeddingType
    file_patterns: List[str]
    metadata_extractor: Optional[callable] = None


class KnowledgeIndexer:
    """
    Indexes knowledge base into pgvector.
    
    Sources:
    - Markdown documentation
    - JSON databases (materials, defects, machines)
    - Flow charts
    - Python calculation modules (docstrings)
    """
    
    # Base paths (relative to data directory)
    DATA_DIR = Path("data")
    
    # Knowledge sources configuration
    SOURCES = [
        KnowledgeSource(
            name="process_knowledge",
            path="process_knowledge",
            embedding_type=EmbeddingType.CORE_KB,
            file_patterns=["*.md"]
        ),
        KnowledgeSource(
            name="troubleshooting_flowcharts",
            path="troubleshooting/flow_charts",
            embedding_type=EmbeddingType.FLOWCHART,
            file_patterns=["*.md"]
        ),
        KnowledgeSource(
            name="troubleshooting_json",
            path="troubleshooting",
            embedding_type=EmbeddingType.CORE_KB,
            file_patterns=["*.json"]
        ),
        KnowledgeSource(
            name="quotewise_knowledge",
            path="extracted/quotewise_knowledge",
            embedding_type=EmbeddingType.CORE_KB,
            file_patterns=["*.json"]  # JSON files with formulas, decision_rules, selection_tables
        ),
        KnowledgeSource(
            name="extracted_chunks",
            path="extracted/extracted",
            embedding_type=EmbeddingType.CORE_KB,
            file_patterns=["*.md"]
        ),
        KnowledgeSource(
            name="process_profiles",
            path="process_profiles",
            embedding_type=EmbeddingType.CORE_KB,
            file_patterns=["*.md", "*.json"]
        ),
    ]
    
    def __init__(self, base_path: Optional[Path] = None):
        """
        Initialize indexer.
        
        Args:
            base_path: Base path to knowledge files. Defaults to backend/src/argus/data
        """
        if base_path:
            self.base_path = Path(base_path)
        else:
            # Default: relative to this file
            self.base_path = Path(__file__).parent.parent / "data"
    
    async def index_all(
        self,
        db: AsyncSession,
        company_id: Optional[str] = None,
        force_reindex: bool = False
    ) -> List[IndexingResult]:
        """
        Index all knowledge sources.
        
        Args:
            db: Database session
            company_id: Optional company ID (None = global knowledge)
            force_reindex: If True, delete existing and reindex
        
        Returns:
            List of IndexingResult for each source
        """
        
        results = []
        
        for source in self.SOURCES:
            try:
                result = await self.index_source(
                    db=db,
                    source=source,
                    company_id=company_id,
                    force_reindex=force_reindex
                )
                results.append(result)
                
            except Exception as e:
                logger.exception(f"Error indexing {source.name}: {e}")
                results.append(IndexingResult(
                    source=source.name,
                    documents_processed=0,
                    chunks_created=0,
                    embeddings_stored=0,
                    errors=[str(e)],
                    duration_seconds=0
                ))
        
        return results
    
    async def index_source(
        self,
        db: AsyncSession,
        source: KnowledgeSource,
        company_id: Optional[str] = None,
        force_reindex: bool = False
    ) -> IndexingResult:
        """
        Index a single knowledge source.
        """
        
        start_time = datetime.now()
        errors = []
        docs_processed = 0
        chunks_created = 0
        embeddings_stored = 0
        
        source_path = self.base_path / source.path
        
        if not source_path.exists():
            logger.warning(f"Source path does not exist: {source_path}")
            return IndexingResult(
                source=source.name,
                documents_processed=0,
                chunks_created=0,
                embeddings_stored=0,
                errors=[f"Path not found: {source_path}"],
                duration_seconds=0
            )
        
        logger.info(f"Indexing {source.name} from {source_path}")
        
        # Delete existing if force_reindex
        if force_reindex:
            await self._delete_source_embeddings(db, source.name, company_id)
        
        # Collect all files
        files = []
        for pattern in source.file_patterns:
            files.extend(source_path.glob(f"**/{pattern}"))
        
        logger.info(f"Found {len(files)} files to index")
        
        # Process files in batches
        batch_size = 10
        all_chunks = []
        
        for file_path in files:
            try:
                chunks = await self._process_file(file_path, source)
                all_chunks.extend(chunks)
                docs_processed += 1
                
            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")
                errors.append(f"{file_path.name}: {str(e)}")
        
        chunks_created = len(all_chunks)
        
        # Generate embeddings in batches
        if all_chunks:
            embeddings_stored = await self._store_embeddings(
                db=db,
                chunks=all_chunks,
                source=source,
                company_id=company_id,
                batch_size=50
            )
        
        duration = (datetime.now() - start_time).total_seconds()
        
        logger.info(
            f"Indexed {source.name}: {docs_processed} docs, "
            f"{chunks_created} chunks, {embeddings_stored} embeddings "
            f"in {duration:.1f}s"
        )
        
        return IndexingResult(
            source=source.name,
            documents_processed=docs_processed,
            chunks_created=chunks_created,
            embeddings_stored=embeddings_stored,
            errors=errors,
            duration_seconds=duration
        )
    
    async def _process_file(
        self,
        file_path: Path,
        source: KnowledgeSource
    ) -> List[Chunk]:
        """Process a single file into chunks."""
        
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        
        if file_path.suffix == ".json":
            # For JSON, create chunks from each item
            return self._process_json(content, file_path, source)
        
        elif file_path.suffix == ".md":
            # For Markdown, use contextual chunking
            return chunk_document(
                content=content,
                source=str(file_path.name),
                doc_type=source.embedding_type.value
            )
        
        else:
            # Plain text
            return chunk_document(
                content=content,
                source=str(file_path.name),
                doc_type=source.embedding_type.value
            )
    
    def _process_json(
        self,
        content: str,
        file_path: Path,
        source: KnowledgeSource
    ) -> List[Chunk]:
        """Process JSON file into chunks."""
        
        chunks = []
        
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON: {file_path}")
            return []
        
        # Handle different JSON structures
        if isinstance(data, dict):
            for key, value in data.items():
                chunk_content = self._json_to_text(key, value)
                if chunk_content and len(chunk_content) > 50:
                    chunks.append(Chunk(
                        content=chunk_content,
                        metadata={
                            "source": file_path.name,
                            "key": key,
                            "type": "json"
                        }
                    ))
        
        elif isinstance(data, list):
            for i, item in enumerate(data):
                chunk_content = self._json_to_text(f"item_{i}", item)
                if chunk_content and len(chunk_content) > 50:
                    chunks.append(Chunk(
                        content=chunk_content,
                        metadata={
                            "source": file_path.name,
                            "index": i,
                            "type": "json"
                        }
                    ))
        
        return chunks
    
    def _json_to_text(self, key: str, value: Any) -> str:
        """Convert JSON item to readable text."""
        
        if isinstance(value, dict):
            lines = [f"# {key}"]
            for k, v in value.items():
                if isinstance(v, (list, dict)):
                    lines.append(f"- {k}: {json.dumps(v, ensure_ascii=False)}")
                else:
                    lines.append(f"- {k}: {v}")
            return "\n".join(lines)
        
        elif isinstance(value, list):
            return f"# {key}\n" + "\n".join([f"- {item}" for item in value])
        
        else:
            return f"{key}: {value}"
    
    async def _store_embeddings(
        self,
        db: AsyncSession,
        chunks: List[Chunk],
        source: KnowledgeSource,
        company_id: Optional[str],
        batch_size: int = 50
    ) -> int:
        """Generate and store embeddings for chunks."""
        
        stored = 0
        
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            
            # Get texts for embedding
            texts = [chunk.content for chunk in batch]
            
            # Generate embeddings
            try:
                embeddings = await embed_texts(texts)
            except Exception as e:
                logger.error(f"Error generating embeddings: {e}")
                continue
            
            # Create embedding records
            for chunk, embedding in zip(batch, embeddings):
                # Generate content hash for deduplication
                content_hash = hashlib.md5(chunk.content.encode()).hexdigest()
                
                # Check if already exists
                existing = await db.execute(
                    select(Embedding).where(
                        Embedding.meta_data["content_hash"].astext == content_hash
                    ).limit(1)
                )
                
                if existing.scalar_one_or_none():
                    continue
                
                # Create new embedding
                emb = Embedding(
                    company_id=company_id,
                    embedding_type=source.embedding_type,
                    content=chunk.content,
                    embedding=embedding,
                    meta_data={
                        **chunk.metadata,
                        "source_name": source.name,
                        "content_hash": content_hash,
                        "indexed_at": datetime.utcnow().isoformat()
                    }
                )
                
                db.add(emb)
                stored += 1
            
            # Commit batch
            await db.commit()
            logger.debug(f"Stored batch {i//batch_size + 1}, total: {stored}")
        
        return stored
    
    async def _delete_source_embeddings(
        self,
        db: AsyncSession,
        source_name: str,
        company_id: Optional[str]
    ):
        """Delete existing embeddings for a source."""
        
        query = delete(Embedding).where(
            Embedding.meta_data["source_name"].astext == source_name
        )
        
        if company_id:
            query = query.where(Embedding.company_id == company_id)
        else:
            query = query.where(Embedding.company_id.is_(None))
        
        result = await db.execute(query)
        await db.commit()
        
        logger.info(f"Deleted {result.rowcount} existing embeddings for {source_name}")


async def index_uploaded_document(
    file_path: str,
    source_id: str,
    source_name: str,
    document_type: str,
    source_type: str,
    company_id: Optional[str] = None,
    project_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Index a single uploaded document into RAG vectorstore.

    Args:
        file_path: Path to the uploaded file
        source_id: Unique identifier for this knowledge source
        source_name: Display name
        document_type: Type of document (pdf, docx, txt, md, etc.)
        source_type: KnowledgeSourceType (core, company, project)
        company_id: Optional company ID
        project_id: Optional project ID (for project-type sources)

    Returns:
        Dict with indexing results (chunks_created, embeddings_stored, errors)
    """
    from argus.services.document_parser import get_document_parser

    logger.info(f"Indexing uploaded document: {source_name} ({document_type})")

    try:
        # Parse document
        parser = get_document_parser()
        file_path_obj = Path(file_path)

        # Extract text from document
        text_content = parser.parse_file(file_path_obj)

        if not text_content or len(text_content.strip()) < 50:
            raise ValueError(f"Document is empty or too short: {len(text_content)} chars")

        # Chunk the document
        embedding_type_map = {
            "core": EmbeddingType.CORE_KB,
            "company": EmbeddingType.CORE_KB,  # Use same type for company docs
            "project": EmbeddingType.CORE_KB
        }
        embedding_type = embedding_type_map.get(source_type, EmbeddingType.CORE_KB)

        chunks = chunk_document(
            content=text_content,
            source=source_name,
            doc_type=embedding_type.value
        )

        if not chunks:
            raise ValueError("No chunks were created from document")

        logger.info(f"Created {len(chunks)} chunks from document")

        # Get database session
        db = await get_async_session()

        try:
            # Generate and store embeddings
            stored = 0
            batch_size = 50

            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]

                # Get texts for embedding
                texts = [chunk.content for chunk in batch]

                # Generate embeddings
                embeddings = await embed_texts(texts)

                # Create embedding records
                for chunk, embedding in zip(batch, embeddings):
                    # Generate content hash for deduplication
                    content_hash = hashlib.md5(chunk.content.encode()).hexdigest()

                    # Check if already exists
                    existing = await db.execute(
                        select(Embedding).where(
                            Embedding.meta_data["content_hash"].astext == content_hash
                        ).limit(1)
                    )

                    if existing.scalar_one_or_none():
                        continue

                    # Create new embedding
                    emb = Embedding(
                        company_id=company_id,
                        embedding_type=embedding_type,
                        content=chunk.content,
                        embedding=embedding,
                        meta_data={
                            **chunk.metadata,
                            "source_id": source_id,
                            "source_name": source_name,
                            "source_type": source_type,
                            "document_type": document_type,
                            "project_id": project_id,
                            "content_hash": content_hash,
                            "indexed_at": datetime.utcnow().isoformat()
                        }
                    )

                    db.add(emb)
                    stored += 1

                # Commit batch
                await db.commit()
                logger.debug(f"Stored batch {i//batch_size + 1}, total: {stored}")

            logger.info(f"Successfully indexed {source_name}: {stored} embeddings stored")

            return {
                "success": True,
                "chunks_created": len(chunks),
                "embeddings_stored": stored,
                "errors": []
            }

        finally:
            await db.close()

    except Exception as e:
        logger.exception(f"Error indexing document {source_name}: {e}")
        return {
            "success": False,
            "chunks_created": 0,
            "embeddings_stored": 0,
            "errors": [str(e)]
        }


async def index_knowledge_base(
    base_path: Optional[str] = None,
    force_reindex: bool = False
) -> List[IndexingResult]:
    """
    Convenience function to index entire knowledge base.
    
    Args:
        base_path: Path to knowledge files
        force_reindex: Whether to delete existing embeddings first
    
    Returns:
        List of indexing results
    """
    
    indexer = KnowledgeIndexer(Path(base_path) if base_path else None)
    
    db = await get_async_session()
    
    try:
        results = await indexer.index_all(
            db=db,
            force_reindex=force_reindex
        )
        return results
    finally:
        await db.close()


# CLI entry point
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Index ARGUS knowledge base")
    parser.add_argument("--path", help="Base path to knowledge files")
    parser.add_argument("--force", action="store_true", help="Force reindex")
    
    args = parser.parse_args()
    
    async def main():
        results = await index_knowledge_base(
            base_path=args.path,
            force_reindex=args.force
        )
        
        logger.info("\n=== Indexing Results ===")
        total_docs = 0
        total_chunks = 0
        total_embeddings = 0
        
        for r in results:
            logger.info(f"\n{r.source}:")
            logger.info(f"  Documents: {r.documents_processed}")
            logger.info(f"  Chunks: {r.chunks_created}")
            logger.info(f"  Embeddings: {r.embeddings_stored}")
            logger.info(f"  Duration: {r.duration_seconds:.1f}s")
            if r.errors:
                logger.info(f"  Errors: {len(r.errors)}")
            
            total_docs += r.documents_processed
            total_chunks += r.chunks_created
            total_embeddings += r.embeddings_stored
        
        logger.info(f"\n=== Total ===")
        logger.info(f"Documents: {total_docs}")
        logger.info(f"Chunks: {total_chunks}")
        logger.info(f"Embeddings: {total_embeddings}")
    
    asyncio.run(main())
