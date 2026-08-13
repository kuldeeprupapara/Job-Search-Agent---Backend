from app.ai.base import AIProvider
from app.ai.providers.anthropic import AnthropicProvider
from app.ai.providers.gemini import GeminiProvider
from app.ai.providers.groq import GroqProvider
from app.ai.providers.nvidia import NvidiaProvider
from app.ai.providers.ollama import OllamaProvider
from app.ai.providers.openai import OpenAIProvider


class UnsupportedProviderError(ValueError):
    pass


def get_provider(provider_name: str) -> AIProvider:
    providers: dict[str, AIProvider] = {
        "gemini": GeminiProvider(),
        "openai": OpenAIProvider(),
        "anthropic": AnthropicProvider(),
        "groq": GroqProvider(),
        "ollama": OllamaProvider(),
        "nvidia": NvidiaProvider(),
    }

    provider = providers.get(provider_name.lower().strip())

    if provider is None:
        supported = ", ".join(providers.keys())
        raise UnsupportedProviderError(
            f"Unsupported AI provider. Supported providers: {supported}."
        )

    return provider