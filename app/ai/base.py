from abc import ABC, abstractmethod
from collections.abc import Iterator


class AIProviderError(RuntimeError):
    pass


class AIProvider(ABC):
    name: str

    @abstractmethod
    def stream(
        self,
        *,
        prompt: str,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> Iterator[str]:
        """Yield text chunks from the configured provider."""

    def test_connection(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str | None = None,
    ) -> None:
        iterator = self.stream(
            prompt="Reply with exactly: Connection successful.",
            api_key=api_key,
            model=model,
            base_url=base_url,
        )
        next(iterator, None)