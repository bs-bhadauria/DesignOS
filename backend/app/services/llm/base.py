from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMCapabilities:
    """Declares what multimodal inputs a given LLM backend natively supports."""

    supports_images: bool = False
    supports_pdf: bool = False


class BaseLLM(ABC):
    """
    Base interface for all LLM providers.
    """

    capabilities: LLMCapabilities = LLMCapabilities()

    def __init__(self, model: str, capabilities: LLMCapabilities | None = None):
        self.model = model
        if capabilities is not None:
            self.capabilities = capabilities

    @abstractmethod
    def generate(self, prompt: str | list) -> str:
        """
        Generate content from the given prompt.
        If prompt is a list, it can contain multimodal parts.
        """
        pass
