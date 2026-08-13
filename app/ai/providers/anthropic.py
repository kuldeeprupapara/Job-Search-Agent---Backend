from collections.abc import Iterator

from anthropic import Anthropic

from app.ai.base import AIProvider, AIProviderError


class AnthropicProvider(AIProvider):
    name = "anthropic"

    def stream(
        self,
        *,
        prompt: str,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> Iterator[str]:
        try:
            client = Anthropic(
                api_key=api_key,
                base_url=base_url or None,
            )

            yielded = False
            with client.messages.stream(
                model=model,
                max_tokens=1000,
                temperature=0.7,
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                for text in stream.text_stream:
                    if text:
                        yielded = True
                        yield text

            if not yielded:
                raise AIProviderError("Anthropic returned an empty response.")

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "Anthropic could not generate a response. "
                "Check the API key, selected model, and quota."
            ) from exc