"""
Plugin RAG (Retrieval-Augmented Generation) pour enrichir les réponses avec des connaissances externes.
"""
import json
import os
from typing import Dict, List, Any, Optional
from ..interfaces import AgentPlugin


class RAGPlugin(AgentPlugin):
    """Plugin pour accéder à des documents/connaissances externes."""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.knowledge_base_path = config.get('knowledge_base_path', 'worker/knowledge_base/')
        self.max_context_length = config.get('max_context_length', 2000)
        self.relevance_threshold = config.get('relevance_threshold', 0.7)
        self._knowledge_base = {}
        self._initialize_knowledge_base()
    
    def _initialize_knowledge_base(self):
        """Initialise la base de connaissances depuis les fichiers."""
        if not os.path.exists(self.knowledge_base_path):
            os.makedirs(self.knowledge_base_path, exist_ok=True)
            self._create_sample_knowledge()
            return
        
        # Charger les documents de la base de connaissances
        for filename in os.listdir(self.knowledge_base_path):
            if filename.endswith('.json'):
                filepath = os.path.join(self.knowledge_base_path, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        doc = json.load(f)
                        self._knowledge_base[doc.get('id', filename)] = doc
                except Exception as e:
                    print(f"Erreur chargement document {filename}: {e}")
    
    def _create_sample_knowledge(self):
        """Crée un exemple de base de connaissances."""
        sample_docs = [
            {
                "id": "faq_voixagent",
                "title": "FAQ Agent Vocal",
                "content": "L'agent vocal peut aider avec les questions courantes, la traduction, et l'assistance générale. Il utilise l'IA pour comprendre le contexte et fournir des réponses pertinentes.",
                "tags": ["faq", "agent", "voix", "aide"],
                "category": "general"
            },
            {
                "id": "tech_requirements",
                "title": "Configuration Technique",
                "content": "L'application nécessite Python 3.8+, LiveKit SDK, et une clé API OpenAI ou Anthropic. Les variables d'environnement doivent être configurées correctement.",
                "tags": ["technique", "configuration", "api", "python"],
                "category": "technical"
            }
        ]
        
        for doc in sample_docs:
            filepath = os.path.join(self.knowledge_base_path, f"{doc['id']}.json")
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(doc, f, indent=2, ensure_ascii=False)
            self._knowledge_base[doc['id']] = doc
    
    def _calculate_relevance(self, query: str, document: Dict[str, Any]) -> float:
        """Calcule la pertinence d'un document par rapport à la requête."""
        query_lower = query.lower()
        content = document.get('content', '').lower()
        title = document.get('title', '').lower()
        tags = [tag.lower() for tag in document.get('tags', [])]
        
        # Score basique basé sur les mots-clés
        query_words = set(query_lower.split())
        content_words = set(content.split())
        title_words = set(title.split())
        tag_words = set(t for tag_list in tags for t in tag_list.split())
        
        # Calcul du score de pertinence
        content_matches = len(query_words.intersection(content_words))
        title_matches = len(query_words.intersection(title_words)) * 2  # Poids plus important pour le titre
        tag_matches = len(query_words.intersection(tag_words)) * 1.5
        
        total_matches = content_matches + title_matches + tag_matches
        total_query_words = len(query_words)
        
        if total_query_words == 0:
            return 0.0
        
        return min(total_matches / total_query_words, 1.0)
    
    def _search_knowledge_base(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Recherche dans la base de connaissances."""
        results = []
        
        for doc_id, doc in self._knowledge_base.items():
            relevance = self._calculate_relevance(query, doc)
            
            if relevance >= self.relevance_threshold:
                results.append({
                    'document': doc,
                    'relevance': relevance,
                    'id': doc_id
                })
        
        # Trier par pertinence et limiter
        results.sort(key=lambda x: x['relevance'], reverse=True)
        return results[:limit]
    
    async def process_message(self, message: str, context: Dict[str, Any]) -> PluginResult:
        """Traite le message en enrichissant avec la base de connaissances."""
        try:
            # Rechercher les documents pertinents
            relevant_docs = self._search_knowledge_base(message)
            
            if not relevant_docs:
                return PluginResult(
                    processed_message=message,
                    context_updates={},
                    success=True
                )
            
            # Construire le contexte enrichi
            knowledge_context = "Informations contextuelles pertinentes:\n"
            for result in relevant_docs:
                doc = result['document']
                relevance = result['relevance']
                knowledge_context += f"- {doc.get('title', 'Sans titre')} (pertinence: {relevance:.2f}): {doc.get('content', '')}\n"
            
            # Enrichir le message original
            enriched_message = f"{knowledge_context}\n\nQuestion utilisateur: {message}"
            
            # Limiter la longueur du contexte
            if len(enriched_message) > self.max_context_length:
                # Garder le message original et tronquer le contexte
                context_summary = knowledge_context[:self.max_context_length - len(message) - 50]
                enriched_message = f"{context_summary}...\n\nQuestion utilisateur: {message}"
            
            context_updates = {
                'rag_context': {
                    'relevant_documents': [r['document'] for r in relevant_docs],
                    'knowledge_context': knowledge_context,
                    'query': message
                }
            }
            
            return PluginResult(
                processed_message=enriched_message,
                context_updates=context_updates,
                success=True,
                metadata={
                    'documents_found': len(relevant_docs),
                    'avg_relevance': sum(r['relevance'] for r in relevant_docs) / len(relevant_docs) if relevant_docs else 0
                }
            )
            
        except Exception as e:
            return PluginResult(
                processed_message=message,
                context_updates={},
                success=False,
                error=str(e)
            )
    
    async def on_response_generated(self, response: str, context: Dict[str, Any]) -> PluginResult:
        """Post-traitement après génération de la réponse."""
        # Le plugin RAG n'a pas besoin de post-traitement
        return PluginResult(
            processed_message=response,
            context_updates={},
            success=True
        )
    
    def get_plugin_info(self) -> Dict[str, Any]:
        """Retourne les informations du plugin."""
        return {
            "name": "RAG Plugin",
            "version": "1.0.0",
            "description": "Enrichit les réponses avec une base de connaissances",
            "capabilities": ["knowledge_retrieval", "context_enrichment"],
            "config": {
                "knowledge_base_path": self.knowledge_base_path,
                "max_context_length": self.max_context_length,
                "relevance_threshold": self.relevance_threshold
            }
        }
