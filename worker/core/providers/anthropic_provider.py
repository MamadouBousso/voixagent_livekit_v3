"""
Provider Anthropic Claude pour les LLM.
"""
import os
from typing import Dict, Any
from ..interfaces import LLMProvider
from ..metrics import MetricsTimer


class AnthropicLLMProvider(LLMProvider):
    """Provider Anthropic Claude pour LLM."""
    
    def __init__(self, model: str = "claude-3-sonnet-20240229", api_key: str = None, **kwargs):
        self.model = model
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")
        
        try:
            import anthropic
            self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
        except ImportError:
            raise ImportError("Anthropic package not installed. Install with: pip install anthropic")
        
        # Configuration avancée
        self.max_tokens = kwargs.get('max_tokens', 1000)
        self.temperature = kwargs.get('temperature', 0.7)
    
    async def generate_response(self, message: str, system_prompt: str = "") -> str:
        """Génère une réponse avec Claude."""
        with MetricsTimer("anthropic_llm_latency") as timer:
            try:
                response = await self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    system=system_prompt if system_prompt else "You are a helpful assistant.",
                    messages=[{"role": "user", "content": message}]
                )
                
                timer.record_metric("anthropic_tokens_used", response.usage.input_tokens + response.usage.output_tokens)
                return response.content[0].text
                
            except Exception as e:
                timer.record_error(f"Anthropic API error: {e}")
                raise Exception(f"Erreur génération réponse Anthropic: {e}")
    
    async def generate_streaming_response(self, message: str, system_prompt: str = ""):
        """Génère une réponse en streaming avec Claude."""
        try:
            stream = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt if system_prompt else "You are a helpful assistant.",
                messages=[{"role": "user", "content": message}],
                stream=True
            )
            
            async for chunk in stream:
                if chunk.type == "content_block_delta":
                    yield chunk.delta.text
                    
        except Exception as e:
            raise Exception(f"Erreur streaming Anthropic: {e}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Retourne les informations du modèle."""
        return {
            "provider": "anthropic",
            "model": self.model,
            "type": "llm",
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "capabilities": ["text_generation", "streaming", "reasoning"]
        }
