"""ChromaDB vector store for RAG"""
from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer
from src.config import settings
from src.utils.logger import setup_logger
import os

logger = setup_logger(__name__)

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not available. RAG features will be limited.")


class VectorStore:
    """ChromaDB vector store wrapper for RAG"""
    
    def __init__(self, collection_name: str = "kubernetes_knowledge"):
        """Initialize ChromaDB vector store"""
        if not CHROMADB_AVAILABLE:
            raise ImportError(
                "ChromaDB is not installed. Please install it with: "
                "pip install chromadb or run ./install_chromadb_fix.sh"
            )
        
        self.collection_name = collection_name
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Ensure persist directory exists
        os.makedirs(settings.chroma_persist_directory, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(name=collection_name)
            logger.info(f"Loaded existing collection: {collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"description": "Kubernetes environment knowledge base"}
            )
            logger.info(f"Created new collection: {collection_name}")
    
    def add_documents(self, documents: List[str], metadatas: Optional[List[Dict]] = None, 
                     ids: Optional[List[str]] = None):
        """Add documents to the vector store"""
        if not documents:
            return
        
        # Generate embeddings
        embeddings = self.embedding_model.encode(documents).tolist()
        
        # Generate IDs if not provided
        if not ids:
            ids = [f"doc_{i}" for i in range(len(documents))]
        
        # Prepare metadatas
        if not metadatas:
            metadatas = [{}] * len(documents)
        
        try:
            self.collection.add(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(documents)} documents to vector store")
        except Exception as e:
            logger.error(f"Error adding documents: {e}")
            raise
    
    def search(self, query: str, n_results: int = 5) -> List[Dict]:
        """Search for similar documents"""
        # Generate query embedding
        query_embedding = self.embedding_model.encode(query).tolist()
        
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and len(results['documents'][0]) > 0:
                for i in range(len(results['documents'][0])):
                    formatted_results.append({
                        'document': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results['distances'] else None
                    })
            
            return formatted_results
        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return []
    
    def update_knowledge_base(self, kubernetes_data: Dict):
        """Update knowledge base with Kubernetes environment data"""
        documents = []
        metadatas = []
        ids = []
        
        # Add pod information
        if 'pods' in kubernetes_data:
            for pod in kubernetes_data['pods']:
                doc = f"Pod {pod['name']} in namespace {pod['namespace']} is {pod['status']}. "
                if pod.get('version'):
                    doc += f"Version: {pod['version']}. "
                if pod.get('environment'):
                    doc += f"Environment: {pod['environment']}."
                documents.append(doc)
                metadatas.append({
                    'type': 'pod',
                    'name': pod['name'],
                    'namespace': pod['namespace'],
                    'environment': pod.get('environment', '')
                })
                ids.append(f"pod_{pod['name']}_{pod['namespace']}")
        
        # Add configmap information
        if 'configmaps' in kubernetes_data:
            for cm in kubernetes_data['configmaps']:
                doc = f"ConfigMap {cm['name']} in namespace {cm['namespace']}. "
                if cm.get('has_telemetry'):
                    doc += "Has telemetry flags enabled. "
                else:
                    doc += "Missing telemetry flags. "
                if cm.get('environment'):
                    doc += f"Environment: {cm['environment']}."
                documents.append(doc)
                metadatas.append({
                    'type': 'configmap',
                    'name': cm['name'],
                    'namespace': cm['namespace'],
                    'environment': cm.get('environment', ''),
                    'has_telemetry': cm.get('has_telemetry', False)
                })
                ids.append(f"configmap_{cm['name']}_{cm['namespace']}")
        
        if documents:
            self.add_documents(documents, metadatas, ids)
            logger.info("Knowledge base updated with Kubernetes data")

