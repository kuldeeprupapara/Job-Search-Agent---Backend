from collections.abc import Iterator

import requests

from app.ai.base import AIProvider, AIProviderError


class OllamaProvider(AIProvider):
    name = "ollama"

    def stream(
        self,
        *,
        prompt: str,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> Iterator[str]:
        endpoint = (base_url or "http://localhost:11434").rstrip("/")
        url = f"{endpoint}/api/generate"

        try:
            response = requests.post(
                url,
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": True,
                    "options": {"temperature": 0.7},
                },
                stream=True,
                timeout=120,
            )
            response.raise_for_status()

            yielded = False
            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue

                import json

                event = json.loads(line)
                text = event.get("response", "")
                if text:
                    yielded = True
                    yield text

            if not yielded:
                raise AIProviderError("Ollama returned an empty response.")

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "Ollama could not generate a response. "
                "Verify that Ollama is running and the model is installed."
            ) from exc