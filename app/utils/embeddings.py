import numpy as np
from typing import List, Optional
from openai import OpenAI
from app.config import settings
import asyncio
from functools import lru_cache
from app.database.base import SessionLocal
from app.database.repositories import EmbeddingCacheRepository
import hashlib
import json


class EmbeddingService:
    """Service for generating and comparing OpenAI embeddings"""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.dimensions = settings.openai_embedding_dimensions
        self._use_cache = True
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text"""
        return hashlib.sha256(f"{self.model}:{text}".encode()).hexdigest()
    
    async def get_embedding(self, text: str, use_cache: bool = True) -> List[float]:
        """Get embedding for a single text string with caching"""
        if use_cache and self._use_cache:
            db = SessionLocal()
            try:
                cache_repo = EmbeddingCacheRepository(db)
                cached = cache_repo.get(text, self.model)
                if cached:
                    return json.loads(cached.embedding)
            finally:
                db.close()
        
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text,
                dimensions=self.dimensions
            )
            embedding = response.data[0].embedding
            
            # Cache the embedding
            if use_cache and self._use_cache:
                db = SessionLocal()
                try:
                    cache_repo = EmbeddingCacheRepository(db)
                    cache_repo.set(text, embedding, self.model, self.dimensions)
                finally:
                    db.close()
            
            return embedding
        except Exception as e:
            raise Exception(f"Error generating embedding: {str(e)}")
    
    async def get_embeddings_batch(self, texts: List[str], use_cache: bool = True) -> List[List[float]]:
        """Get embeddings for multiple texts (OpenAI supports batch)"""
        # Check cache first
        if use_cache and self._use_cache:
            db = SessionLocal()
            try:
                cache_repo = EmbeddingCacheRepository(db)
                cached_embeddings = {}
                uncached_texts = []
                uncached_indices = []
                
                for i, text in enumerate(texts):
                    cached = cache_repo.get(text, self.model)
                    if cached:
                        cached_embeddings[i] = json.loads(cached.embedding)
                    else:
                        uncached_texts.append(text)
                        uncached_indices.append(i)
                
                # If all cached, return
                if not uncached_texts:
                    return [cached_embeddings[i] for i in range(len(texts))]
                
                # Get embeddings for uncached texts
                try:
                    response = self.client.embeddings.create(
                        model=self.model,
                        input=uncached_texts,
                        dimensions=self.dimensions
                    )
                    
                    # Combine cached and new embeddings
                    result = [None] * len(texts)
                    for i in range(len(texts)):
                        if i in cached_embeddings:
                            result[i] = cached_embeddings[i]
                    
                    # Cache and add new embeddings
                    for idx, item in zip(uncached_indices, response.data):
                        embedding = item.embedding
                        result[idx] = embedding
                        cache_repo.set(uncached_texts[uncached_indices.index(idx)], embedding, self.model, self.dimensions)
                    
                    return result
                except Exception as e:
                    raise Exception(f"Error generating batch embeddings: {str(e)}")
            finally:
                db.close()
        
        # No cache, direct API call
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=texts,
                dimensions=self.dimensions
            )
            embeddings = [item.embedding for item in response.data]
            
            # Cache all embeddings
            if use_cache and self._use_cache:
                db = SessionLocal()
                try:
                    cache_repo = EmbeddingCacheRepository(db)
                    for text, embedding in zip(texts, embeddings):
                        cache_repo.set(text, embedding, self.model, self.dimensions)
                finally:
                    db.close()
            
            return embeddings
        except Exception as e:
            raise Exception(f"Error generating batch embeddings: {str(e)}")
    
    def cosine_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    async def calculate_semantic_similarity(
        self, 
        query: str, 
        target_texts: List[str]
    ) -> List[float]:
        """Calculate semantic similarity between query and multiple target texts"""
        # Get embeddings
        query_embedding = await self.get_embedding(query)
        target_embeddings = await self.get_embeddings_batch(target_texts)
        
        # Calculate similarities
        similarities = [
            self.cosine_similarity(query_embedding, target_emb)
            for target_emb in target_embeddings
        ]
        
        return similarities
    
    async def calculate_semantic_similarity_with_embedding(
        self,
        query_embedding: List[float],
        target_texts: List[str]
    ) -> List[float]:
        """Calculate similarity using pre-computed query embedding"""
        target_embeddings = await self.get_embeddings_batch(target_texts)
        
        similarities = [
            self.cosine_similarity(query_embedding, target_emb)
            for target_emb in target_embeddings
        ]
        
        return similarities


# Singleton instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get singleton embedding service instance"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
