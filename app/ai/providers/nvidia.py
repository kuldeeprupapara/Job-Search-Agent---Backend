from collections.abc import Iterator

from openai import OpenAI

from app.ai.base import AIProvider, AIProviderError

# NVIDIA's own NIM API. Get a free key at https://build.nvidia.com
NVIDIA_DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class NvidiaProvider(AIProvider):
    """NVIDIA Nemotron models via NVIDIA's own NIM API."""

    name = "nvidia"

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
                base_url=base_url or NVIDIA_DEFAULT_BASE_URL,
            )

            stream = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                top_p=0.95,
                max_tokens=2048,
                extra_body={
                    "chat_template_kwargs": {"enable_thinking": False},
                },
                stream=True,
            )

            yielded = False
            for chunk in stream:
                if not chunk.choices:
                    continue

                delta = chunk.choices[0].delta

                text = getattr(delta, "content", None)
                if text:
                    yielded = True
                    yield text

            if not yielded:
                raise AIProviderError("NVIDIA returned an empty response.")

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "NVIDIA could not generate a response. "
                "Check the API key, selected model, and quota."
            ) from exc