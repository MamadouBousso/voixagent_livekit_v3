# Guide d'Utilisation - Architecture Modulaire

## 🚀 Démarrage Rapide

### 1. Configuration de Base

Copiez le fichier de configuration d'exemple :
```bash
cp config_example.env .env
```

Modifiez le fichier `.env` avec vos paramètres :
```env
# Configuration LLM
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=your-key

# Configuration LiveKit
LIVEKIT_URL=wss://your-server.com
LIVEKIT_API_KEY=your-key
LIVEKIT_API_SECRET=your-secret

# Plugins activés
ENABLED_PLUGINS=example
```

### 2. Lancement de l'Agent

```bash
python app.py
```

## 🔄 Changement Dynamique de LLM

### Via Configuration (Redémarrage requis)
```env
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-sonnet
```

### Via API (Changement à la volée)
```bash
curl -X POST http://localhost:8080/api/v1/agent/llm-provider \
  -H "Content-Type: application/json" \
  -d '{
    "provider_name": "openai",
    "model": "gpt-4o"
  }'
```

## 🔌 Ajout de Plugins

### Via Configuration
```env
ENABLED_PLUGINS=example,sentiment_analysis,conversation_memory
```

### Via API
```bash
curl -X POST http://localhost:8080/api/v1/agent/plugins \
  -H "Content-Type: application/json" \
  -d '{
    "plugin_name": "sentiment_analysis"
  }'
```

## 📊 Monitoring des Métriques

### Récupération des Métriques
```bash
# Toutes les métriques
curl http://localhost:8080/api/v1/metrics

# Métriques d'une session spécifique
curl "http://localhost:8080/api/v1/metrics?session_id=room1_20241201_143022"

# Métriques des 30 dernières minutes
curl "http://localhost:8080/api/v1/metrics?time_range_minutes=30"

# Résumé des métriques
curl http://localhost:8080/api/v1/metrics/summary
```

### Métriques Disponibles

- **TTFT** (Time To First Token) : Temps avant le premier token LLM
- **TTFB** (Time To First Byte) : Temps avant la première réponse
- **stt_latency** : Latence de transcription
- **llm_latency** : Latence de génération LLM
- **tts_latency** : Latence de synthèse vocale
- **total_latency** : Latence boucle complète

## 🛠️ Extension avec des Providers Personnalisés

### 1. Créer un Provider LLM

```python
# core/providers/my_llm_provider.py
from core.interfaces import LLMProvider

class MyLLMProvider(LLMProvider):
    def __init__(self, model: str, api_key: str):
        self.model = model
        self.api_key = api_key
    
    async def generate_response(self, message: str, system_prompt: str = "") -> str:
        # Votre implémentation ici
        return f"Response from {self.model}: {message}"
    
    def get_model_info(self) -> Dict[str, Any]:
        return {"provider": "my_provider", "model": self.model}
```

### 2. Enregistrer le Provider

```python
# Dans app.py
from core.factories import LLMProviderFactory
from core.providers.my_llm_provider import MyLLMProvider

LLMProviderFactory.register_provider("my_provider", MyLLMProvider)
```

### 3. Utiliser via Configuration

```env
LLM_PROVIDER=my_provider
LLM_MODEL=my-custom-model
MY_PROVIDER_API_KEY=your-key
```

## 🔌 Création de Plugins Personnalisés

### 1. Créer un Plugin

```python
# core/plugins/my_plugin.py
from core.interfaces import AgentPlugin

class MyCustomPlugin(AgentPlugin):
    def __init__(self, **kwargs):
        self.name = "My Custom Plugin"
        self.enabled = kwargs.get('enabled', True)
    
    async def process_message(self, message: str, context: Dict[str, Any]) -> str:
        # Traitement personnalisé
        if "urgence" in message.lower():
            return f"🚨 URGENCE: {message}"
        return message
    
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

### 3. Activer le Plugin

```env
ENABLED_PLUGINS=my_plugin,example
```

## 📈 Exemples de Cas d'Usage

### Optimisation des Coûts
```bash
# Utiliser GPT-3.5 pour les demandes simples
curl -X POST http://localhost:8080/api/v1/agent/llm-provider \
  -d '{"provider_name": "openai", "model": "gpt-3.5-turbo"}'

# Basculer sur GPT-4 pour les tâches complexes
curl -X POST http://localhost:8080/api/v1/agent/llm-provider \
  -d '{"provider_name": "openai", "model": "gpt-4o"}'
```

### Analyse de Performance
```bash
# Vérifier les métriques de latence
curl "http://localhost:8080/api/v1/metrics?metric_name=llm_latency&time_range_minutes=60"
```

### Debugging
```bash
# Activer des plugins de debug
curl -X POST http://localhost:8080/api/v1/agent/plugins \
  -d '{"plugin_name": "response_timer"}'
```

## 🔧 Dépannage

### Vérifier la Configuration
```bash
curl http://localhost:8080/api/v1/health
```

### Logs Détaillés
```bash
# Activer les logs de debug
export DEBUG=true
export LOG_LEVEL=DEBUG
python app.py
```

### Validation des Providers
```python
# Tester un provider
from core.factories import LLMProviderFactory
provider = LLMProviderFactory.create("openai", model="gpt-4o-mini")
info = provider.get_model_info()
print(info)
```
