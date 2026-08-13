from collections.abc import Iterator

from google import genai
from google.genai import types

from app.ai.base import AIProvider, AIProviderError


class GeminiProvider(AIProvider):
    name = "gemini"

    def stream(
        self,
        *,
        prompt: str,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> Iterator[str]:
        try:
            client = genai.Client(api_key=api_key)

            response_stream = client.models.generate_content_stream(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=1000,
                ),
            )

            yielded = False
            for chunk in response_stream:
                text = (chunk.text or "").strip()
                if text:
                    yielded = True
                    yield text

            if not yielded:
                raise AIProviderError("Gemini returned an empty response.")

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "Gemini could not generate a response. "
                "Check the API key, selected model, and quota."
            ) from exc