"""
Vector store service using ChromaDB.
Handles document storage and semantic search.
"""
import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import Optional
import uuid


class VectorStore:
    """ChromaDB-based vector storage for knowledge base."""

    def __init__(self, persist_dir: str = "./chromadb"):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False)
        )

        # Main collection for knowledge base
        self.collection = self.client.get_or_create_collection(
            name="knowledge_base",
            metadata={"description": "RFP knowledge base documents"}
        )

    def add_document(
        self,
        chunks: list[dict],
        doc_id: str,
        doc_type: str,
        filename: str
    ) -> int:
        """Add document chunks to the vector store."""
        ids = []
        documents = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_{i}"
            ids.append(chunk_id)
            documents.append(chunk["text"])
            metadatas.append({
                "doc_id": doc_id,
                "doc_type": doc_type,
                "filename": filename,
                "chunk_index": i,
                "source": chunk.get("source", filename)
            })

        self.collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

        return len(chunks)

    def search(
        self,
        query: str,
        n_results: int = 5,
        doc_type: Optional[str] = None
    ) -> list[dict]:
        """Search for relevant chunks."""
        where = {"doc_type": doc_type} if doc_type else None

        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"]
        )

        # Format results
        formatted = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                formatted.append({
                    "text": doc,
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if results["distances"] else None
                })

        return formatted

    def get_document_chunks(self, doc_id: str) -> list[dict]:
        """Get all chunks for a specific document."""
        results = self.collection.get(
            where={"doc_id": doc_id},
            include=["documents", "metadatas"]
        )

        chunks = []
        for i, doc in enumerate(results["documents"]):
            chunks.append({
                "text": doc,
                "metadata": results["metadatas"][i]
            })

        return sorted(chunks, key=lambda x: x["metadata"].get("chunk_index", 0))

    def delete_document(self, doc_id: str) -> int:
        """Delete all chunks for a document."""
        # Get IDs to delete
        results = self.collection.get(
            where={"doc_id": doc_id},
            include=[]
        )

        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            return len(results["ids"])

        return 0

    def list_documents(self) -> list[dict]:
        """List all unique documents in the store."""
        results = self.collection.get(include=["metadatas"])

        # Group by doc_id
        docs = {}
        for metadata in results["metadatas"]:
            doc_id = metadata.get("doc_id")
            if doc_id and doc_id not in docs:
                docs[doc_id] = {
                    "doc_id": doc_id,
                    "filename": metadata.get("filename"),
                    "doc_type": metadata.get("doc_type"),
                    "chunk_count": 0
                }
            if doc_id:
                docs[doc_id]["chunk_count"] += 1

        return list(docs.values())

    def get_stats(self) -> dict:
        """Get collection statistics."""
        count = self.collection.count()
        docs = self.list_documents()

        return {
            "total_chunks": count,
            "total_documents": len(docs),
            "documents": docs
        }


# Singleton instance
vectorstore = VectorStore(persist_dir="./chromadb")
