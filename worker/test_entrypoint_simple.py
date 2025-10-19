#!/usr/bin/env python3
"""
Test simple et direct de l'entrypoint pour diagnostic.
"""

import asyncio
import logging
import os
import sys
from unittest.mock import Mock, AsyncMock, patch

# Ajouter le répertoire courant au path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MockRoom:
    """Mock d'une salle LiveKit."""
    def __init__(self, name: str):
        self.name = name

class MockJobContext:
    """Mock du JobContext LiveKit."""
    
    def __init__(self, room_name: str = "test-room"):
        self.room = MockRoom(room_name)
        self.connect = AsyncMock()
        self.connect.return_value = None

def test_entrypoint_import():
    """Test que l'entrypoint peut être importé."""
    try:
        from app import entrypoint
        print("✅ Import de l'entrypoint réussi")
        return entrypoint
    except Exception as e:
        print(f"❌ Erreur d'import: {e}")
        return None

async def test_entrypoint_basic():
    """Test basique de l'entrypoint."""
    print("\n🧪 Test basique de l'entrypoint")
    
    # Import de l'entrypoint
    entrypoint = test_entrypoint_import()
    if not entrypoint:
        return False
    
    # Créer un mock du contexte
    ctx = MockJobContext("test-basic-123")
    
    # Mock de tous les composants nécessaires
    with patch('app.agent_config') as mock_config, \
         patch('app.ModularAgent') as mock_modular_agent, \
         patch('app.Agent') as mock_agent, \
         patch('app.AgentSession') as mock_session, \
         patch('app.silero.VAD.load') as mock_vad, \
         patch('app.openai.STT') as mock_stt, \
         patch('app.openai.LLM') as mock_llm, \
         patch('app.openai.TTS') as mock_tts, \
         patch('app.metrics_collector') as mock_metrics:
        
        # Configuration des mocks
        mock_config.system_instructions = "Test instructions"
        mock_config.llm = Mock()
        mock_config.llm.model = "gpt-4o-mini"
        mock_config.stt = Mock()
        mock_config.stt.model = "whisper-1"
        mock_config.tts = Mock()
        mock_config.tts.model = "tts-1"
        mock_config.tts.voice = "alloy"
        
        mock_modular_agent.return_value = Mock()
        mock_agent.return_value = Mock()
        mock_session.return_value = Mock()
        mock_vad.return_value = Mock()
        mock_stt.return_value = Mock()
        mock_llm.return_value = Mock()
        mock_tts.return_value = Mock()
        mock_metrics.start_session_tracking = Mock()
        mock_metrics.add_observer = Mock()
        mock_metrics.record_session_metric = Mock()
        mock_metrics.remove_observer = Mock()
        
        # Mock de session.start pour éviter le blocage
        async def mock_session_start(agent, room):
            await asyncio.sleep(0.1)  # Simulation courte
            print(f"✅ Mock session.start appelé avec agent={agent}, room={room}")
        
        mock_session.return_value.start = AsyncMock(side_effect=mock_session_start)
        
        try:
            print(f"Test avec la salle: {ctx.room.name}")
            
            # Exécuter l'entrypoint avec un timeout
            await asyncio.wait_for(entrypoint(ctx), timeout=5.0)
            print("✅ Entrypoint exécuté avec succès")
            return True
            
        except asyncio.TimeoutError:
            print("⚠️ Timeout (attendu si session.start n'est pas mocké)")
        except Exception as e:
            print(f"❌ Erreur lors de l'exécution: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    return False

async def test_entrypoint_with_real_imports():
    """Test avec les vrais imports pour voir où ça échoue."""
    print("\n🧪 Test avec vrais imports")
    
    try:
        # Essayer d'importer les vrais modules
        from app import entrypoint, agent_config, modular_agent, metrics_collector
        print("✅ Tous les imports nécessaires réussis")
        
        # Vérifier la configuration
        print(f"Configuration: {agent_config}")
        print(f"Modular agent: {modular_agent}")
        print(f"Metrics collector: {metrics_collector}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur avec les vrais imports: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Fonction principale de test."""
    print("🚀 Démarrage des tests de l'entrypoint")
    print("=" * 50)
    
    # Test 1: Import
    entrypoint = test_entrypoint_import()
    if not entrypoint:
        print("❌ Impossible de continuer sans l'entrypoint")
        return
    
    # Test 2: Configuration et imports réels
    await test_entrypoint_with_real_imports()
    
    # Test 3: Test basique avec mocks
    success = await test_entrypoint_basic()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ Tests terminés avec succès")
    else:
        print("❌ Certains tests ont échoué")

if __name__ == "__main__":
    # Exécuter les tests
    asyncio.run(main())
