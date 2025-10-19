"""
Gestionnaire de cache pour optimiser les performances.
"""
import json
import hashlib
import os
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import asyncio
import threading


class SessionCacheManager:
    """Gestionnaire de cache pour les sessions et contextes."""
    
    def __init__(self, cache_duration_hours: int = 24):
        self.cache_duration = timedelta(hours=cache_duration_hours)
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
        # Support Redis optionnel
        self._redis_client = None
        self._try_init_redis()
    
    def _try_init_redis(self):
        """Tentative d'initialisation de Redis si disponible."""
        try:
            import redis.asyncio as redis
            redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
            self._redis_client = redis.from_url(redis_url, decode_responses=True)
            print("✅ Redis cache activé")
        except ImportError:
            print("⚠️ Redis non disponible, utilisation du cache mémoire")
        except Exception as e:
            print(f"⚠️ Erreur Redis: {e}, utilisation du cache mémoire")
    
    async def cache_conversation_context(self, session_id: str, context: Dict[str, Any]) -> None:
        """Cache le contexte de conversation."""
        cache_key = f"session:{session_id}:context"
        cache_data = {
            "context": context,
            "timestamp": datetime.now().isoformat(),
            "expires_at": (datetime.now() + self.cache_duration).isoformat()
        }
        
        if self._redis_client:
            try:
                await self._redis_client.setex(
                    cache_key, 
                    int(self.cache_duration.total_seconds()),
                    json.dumps(cache_data)
                )
            except Exception as e:
                print(f"Erreur cache Redis: {e}")
                self._cache_memory(cache_key, cache_data)
        else:
            self._cache_memory(cache_key, cache_data)
    
    async def get_conversation_context(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Récupère le contexte de conversation depuis le cache."""
        cache_key = f"session:{session_id}:context"
        
        if self._redis_client:
            try:
                cached = await self._redis_client.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return data.get("context")
            except Exception as e:
                print(f"Erreur récupération Redis: {e}")
        
        # Fallback vers cache mémoire
        with self._lock:
            if cache_key in self._cache:
                cached_data = self._cache[cache_key]
                if self._is_cache_valid(cached_data):
                    return cached_data.get("context")
                else:
                    del self._cache[cache_key]
        
        return None
    
    def _cache_memory(self, key: str, data: Dict[str, Any]):
        """Stockage en cache mémoire."""
        with self._lock:
            self._cache[key] = data
    
    def _is_cache_valid(self, cached_data: Dict[str, Any]) -> bool:
        """Vérifie si le cache est encore valide."""
        try:
            expires_at = datetime.fromisoformat(cached_data["expires_at"])
            return datetime.now() < expires_at
        except (KeyError, ValueError):
            return False


class LLMCacheManager:
    """Cache pour les réponses LLM similaires."""
    
    def __init__(self, cache_duration_hours: int = 72):
        self.cache_duration = timedelta(hours=cache_duration_hours)
        self._redis_client = None
        self._try_init_redis()
    
    def _try_init_redis(self):
        """Tentative d'initialisation de Redis."""
        try:
            import redis.asyncio as redis
            redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
            self._redis_client = redis.from_url(redis_url, decode_responses=True)
        except Exception:
            pass
    
    def _generate_query_hash(self, query: str, context: Dict[str, Any] = None) -> str:
        """Génère un hash pour la requête."""
        # Normaliser la requête (minuscules, suppression espaces)
        normalized_query = query.lower().strip()
        
        # Ajouter le contexte si disponible
        if context:
            context_str = json.dumps(context, sort_keys=True)
            normalized_query += context_str
        
        return hashlib.sha256(normalized_query.encode()).hexdigest()
    
    async def get_cached_response(self, query: str, context: Dict[str, Any] = None) -> Optional[str]:
        """Récupère une réponse mise en cache."""
        query_hash = self._generate_query_hash(query, context)
        cache_key = f"llm_cache:{query_hash}"
        
        if self._redis_client:
            try:
                cached = await self._redis_client.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    if self._is_llm_cache_valid(data):
                        return data["response"]
            except Exception as e:
                print(f"Erreur récupération cache LLM: {e}")
        
        return None
    
    async def cache_response(self, query: str, response: str, context: Dict[str, Any] = None):
        """Cache une réponse LLM."""
        query_hash = self._generate_query_hash(query, context)
        cache_key = f"llm_cache:{query_hash}"
        
        cache_data = {
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "expires_at": (datetime.now() + self.cache_duration).isoformat()
        }
        
        if self._redis_client:
            try:
                await self._redis_client.setex(
                    cache_key,
                    int(self.cache_duration.total_seconds()),
                    json.dumps(cache_data)
                )
            except Exception as e:
                print(f"Erreur mise en cache LLM: {e}")
    
    def _is_llm_cache_valid(self, cached_data: Dict[str, Any]) -> bool:
        """Vérifie si le cache LLM est valide."""
        try:
            expires_at = datetime.fromisoformat(cached_data["expires_at"])
            return datetime.now() < expires_at
        except (KeyError, ValueError):
            return False


class MetricsCache:
    """Cache pour les métriques fréquemment consultées."""
    
    def __init__(self, cache_duration_minutes: int = 5):
        self.cache_duration = timedelta(minutes=cache_duration_minutes)
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
    
    def cache_metrics_summary(self, summary: Dict[str, Any]):
        """Cache le résumé des métriques."""
        with self._lock:
            self._cache["metrics_summary"] = {
                "data": summary,
                "timestamp": datetime.now().isoformat()
            }
    
    def get_cached_metrics_summary(self) -> Optional[Dict[str, Any]]:
        """Récupère le résumé des métriques en cache."""
        with self._lock:
            if "metrics_summary" in self._cache:
                cached_data = self._cache["metrics_summary"]
                if self._is_cache_valid(cached_data):
                    return cached_data["data"]
        
        return None
    
    def _is_cache_valid(self, cached_data: Dict[str, Any]) -> bool:
        """Vérifie si le cache est valide."""
        try:
            timestamp = datetime.fromisoformat(cached_data["timestamp"])
            return datetime.now() - timestamp < self.cache_duration
        except (KeyError, ValueError):
            return False


# Instances globales pour l'utilisation
session_cache = SessionCacheManager()
llm_cache = LLMCacheManager()
metrics_cache = MetricsCache()
