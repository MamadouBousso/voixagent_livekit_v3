"""
API REST pour exposer les métriques et la gestion dynamique de l'agent.
"""
import json
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta

try:
    from core.metrics import metrics_collector
    from app import get_metrics_summary, update_llm_provider, add_plugin_dynamically
except ImportError:
    # Pour les imports relatifs si nécessaire
    from ..core.metrics import metrics_collector
    from ..app import get_metrics_summary, update_llm_provider, add_plugin_dynamically

router = APIRouter(prefix="/api/v1", tags=["metrics"])


@router.get("/metrics")
async def get_metrics(
    session_id: Optional[str] = Query(None, description="ID de session spécifique"),
    time_range_minutes: Optional[int] = Query(60, description="Période en minutes"),
    metric_name: Optional[str] = Query(None, description="Nom de métrique spécifique")
):
    """
    Récupère les métriques de performance de l'agent.
    
    Args:
        session_id: ID de session spécifique (optionnel)
        time_range_minutes: Période de temps en minutes (défaut: 60)
        metric_name: Nom de métrique spécifique (optionnel)
    
    Returns:
        Dict contenant les métriques demandées
    """
    try:
        time_range = timedelta(minutes=time_range_minutes) if time_range_minutes else None
        
        if session_id:
            # Métriques pour une session spécifique
            session_metrics = metrics_collector.get_session_metrics(session_id)
            if session_metrics:
                return {
                    "session_id": session_id,
                    "metrics": {
                        "ttfb": session_metrics.ttfb,
                        "ttft": session_metrics.ttft,
                        "total_latency": session_metrics.total_latency,
                        "stt_latency": session_metrics.stt_latency,
                        "llm_latency": session_metrics.llm_latency,
                        "tts_latency": session_metrics.tts_latency,
                        "audio_duration": session_metrics.audio_duration,
                        "response_length": session_metrics.response_length
                    },
                    "timestamp": datetime.now().isoformat()
                }
            else:
                raise HTTPException(status_code=404, detail="Session not found")
        else:
            # Métriques globales
            metrics = metrics_collector.get_metrics(
                name=metric_name,
                time_range=time_range
            )
            
            # Convertir les métriques en format JSON-sérialisable
            metrics_data = []
            for metric in metrics:
                metrics_data.append({
                    "name": metric.name,
                    "value": metric.value,
                    "unit": metric.unit,
                    "timestamp": metric.timestamp.isoformat(),
                    "metadata": metric.metadata or {}
                })
            
            # Calculer les moyennes
            avg_metrics = metrics_collector.get_average_metrics(time_range=time_range)
            
            return {
                "time_range_minutes": time_range_minutes,
                "filtered_by": metric_name,
                "metrics": metrics_data,
                "average_metrics": avg_metrics,
                "summary": get_metrics_summary(),
                "timestamp": datetime.now().isoformat()
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur récupération métriques: {str(e)}")


@router.get("/metrics/summary")
async def get_metrics_summary_api():
    """
    Récupère un résumé des métriques de performance.
    
    Returns:
        Dict contenant le résumé des métriques
    """
    try:
        summary = get_metrics_summary()
        return {
            "summary": summary,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur résumé métriques: {str(e)}")


@router.post("/agent/llm-provider")
async def change_llm_provider(provider_data: Dict[str, Any]):
    """
    Change dynamiquement le provider LLM.
    
    Body:
        {
            "provider_name": "openai",
            "model": "gpt-4o",
            "api_key": "...",
            ...
        }
    """
    try:
        provider_name = provider_data.get("provider_name")
        if not provider_name:
            raise HTTPException(status_code=400, detail="provider_name is required")
        
        # Extraire les arguments
        provider_args = {k: v for k, v in provider_data.items() if k != "provider_name"}
        
        success = update_llm_provider(provider_name, **provider_args)
        
        if success:
            return {
                "message": f"Provider LLM changé vers: {provider_name}",
                "provider": provider_name,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Erreur changement provider LLM")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")


@router.post("/agent/plugins")
async def add_plugin(plugin_data: Dict[str, Any]):
    """
    Ajoute dynamiquement un plugin à l'agent.
    
    Body:
        {
            "plugin_name": "example",
            ...
        }
    """
    try:
        plugin_name = plugin_data.get("plugin_name")
        if not plugin_name:
            raise HTTPException(status_code=400, detail="plugin_name is required")
        
        # Extraire les arguments
        plugin_args = {k: v for k, v in plugin_data.items() if k != "plugin_name"}
        
        success = add_plugin_dynamically(plugin_name, **plugin_args)
        
        if success:
            return {
                "message": f"Plugin ajouté: {plugin_name}",
                "plugin": plugin_name,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Erreur ajout plugin")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")


@router.get("/health")
async def health_check():
    """
    Endpoint de santé pour vérifier que l'API fonctionne.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }
