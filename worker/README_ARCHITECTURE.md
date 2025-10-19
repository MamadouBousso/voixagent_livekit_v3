# Architecture Modulaire de l'Agent Vocal

Cette nouvelle architecture implémente les **design patterns** et **bonnes pratiques** pour rendre l'agent vocal plus flexible, maintenable et extensible.

## 🏗️ Design Patterns Implémentés

### 1. **Factory Pattern**
- `LLMProviderFactory` : Créer facilement différents providers LLM (OpenAI, Anthropic, etc.)
- `STTProviderFactory` : Changer de provider STT (OpenAI Whisper, Google Speech, etc.)
- `TTSProviderFactory` : Utiliser différents providers TTS (OpenAI, ElevenLabs, etc.)
- `VADProviderFactory` : Détection d'activité vocale (Silero, etc.)
- `PluginFactory` : Charger des plugins personnalisés

### 2. **Strategy Pattern**
- Interfaces abstraites pour `LLMProvider`, `STTProvider`, `TTSProvider`, `VADProvider`
- Permet de changer d'implémentation sans modifier le code principal

### 3. **Observer Pattern**
- `MetricsCollector` avec système d'observateurs pour notifier les changements de métriques
- Permet d'ajouter facilement de nouveaux systèmes de monitoring

### 4. **Dependency Injection**
- Configuration centralisée via `ConfigManager`
- Injection des dépendances dans les constructeurs

## 📁 Structure du Code

```
worker/
├── core/                          # Architecture modulaire
│   ├── interfaces.py              # Interfaces abstraites
│   ├── factories.py               # Factory Pattern
│   ├── config.py                  # Gestion de configuration
│   ├── metrics.py                 # Collecte de métriques
│   ├── agent.py                   # Agent principal modulaire
│   ├── providers/                 # Implémentations des providers
│   │   ├── openai_provider.py
│   │   └── silero_provider.py
│   └── plugins/                   # Plugins personnalisés
│       └── example_plugin.py
├── api/                          # API REST pour métriques
│   └── metrics_api.py
├── examples/                     # Exemples d'extension
│   ├── custom_providers.py
│   └── custom_plugins.py
├── app.py                        # Point d'entrée principal
└── config_example.env            # Configuration d'exemple
```

## 🚀 Fonctionnalités Principales

### 1. **Changement Facile de LLM**
```python
# Via configuration
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-sonnet-20240229

# Ou dynamiquement via API
POST /api/v1/agent/llm-provider
{
    "provider_name": "anthropic",
    "model": "claude-3-sonnet",
    "api_key": "..."
}
```

### 2. **Système de Plugins Extensible**
```python
# Configuration
ENABLED_PLUGINS=sentiment_analysis,profanity_filter,conversation_memory

# Ajout dynamique
POST /api/v1/agent/plugins
{
    "plugin_name": "sentiment_analysis"
}
```

### 3. **Métriques de Performance**
- **TTFT** (Time To First Token) : Temps avant le premier token LLM
- **TTFB** (Time To First Byte) : Temps avant la première réponse
- **Latence STT** : Temps de transcription
- **Latence LLM** : Temps de génération
- **Latence TTS** : Temps de synthèse
- **Latence totale** : Boucle complète

### 4. **API de Monitoring**
```bash
# Récupérer les métriques
GET /api/v1/metrics?session_id=room1_20241201_143022&time_range_minutes=60

# Résumé des métriques
GET /api/v1/metrics/summary

# Santé du système
GET /api/v1/health
```

## 🛠️ Comment Ajouter un Nouveau Provider

### 1. Créer la Classe Provider
```python
# core/providers/my_provider.py
from core.interfaces import LLMProvider

class MyLLMProvider(LLMProvider):
    def __init__(self, model: str = "my-model", api_key: str = None):
        self.model = model
        self.api_key = api_key
    
    async def generate_response(self, message: str, system_prompt: str = "") -> str:
        # Implémentation spécifique
        pass
    
    async def generate_streaming_response(self, message: str, system_prompt: str = ""):
        # Implémentation streaming
        pass
    
    def get_model_info(self) -> Dict[str, Any]:
        return {"provider": "my_provider", "model": self.model}
```

### 2. Enregistrer dans la Factory
```python
# Dans app.py ou un fichier d'initialisation
from core.factories import LLMProviderFactory
from core.providers.my_provider import MyLLMProvider

LLMProviderFactory.register_provider("my_provider", MyLLMProvider)
```

### 3. Utiliser via Configuration
```bash
LLM_PROVIDER=my_provider
LLM_MODEL=my-model
MY_PROVIDER_API_KEY=your-key
```

## 🔌 Comment Ajouter un Plugin Personnalisé

### 1. Créer la Classe Plugin
```python
# core/plugins/my_plugin.py
from core.interfaces import AgentPlugin

class MyCustomPlugin(AgentPlugin):
    def __init__(self, **kwargs):
        self.name = "My Custom Plugin"
        self.enabled = kwargs.get('enabled', True)
    
    async def process_message(self, message: str, context: Dict[str, Any]) -> str:
        # Traitement personnalisé du message
        return f"[Plugin] {message}"
    
    def get_name(self) -> str:
        return self.name
    
    def is_enabled(self) -> bool:
        return self.enabled
```

### 2. Enregistrer le Plugin
```python
# Dans app.py
from core.factories import PluginFactory
from core.plugins.my_plugin import MyCustomPlugin

PluginFactory.register_plugin("my_plugin", MyCustomPlugin)
```

### 3. Activer via Configuration
```bash
ENABLED_PLUGINS=my_plugin,example
```

## 📊 Monitoring et Métriques

### Métriques Disponibles
- **Performance** : TTFT, TTFB, latences par composant
- **Utilisation** : Nombre de requêtes, taille des réponses
- **Erreurs** : Taux d'erreur par provider
- **Sessions** : Métriques par session utilisateur

### Configuration des Métriques
```python
# Ajouter un observateur personnalisé
def my_metric_observer(metric):
    print(f"Custom metric: {metric.name} = {metric.value}")

metrics_collector.add_observer(my_metric_observer)
```

## 🚦 Avantages de cette Architecture

1. **Flexibilité** : Changement de providers sans redémarrage
2. **Extensibilité** : Ajout facile de plugins et providers
3. **Maintenabilité** : Code modulaire et séparation des responsabilités
4. **Monitoring** : Métriques détaillées pour optimiser les performances
5. **Testabilité** : Interfaces abstraites facilitent les tests unitaires
6. **Configuration** : Gestion centralisée via variables d'environnement

## 🎯 Cas d'Usage

- **Changement de modèle LLM** selon la charge ou les coûts
- **Plugins de sécurité** (filtrage, authentification)
- **Analyse de sentiment** en temps réel
- **Mémoire conversationnelle** pour les contextes longs
- **Monitoring de performance** pour optimiser la latence
- **A/B testing** de différents providers
