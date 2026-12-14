import requests

from .base import BaseLLM, LLMCapabilities


class OllamaLLM(BaseLLM):
    """
    Local Ollama implementation of BaseLLM.
    Supports base64 image arrays when configured with a vision-capable model (e.g. qwen2.5vl, gemma3).
    """

    def __init__(
        self,
        model: str = "qwen2.5-coder:14b",
        base_url: str = "http://127.0.0.1:11434",
        supports_images: bool = False,
        timeout: int = 120,
    ):
        super().__init__(
            model=model,
            capabilities=LLMCapabilities(supports_images=supports_images, supports_pdf=False),
        )
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate(self, prompt: str | list) -> str:
        text_parts: list[str] = []
        images: list[str] = []

        if isinstance(prompt, list):
            for item in prompt:
                if isinstance(item, str):
                    text_parts.append(item)
                elif (
                    isinstance(item, dict)
                    and self.capabilities.supports_images
                    and "base64" in item
                    and item.get("mime_type", "").startswith("image/")
                ):
                    images.append(item["base64"])
        else:
            text_parts.append(prompt)

        url = f"{self.base_url}/api/generate"
        payload: dict = {
            "model": self.model,
            "prompt": "\n".join(text_parts),
            "stream": False,
        }
        if images:
            payload["images"] = images

        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()

        return response.json().get("response", "")
