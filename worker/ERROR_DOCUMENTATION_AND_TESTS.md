# Documentation des Erreurs et Tests de Validation

## Vue d'ensemble

Ce document répertorie toutes les erreurs rencontrées lors du développement et des améliorations du système, ainsi que les tests créés pour les détecter et les prévenir.

## Erreurs Documentées

### 1. **Erreurs de Configuration**

#### 1.1 TypeError: AgentSession.__init__() got unexpected keyword argument
**Description**: Paramètres invalides passés au constructeur `AgentSession`
**Cause**: Arguments non supportés comme `enable_barge_in`, `min_endpointing_delay`
**Solution**: Suppression des paramètres invalides

#### 1.2 ConfigurationError - Variables d'environnement
**Description**: Configuration invalide dans le fichier `.env`
**Causes**: 
- Variables entre guillemets (`LLM_MODEL="gpt-4o-mini"` au lieu de `LLM_MODEL=gpt-4o-mini`)
- Modèles TTS incompatibles (`eleven_turbo_v2` au lieu de `tts-1`)
**Solution**: Validation dans `ConfigurationBuilder`

#### 1.3 AssertionError dans worker.py ligne 578
**Description**: Erreur lors de la fermeture du worker LiveKit
**Cause**: Conflit entre notre `SessionManager.start_session()` et le lifecycle LiveKit
**Solution**: Utilisation directe de `session.start()` au lieu du wrapper

### 2. **Erreurs de Connexion LiveKit**

#### 2.1 RuntimeError: failed to connect to livekit after 16 attempts
**Description**: Échec de connexion au serveur LiveKit Cloud
**Causes**: 
- `ws_url` par défaut (`ws://localhost:7880`) au lieu de LiveKit Cloud
- Variables d'environnement non chargées dans `WorkerOptions`
**Solution**: Configuration explicite des paramètres de connexion

#### 2.2 ERR_CONNECTION_REFUSED
**Description**: Serveur FastAPI non accessible
**Cause**: Serveur non démarré ou arrêté
**Solution**: Redémarrage du serveur

### 3. **Erreurs de Dispatch LiveKit**

#### 3.1 Agent ne répond pas / entrypoint non appelé
**Description**: L'agent n'est pas dispatché vers les salles
**Causes**:
- `agent_name` incorrect dans `WorkerOptions`
- Permissions manquantes
- Versions LiveKit incompatibles
**Solution**: Configuration correcte des `WorkerOptions`

#### 3.2 roomID vide
**Description**: Room ID non transmis correctement
**Cause**: Problème de dispatch entre client et worker

### 4. **Erreurs de Métriques**

#### 4.1 'MetricsCollector' object has no attribute 'get_active_sessions'
**Description**: Méthode manquante dans `MetricsCollector`
**Solution**: Ajout de la méthode dans la classe

#### 4.2 JSON parsing errors côté client
**Description**: `"[object Object]" is not valid JSON`
**Cause**: Sérialisation incorrecte côté serveur et parsing côté client
**Solution**: Utilisation de `JSONResponse` explicite et patch JavaScript

### 5. **Erreurs de Gestion des Sessions**

#### 5.1 Multiple worker processes
**Description**: Plusieurs workers simultanés causant des conflits
**Solution**: Nettoyage des processus existants avant redémarrage

#### 5.2 Worker unresponsive / timeout
**Description**: Worker devient inactif après ~20 secondes
**Cause**: `entrypoint` function se termine prématurément
**Solution**: Attente correcte de `session.start()`

### 6. **Erreurs d'Architecture**

#### 6.1 TypeError: WorkerOptions.__init__() got unexpected keyword argument 'prewarm'
**Description**: Paramètre non supporté dans `WorkerOptions`
**Solution**: Suppression du paramètre non supporté

#### 6.2 Dependency resolution errors
**Description**: Dépendances non résolues dans le conteneur DI
**Solution**: Enregistrement correct des services et factories

## Tests de Validation

### Structure des Tests

Tous les tests sont organisés dans le répertoire `tests/` avec la structure suivante :

```
tests/
├── __init__.py
├── unit/
│   ├── test_configuration_builder.py
│   ├── test_session_manager.py
│   ├── test_agent_factory.py
│   └── test_dependency_container.py
├── integration/
│   ├── test_entrypoint.py
│   ├── test_livekit_integration.py
│   └── test_metrics_integration.py
└── error_handling/
    ├── test_configuration_errors.py
    ├── test_connection_errors.py
    └── test_session_errors.py
```

### Commandes de Test

```bash
# Lancer tous les tests
python -m pytest tests/ -v

# Tests spécifiques
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/error_handling/ -v

# Tests avec couverture
python -m pytest tests/ --cov=worker --cov-report=html
```

## Résultats Attendus

Chaque test doit fournir des résultats clairs :
- ✅ **SUCCESS**: Test réussi
- ❌ **FAIL**: Échec du test avec message d'erreur détaillé
- ⚠️ **SKIP**: Test ignoré avec raison
- 🔍 **DETAILS**: Informations supplémentaires pour le debug

## Monitoring Continu

Les erreurs sont monitorées via :
1. **Logger structuré** avec différents niveaux (DEBUG, INFO, WARNING, ERROR, CRITICAL)
2. **Métriques collectées** dans `shared_metrics.json`
3. **Tests automatisés** dans CI/CD
4. **Monitoring en temps réel** des logs d'application
