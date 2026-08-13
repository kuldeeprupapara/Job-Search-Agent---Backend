from collections.abc import Iterator

from openai import OpenAI

from app.ai.base import AIProvider, AIProviderError


class OpenAIProvider(AIProvider):
    name = "openai"

    def stream(
        self,
        *,
        prompt: str,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> Iterator[str]:
        try:
            client = OpenAI(
                api_key=api_key,
                base_url=base_url or None,
            )

            stream = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                stream=True,
            )

            yielded = False
            for event in stream:
                text = event.choices[0].delta.content or ""
                if text:
                    yielded = True
                    yield text

            if not yielded:
                raise AIProviderError("OpenAI returned an empty response.")

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "OpenAI could not generate a response. "
                "Check the API key, selected model, and quota."
            ) from exc